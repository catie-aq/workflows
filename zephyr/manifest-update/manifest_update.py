"""Move the revisions of a west manifest to the last commit of each repository.

Only the projects of the organization that runs the workflow, pinned on a full
commit, are updated: a tag or a branch is a choice of the project. The revisions
are replaced at their place in the text, so comments and layout are kept.
Nothing is written unless every repository has answered and the result, read
again, differs from the manifest by the expected revisions only.

Environment: MANIFEST, TOKEN, and GITHUB_REPOSITORY_OWNER, GITHUB_API_URL,
GITHUB_OUTPUT, RUNNER_TEMP given by GitHub Actions.
"""

from __future__ import annotations

import http.client
import os
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import NoReturn

# Where action.yml puts PyYAML when the image does not have it.
sys.path.append(os.path.join(os.environ["RUNNER_TEMP"], "zephyr-manifest-update"))

import yaml

COMMIT = re.compile(r"[0-9a-f]{40}")
GITHUB_URL = re.compile(
    r"(?:https://|(?:ssh://)?git@)github\.com[:/]([\w.-]+)/([\w.-]+?)(?:\.git)?/?",
    re.ASCII,
)
ATTEMPTS = 3


def one_line(text: str) -> str:
    """The text of a manifest cannot start a line, so not a workflow command."""
    return " ".join(text.split())


def fail(message: str) -> NoReturn:
    print(f"::error title=zephyr-manifest-update::{one_line(message)}")
    sys.exit(1)


def child(node: yaml.Node | None, key: str) -> yaml.Node | None:
    if isinstance(node, yaml.MappingNode):
        for name, value in node.value:
            if name.value == key:
                return value
    return None


def text_of(node: yaml.Node | None, key: str) -> str:
    value = child(node, key)
    return value.value if isinstance(value, yaml.ScalarNode) else ""


def items(node: yaml.Node | None) -> list[yaml.Node]:
    return node.value if isinstance(node, yaml.SequenceNode) else []


def read_projects(path: str, text: str) -> list[tuple[str, str, yaml.Node | None]]:
    """Name, URL and revision node (None without revision) of each project."""
    try:
        manifest = child(yaml.compose(text), "manifest")
    except yaml.YAMLError as error:
        fail(f"{path}: not valid YAML. {error}")
    projects = items(child(manifest, "projects"))
    if not projects:
        fail(f"{path}: no manifest.projects list.")
    remotes = {
        text_of(remote, "name"): text_of(remote, "url-base")
        for remote in items(child(manifest, "remotes"))
    }
    default = text_of(child(manifest, "defaults"), "remote")
    found = []
    for project in projects:
        name = text_of(project, "name")
        if not name:
            fail(f"{path}: a project has no name (line {project.start_mark.line + 1}).")
        if child(project, "<<") is not None:
            fail(f"{path}: project {name} uses a merge key (<<), not supported.")
        revision = child(project, "revision")
        url = text_of(project, "url")
        if not url:
            base = remotes.get(text_of(project, "remote") or default)
            if not base:
                fail(f"{path}: project {name} has no known remote.")
            url = f"{base.rstrip('/')}/{text_of(project, 'repo-path') or name}"
        found.append((name, url, revision))
    return found


def last_commit(repository: str) -> tuple[str, str]:
    """Last commit of the default branch, or an empty string and the reason."""
    request = urllib.request.Request(
        f"{os.environ['GITHUB_API_URL']}/repos/{repository}/commits/HEAD",
        headers={
            "Accept": "application/vnd.github.sha",
            "Authorization": f"Bearer {os.environ['TOKEN'].strip()}",
        },
    )
    reason = ""
    for attempt in range(ATTEMPTS):
        if attempt:
            time.sleep(float(os.environ.get("RETRY_DELAY", "5")))
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                commit = response.read().decode(errors="replace").strip()
            if COMMIT.fullmatch(commit):
                return commit, ""
            return "", "the answer is not a commit"
        except urllib.error.HTTPError as error:
            reason = f"HTTP {error.code}"
            if error.code < 500 and error.code != 429:
                break
        except (OSError, http.client.HTTPException) as error:
            reason = str(getattr(error, "reason", error)) or type(error).__name__
    return "", reason


def main() -> None:
    path = os.environ["MANIFEST"]
    if not os.environ["TOKEN"].strip():
        fail("The input token is empty.")
    if not Path(path).is_file():
        fail(f"{path}: file not found.")
    try:
        text = Path(path).read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        fail(f"{path}: not encoded in UTF-8.")

    owner = os.environ["GITHUB_REPOSITORY_OWNER"]
    pinned = []
    for index, (name, url, revision) in enumerate(read_projects(path, text)):
        match = GITHUB_URL.fullmatch(url)
        reason = ""
        if match is None or match[1].lower() != owner.lower():
            reason = f"{url} is not a repository of {owner}"
        elif revision is None:
            reason = "it has no revision of its own"
        elif not isinstance(revision, yaml.ScalarNode):
            fail(f"{path}: the revision of project {name} is not a text.")
        elif not COMMIT.fullmatch(revision.value):
            reason = f"{revision.value} is not a full commit"
        if reason:
            print(one_line(f"Left as it is: {name}, {reason}."))
        else:
            pinned.append((index, f"{match[1]}/{match[2]}", revision))
    if not pinned:
        fail(f"{path}: no project of {owner} is pinned on a commit, nothing to follow.")

    with ThreadPoolExecutor(max_workers=8) as pool:
        answers = list(
            pool.map(last_commit, [repository for _, repository, _ in pinned])
        )
    refused = [
        f"{repository} ({reason})"
        for (_, repository, _), (_, reason) in zip(pinned, answers)
        if reason
    ]
    if refused:
        fail(
            f"No last commit for {', '.join(refused)}. {path} is unchanged. Check "
            "that the repository exists and that the token can read it."
        )

    # Every value as text: a commit can look like a number.
    expected = yaml.load(text, Loader=yaml.BaseLoader)
    lines = []
    # From the end, so that the positions of the other revisions stay right.
    for (index, repository, revision), (new, _) in reversed(list(zip(pinned, answers))):
        old = revision.value
        if new == old:
            continue
        start, end = revision.start_mark.index, revision.end_mark.index
        text = text[:start] + text[start:end].replace(old, new) + text[end:]
        expected["manifest"]["projects"][index]["revision"] = new
        url = f"https://github.com/{repository}"
        lines.insert(
            0,
            f"- [{repository}]({url}): `{old[:7]}` to `{new[:7]}` "
            f"([changes]({url}/compare/{old}...{new}))\n",
        )
    if yaml.load(text, Loader=yaml.BaseLoader) != expected:
        fail(
            f"The new revisions cannot be written safely, {path} is unchanged. Check "
            "that each project has a single revision, without YAML alias."
        )
    Path(path).write_bytes(text.encode("utf-8"))

    report = "".join(lines) or "No revision to update.\n"
    print(report, end="")
    summary = Path(os.environ["RUNNER_TEMP"]) / "zephyr-manifest-update.md"
    summary.write_text(report, encoding="utf-8")
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
        output.write(f"summary={summary}\n")


if __name__ == "__main__":
    main()
