# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml>=6"]
# ///
"""Check the structure rules of the monorepo.

Rules (see README):
- every file of .github/workflows/ starts with a known prefix;
- a shared file (anything but internal-*) is only triggered by workflow_call
  and has its documentation in docs/<name>.md;
- a pipeline (pipeline-*) has no steps and only calls workflows of this
  repository, by local path, that exist;
- a workflow never reads the triggering event and only calls actions.

Usage: uv run scripts/lint_structure.py [repository root]
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

PREFIXES = (
    "ci-",
    "version-",
    "delivery-",
    "deploy-",
    "python-",
    "ros-",
    "zephyr-",
    "pipeline-",
    "internal-",
)
EVENT_CONTEXT = re.compile(
    r"github\.(event_name|event\b|event\.|ref_type|ref_name|ref\b|head_ref|base_ref)"
)
LOCAL_WORKFLOW = re.compile(r"^\./\.github/workflows/([\w.-]+\.ya?ml)$")


def _triggers(doc: dict) -> dict:
    # PyYAML (YAML 1.1) reads the bare key `on` as the boolean True.
    on = doc.get("on", doc.get(True))
    if isinstance(on, str):
        return {on: None}
    if isinstance(on, list):
        return {name: None for name in on}
    return on or {}


def check_file(path: Path, root: Path) -> list[str]:
    name = path.name
    rel = path.relative_to(root)
    if not name.startswith(PREFIXES):
        return [f"{rel}: unknown prefix, expected one of {', '.join(PREFIXES)}"]
    if name.startswith("internal-"):
        return []

    errors: list[str] = []
    text = path.read_text()
    doc = yaml.safe_load(text) or {}
    triggers = _triggers(doc)
    if set(triggers) != {"workflow_call"}:
        errors.append(
            f"{rel}: a shared file is only triggered by workflow_call, found {sorted(map(str, triggers))}"
        )
    if not (root / "docs" / f"{path.stem}.md").is_file():
        errors.append(f"{rel}: missing documentation docs/{path.stem}.md")

    jobs = doc.get("jobs") or {}
    if name.startswith("pipeline-"):
        for job_id, job in jobs.items():
            if "steps" in job:
                errors.append(
                    f"{rel}: job {job_id}: a pipeline has no steps, only calls to workflows"
                )
                continue
            uses = job.get("uses", "")
            match = LOCAL_WORKFLOW.match(uses)
            if not match:
                errors.append(
                    f"{rel}: job {job_id}: a pipeline calls workflows by local path (./.github/workflows/...), found {uses!r}"
                )
            elif not (root / ".github" / "workflows" / match.group(1)).is_file():
                errors.append(
                    f"{rel}: job {job_id}: called workflow {match.group(1)} does not exist"
                )
    else:
        if EVENT_CONTEXT.search(text):
            errors.append(
                f"{rel}: a workflow never reads the triggering event (github.event_name, github.ref...): take it as an input"
            )
        for job_id, job in jobs.items():
            if "uses" in job:
                errors.append(
                    f"{rel}: job {job_id}: a workflow calls only actions, not workflows"
                )
    return errors


def check(root: Path) -> list[str]:
    workflows = root / ".github" / "workflows"
    errors: list[str] = []
    for path in sorted(workflows.glob("*.y*ml")):
        errors.extend(check_file(path, root))
    return errors


def main() -> int:
    root = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).resolve().parent.parent
    )
    errors = check(root)
    for error in errors:
        print(f"::error::{error}")
    if not errors:
        print("OK")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
