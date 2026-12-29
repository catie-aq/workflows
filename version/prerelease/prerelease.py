"""Labels and development versions of pull requests.

`check` puts the label `patch` on a pull request without a level and, with the
label `prerelease`, gives its development version. `labels` creates the labels missing
in the repository. `clean` removes the development versions that a release
replaces. The releases themselves are made by tagpr (version/tagpr).

Uses only the standard library: the jobs run in a plain python image.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from collections.abc import Iterable

LEVELS = ("major", "minor", "patch")
PRERELEASE = "prerelease"
RELEASE_PULL = "tagpr"  # label tagpr puts on its own release pull request
RELEASE_HEAD = "tagpr-from-"  # its branch, known before the label is there

# name -> (color, description)
LABELS = {
    "major": ("b60205", "Breaking change: the next release raises the major number"),
    "minor": ("0e8a16", "New feature: the next release raises the minor number"),
    "patch": ("1d76db", "Fix: the next release raises the patch number (default)"),
    PRERELEASE: ("fbca04", "Publish a development version of this pull request"),
}

_RELEASE = re.compile(r"(\d+)\.(\d+)\.(\d+)")
_DEV = re.compile(r"(\d+)\.(\d+)\.(\d+)\.dev\d+")


class PrereleaseError(Exception):
    """The run cannot go on; the message says what to do."""


class ApiError(PrereleaseError):
    def __init__(self, message: str, status: int):
        super().__init__(message)
        self.status = status


def level_of(labels: Iterable[str]) -> str:
    """Strongest level of a pull request; without a label it is a patch."""
    names = set(labels)
    return next((level for level in LEVELS if level in names), "patch")


def dev_version(tags: Iterable[str], level: str, run_number: int) -> str:
    """Last X.Y.Z tag raised by `level`, with the number of the run.

    The run number is unique in a workflow, so two pull requests never take the
    same version and no counter has to be kept.
    """
    releases = [m for tag in tags if (m := _RELEASE.fullmatch(tag))]
    last = max((tuple(map(int, m.groups())) for m in releases), default=(0, 0, 0))
    major, minor, patch = last
    raised = {
        "major": (major + 1, 0, 0),
        "minor": (major, minor + 1, 0),
        "patch": (major, minor, patch + 1),
    }[level]
    return f"{'.'.join(map(str, raised))}.dev{run_number}"


def stale_dev(tags: Iterable[str], release: str) -> list[str]:
    """Development tags of versions up to `release`, that version included."""
    match = _RELEASE.fullmatch(release)
    if match is None:
        raise PrereleaseError(f"Version {release!r} must be X.Y.Z.")
    limit = tuple(map(int, match.groups()))
    return sorted(
        tag
        for tag in tags
        if (m := _DEV.fullmatch(tag)) and tuple(map(int, m.groups())) <= limit
    )


def _git(*args: str) -> str:
    # The checkout belongs to another user than the one of the job container.
    command = ["git", "-c", "safe.directory=*", *args]
    return subprocess.run(command, check=True, capture_output=True, text=True).stdout


def api(method: str, path: str, body: dict | None = None) -> dict | None:
    """Call the API of the repository; None when there is nothing (left) to do."""
    request = urllib.request.Request(
        f"{os.environ['GITHUB_API_URL']}/repos/{os.environ['GITHUB_REPOSITORY']}/{path}",
        method=method,
        data=json.dumps(body).encode() if body else None,
        headers={
            "Authorization": f"Bearer {os.environ['TOKEN']}",
            "Accept": "application/vnd.github+json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read() or "{}")
    except urllib.error.HTTPError as error:
        missing = method in ("GET", "DELETE") and error.code == 404
        # The tag to delete is already gone, or another run created the label.
        done = error.code == 422 and (method == "DELETE" or path == "labels")
        if missing or done:
            return None
        raise ApiError(f"{method} {path}: HTTP {error.code}", error.code) from error
    except OSError as error:  # no connection, connection dropped, timeout
        raise PrereleaseError(f"{method} {path}: {error}") from error


def create_label(name: str) -> None:
    """Create a label if it is missing, with its color and description."""
    color, description = LABELS[name]
    body = {"name": name, "color": color, "description": description}
    if api("GET", f"labels/{name}") is None and api("POST", "labels", body):
        print(f"Created the label {name}.")


def show_level(number: str, labels: list[str], level: str) -> None:
    """Keep exactly one level label on the pull request, the strongest."""
    try:
        if level not in labels:
            # Adding a missing label would create it without color or description.
            create_label(level)
            api("POST", f"issues/{number}/labels", {"labels": [level]})
        for other in LEVELS:
            if other != level and other in labels:
                api("DELETE", f"issues/{number}/labels/{other}")
    except ApiError as error:
        if error.status != 403:
            raise
        # A fork or Dependabot only gets a read token. The level counts anyway.
        print(f"::notice title=version::Level {level}, the labels cannot be changed.")


def prereleases() -> bool:
    """False for a project without development versions (input prereleases)."""
    return os.environ.get("PRERELEASES") != "false"


def check() -> None:
    number = os.environ["PULL_REQUEST"]
    # Read now, not in the event: a label may have changed since.
    pull = api("GET", f"pulls/{number}")
    if pull is None:
        raise PrereleaseError(f"Pull request {number} not found.")
    labels = [label["name"] for label in pull["labels"]]
    level = level_of(labels)
    if RELEASE_PULL not in labels and not pull["head"]["ref"].startswith(RELEASE_HEAD):
        show_level(number, labels, level)
    version = ""
    # A label changed after the merge also starts a run: nothing to publish then.
    if prereleases() and PRERELEASE in labels and pull["state"] == "open":
        tags = _git("tag", "--list").split()
        version = dev_version(tags, level, int(os.environ["RUN_NUMBER"]))
        # A label change starts a new run: the commit keeps the version it has.
        prefix = version.rpartition(".")[0] + ".dev"
        here = _git("tag", "--points-at", "HEAD").split()
        version = next((tag for tag in here if tag.startswith(prefix)), version)
        if version in tags and version not in here:
            raise PrereleaseError(
                f"{version} already exists on another commit. Push a new commit."
            )
    print(f"Level: {level}. Development version: {version or 'none'}.")
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
        output.write(f"version={version}\n")


def labels() -> None:
    for name in LABELS:
        if name != PRERELEASE or prereleases():
            create_label(name)


def clean() -> None:
    for tag in stale_dev(_git("tag", "--list").split(), os.environ["VERSION"]):
        # The release first: if the tag stays, the next release finds it again.
        release = api("GET", f"releases/tags/{tag}")
        if release:
            api("DELETE", f"releases/{release['id']}")
        api("DELETE", f"git/refs/tags/{tag}")
        print(f"Removed {tag}.")


def main() -> int:
    try:
        {"check": check, "labels": labels, "clean": clean}[os.environ["MODE"]]()
    except PrereleaseError as error:
        print(f"::error title=version::{error}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
