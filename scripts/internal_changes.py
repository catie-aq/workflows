# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml>=6"]
# ///
"""Jobs of internal.yml that a change has to run.

A job of internal.yml is filtered when its if: holds the gate
    contains(fromJSON(needs.changes.outputs.run), '<job id>')
and it needs the changes job. Jobs without a gate always run (lint, cheap
checks, pre-commit on the whole repository).

On a pull request, a gated job runs if a changed file is one of its
dependencies: the workflow it calls, every workflow and action reached from
there (./<path> and $/<path>), the local actions of
its steps, and the repository paths given in its with: values (fixtures,
charts). Jobs linked by needs run together. internal.yml itself is compared
with its version on the base, job by job: a gated job runs if its own
definition changed. A change outside the jobs (triggers, permissions, env) or
of the changes job runs every gated job, and so does any other event (push on
main, schedule, manual run): the filter only shortens pull requests.

Usage:
  uv run scripts/internal_changes.py          # writes run=<json list> to GITHUB_OUTPUT
  uv run scripts/internal_changes.py --check  # checks the gates and the needs of internal
Environment: EVENT (github.event_name); the changed files are the diff between
the merge commit of the pull request and its first parent (fetch-depth: 2).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import yaml

INTERNAL = ".github/workflows/internal.yml"
CHANGES_JOB = "changes"
REPORT_JOB = "internal"
LOCAL_WORKFLOW = re.compile(r"^\./(\.github/workflows/[\w.-]+\.ya?ml)$")
SELF_ACTION = re.compile(r"^\$/([\w./-]+)$")
LOCAL_ACTION = re.compile(r"^\./([\w./-]+)$")


def gate(name: str) -> str:
    return f"contains(fromJSON(needs.changes.outputs.run), '{name}')"


def load(path: Path) -> dict:
    return yaml.safe_load(path.read_text()) or {}


def needs_of(job: dict) -> list[str]:
    needs = job.get("needs") or []
    return [needs] if isinstance(needs, str) else list(needs)


def is_gated(job: dict) -> bool:
    return "needs.changes.outputs.run" in str(job.get("if", ""))


def strings(value) -> list[str]:
    if isinstance(value, dict):
        return [s for v in value.values() for s in strings(v)]
    if isinstance(value, list):
        return [s for v in value for s in strings(v)]
    return [value] if isinstance(value, str) else []


def referenced(uses: str) -> str | None:
    """Repository path behind a uses: value, or None for another repository."""
    for pattern in (LOCAL_WORKFLOW, SELF_ACTION, LOCAL_ACTION):
        if match := pattern.match(uses):
            return match.group(1).rstrip("/")
    return None


def direct_deps(root: Path, job: dict) -> set[str]:
    """Paths a job of internal.yml uses directly."""
    deps = set()
    uses = [job.get("uses", "")] + [s.get("uses", "") for s in job.get("steps") or []]
    for value in uses:
        if value and (path := referenced(value)):
            deps.add(path)
    withs = [job.get("with")] + [s.get("with") for s in job.get("steps") or []]
    for value in strings(withs):
        candidate = value.strip().rstrip("/")
        if candidate and ".." not in candidate and (root / candidate).exists():
            deps.add(candidate)
    return deps


def uses_in(root: Path, path: str) -> set[str]:
    """Repository paths referenced by a workflow file or an action directory."""
    target = root / path
    if target.is_dir():
        target = next(
            (
                target / n
                for n in ("action.yml", "action.yaml")
                if (target / n).exists()
            ),
            None,
        )
    if target is None or not target.is_file() or target.suffix not in (".yml", ".yaml"):
        return set()
    data = load(target)
    steps = list((data.get("runs") or {}).get("steps") or [])
    jobs = (data.get("jobs") or {}).values()
    values = [j.get("uses", "") for j in jobs]
    values += [s.get("uses", "") for j in jobs for s in j.get("steps") or []]
    values += [s.get("uses", "") for s in steps]
    return {p for v in values if v and (p := referenced(v))}


def closure(root: Path, start: set[str]) -> set[str]:
    seen: set[str] = set()
    todo = list(start)
    while todo:
        path = todo.pop()
        if path not in seen:
            seen.add(path)
            todo.extend(uses_in(root, path) - seen)
    return seen


def touched(deps: set[str], changed: list[str]) -> bool:
    return any(f == d or f.startswith(d + "/") for f in changed for d in deps)


def changed_jobs(new: dict, base: dict | None) -> set[str] | None:
    """Jobs whose definition differs from the base; None if any job may be affected."""
    if not base:
        return None
    if {**new, "jobs": None} != {**base, "jobs": None}:
        return None
    old = base.get("jobs") or {}
    names = {name for name, job in new["jobs"].items() if job != old.get(name)}
    return None if CHANGES_JOB in names else names


def select(
    root: Path, changed: list[str], event: str, base: dict | None = None
) -> list[str]:
    """Sorted ids of the gated jobs to run; base is internal.yml before the change."""
    internal = load(root / INTERNAL)
    jobs = internal["jobs"]
    gated = {name for name, job in jobs.items() if is_gated(job)}
    edited = changed_jobs(internal, base) if INTERNAL in changed else set()
    if event != "pull_request" or edited is None:
        return sorted(gated)
    hit = {
        n
        for n in gated
        if n in edited or touched(closure(root, direct_deps(root, jobs[n])), changed)
    }
    # Jobs linked by needs run together: one may need the output of another,
    # and a cleanup job must run with the jobs it cleans up after.
    links = {n: {m for m in needs_of(jobs[n]) if m in gated} for n in gated}
    for n in gated:
        for m in links[n]:
            links[m].add(n)
    selected, todo = set(), list(hit)
    while todo:
        n = todo.pop()
        if n not in selected:
            selected.add(n)
            todo.extend(links[n] - selected)
    return sorted(selected)


def check(root: Path) -> list[str]:
    """Errors in the gates and in the needs of the report job."""
    jobs = load(root / INTERNAL)["jobs"]
    errors = []
    for name, job in jobs.items():
        if is_gated(job):
            if gate(name) not in str(job["if"]):
                errors.append(
                    f"{INTERNAL}: job {name} has a gate on another job name; use {gate(name)}"
                )
            if CHANGES_JOB not in needs_of(job):
                errors.append(
                    f"{INTERNAL}: job {name} is gated but never needs changes"
                )
    report = needs_of(jobs.get(REPORT_JOB) or {})
    for name, job in jobs.items():
        after = REPORT_JOB in needs_of(job)  # runs once internal has passed
        if name != REPORT_JOB and not after and name not in report:
            errors.append(
                f"{INTERNAL}: job {REPORT_JOB} does not need {name}, so its failure would block nothing"
            )
    return errors


def git(*args: str) -> str | None:
    try:
        return subprocess.run(
            ["git", "-c", "safe.directory=*", *args],
            capture_output=True,
            text=True,
            check=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError) as error:
        print(f"::warning title=internal::git failed, running every job: {error}")
        return None


def changed_files() -> list[str] | None:
    out = git("diff", "--name-only", "HEAD^1", "HEAD")
    return None if out is None else [line for line in out.splitlines() if line]


def base_internal() -> dict | None:
    """internal.yml on the base of the pull request."""
    out = git("show", f"HEAD^1:{INTERNAL}")
    return None if out is None else yaml.safe_load(out)


def main(argv: list[str]) -> int:
    root = Path.cwd()
    if "--check" in argv:
        errors = check(root)
        print("\n".join(errors) or "OK")
        return 1 if errors else 0
    event = os.environ.get("EVENT", "")
    changed = changed_files() if event == "pull_request" else []
    base = base_internal() if INTERNAL in (changed or []) else None
    run = select(root, changed or [], event if changed is not None else "unknown", base)
    print(
        f"Event {event}, {len(changed or [])} changed file(s). Jobs to run: {', '.join(run) or 'none'}."
    )
    if output := os.environ.get("GITHUB_OUTPUT"):
        with open(output, "a") as handle:
            handle.write(f"run={json.dumps(run)}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
