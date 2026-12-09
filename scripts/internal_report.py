# /// script
# requires-python = ">=3.10"
# ///
"""Report of the internal.yml run: which sections failed, and why.

Run by the last job of internal.yml, internal, once every section is done.
Reads the results of the sections (NEEDS, the toJSON of the needs context),
then, for each failed job of the run, asks the GitHub API for its failed step,
its error annotations and the end of its log. Writes:
- the run summary (GITHUB_STEP_SUMMARY);
- the comment posted on the pull request (REPORT_PATH);
- one ::error line per failed section;
- failed=true or false to GITHUB_OUTPUT.

Uses only the standard library: the job runs in a plain python image.
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.request
from collections.abc import Mapping

ICONS = {"success": "✅", "failure": "❌", "cancelled": "🚫", "skipped": "⏭️"}
BAD = ("failure", "cancelled")
EXCERPT_LINES = 15
ANSI = re.compile(r"\x1b\[[0-9;]*m")
TIMESTAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T[\d:.]+Z ?")
GENERIC = re.compile(r"^Process completed with exit code \d+\.$")


def excerpt(log: str, limit: int = EXCERPT_LINES) -> list[str]:
    """Last meaningful lines of a job log before its final error."""
    lines = [
        ANSI.sub("", TIMESTAMP.sub("", line)).rstrip() for line in log.splitlines()
    ]
    end = len(lines)
    for i in range(len(lines) - 1, -1, -1):
        if lines[i].startswith("##[error]"):
            end = i
            break
    kept = []
    in_step_header = False  # "Run <script>" group: the script echo, not output
    for line in lines[:end]:
        if line.startswith("##[group]Run "):
            in_step_header = True
        elif line.startswith("##[endgroup]"):
            in_step_header = False
        elif (
            not in_step_header
            and line.strip()
            and not line.startswith(("##[", "[command]"))
        ):
            kept.append(line)
    return kept[-limit:]


def jobs_of(section: str, jobs: list[dict]) -> list[dict]:
    """Jobs of the run that belong to a section (job id in internal.yml)."""
    return [
        j for j in jobs if j["name"] == section or j["name"].startswith(f"{section} / ")
    ]


def render(
    needs: dict, details: dict[str, list[dict]], run_url: str
) -> tuple[str, list[str]]:
    """Markdown report and the list of failed sections."""
    failed = [name for name, need in needs.items() if need["result"] in BAD]
    title = (
        f"❌ {len(failed)} section(s) failed" if failed else "✅ All sections passed"
    )
    out = [f"## internal: {title}", "", "| Section | Result |", "| --- | --- |"]
    for name, need in needs.items():
        result = need["result"]
        out.append(f"| `{name}` | {ICONS.get(result, '')} {result} |")
    if failed:
        out += ["", "### What went wrong", ""]
    for name in failed:
        jobs = details.get(name, [])
        if not jobs:
            out += [f"**`{name}`**: {needs[name]['result']}, no failed job found.", ""]
        for job in jobs:
            step = job.get("step") or "unknown step"
            out += [f"**[`{job['name']}`]({job['url']})**, step *{step}*", ""]
            out += [
                f"- `{a['title'] or 'error'}`: {a['message']}"
                for a in job.get("annotations", [])
            ]
            if job.get("excerpt"):
                out += ["", "```text", *job["excerpt"], "```"]
            out.append("")
    out += ["", f"[Open the run]({run_url})", ""]
    out.append(
        "Skipped jobs are not affected by this change, or do not apply to this event (direct delivery is not run on main)."
    )
    return "\n".join(out) + "\n", failed


class _NoAuthRedirect(urllib.request.HTTPRedirectHandler):
    """Drop the token on redirects: job logs redirect to a storage host."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None:
            new.remove_header("Authorization")
        return new


OPENER = urllib.request.build_opener(_NoAuthRedirect)


def api(url: str, token: str) -> bytes:
    request = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
        },
    )
    with OPENER.open(request, timeout=30) as response:
        return response.read()


def failed_jobs(env: Mapping[str, str]) -> list[dict]:
    """Failed jobs of this run attempt, with step, annotations and log excerpt."""
    base = f"{env['GITHUB_API_URL']}/repos/{env['GITHUB_REPOSITORY']}"
    token = env["GITHUB_TOKEN"]
    url = (
        f"{base}/actions/runs/{env['GITHUB_RUN_ID']}"
        f"/attempts/{env.get('GITHUB_RUN_ATTEMPT', '1')}/jobs?per_page=100"
    )
    jobs = json.loads(api(url, token))["jobs"]
    result = []
    for job in jobs:
        if job.get("conclusion") != "failure":
            continue
        step = next(
            (
                s["name"]
                for s in job.get("steps", [])
                if s.get("conclusion") == "failure"
            ),
            None,
        )
        annotations = [
            {
                "title": a.get("title") or "",
                "message": a["message"].strip().splitlines()[0],
            }
            for a in json.loads(api(f"{job['check_run_url']}/annotations", token))
            if a.get("annotation_level") == "failure"
            and not GENERIC.match(a["message"].strip())
        ]
        try:
            log = api(f"{base}/actions/jobs/{job['id']}/logs", token).decode(
                errors="replace"
            )
        except OSError:
            log = ""
        result.append(
            {
                "name": job["name"],
                "url": job["html_url"],
                "step": step,
                "annotations": annotations,
                "excerpt": excerpt(log),
            }
        )
    return result


def main() -> int:
    env = os.environ
    needs = json.loads(env["NEEDS"])
    run_url = f"{env['GITHUB_SERVER_URL']}/{env['GITHUB_REPOSITORY']}/actions/runs/{env['GITHUB_RUN_ID']}"
    jobs: list[dict] = []
    if any(need["result"] in BAD for need in needs.values()):
        try:
            jobs = failed_jobs(env)
        except OSError as error:
            print(f"::warning title=internal::Could not read the failed jobs: {error}")
    details = {name: jobs_of(name, jobs) for name in needs}
    report, failed = render(needs, details, run_url)
    for path in (env.get("GITHUB_STEP_SUMMARY"), env.get("REPORT_PATH")):
        if path:
            with open(path, "w" if path == env.get("REPORT_PATH") else "a") as handle:
                handle.write(report)
    for name in failed:
        print(
            f"::error title=internal::Section {name} {needs[name]['result']}. Details in the run summary."
        )
    if env.get("GITHUB_OUTPUT"):
        with open(env["GITHUB_OUTPUT"], "a") as handle:
            handle.write(f"failed={'true' if failed else 'false'}\n")
    print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
