"""Move the major tag (v1) to the release that was just published (v1.2.3).

For a repository of actions and reusable workflows: the projects call `@v1`, so
this is what gives them the new version. Reads TAG, the output of tagpr, and
COMMIT, the released commit. The tags of the checkout tell whether a higher
version of the same major exists: running an old release again never takes the
callers back. A new major gets its own tag, the previous one stays in place.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from collections.abc import Iterable
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "prerelease"))

from prerelease import PrereleaseError, api

VERSION = re.compile(r"v(\d+)\.(\d+)\.(\d+)")


def parse(tag: str) -> tuple[int, ...] | None:
    match = VERSION.fullmatch(tag)
    return tuple(map(int, match.groups())) if match else None


def major_to_move(tag: str, tags: Iterable[str]) -> str | None:
    """Name of the major tag to put on `tag`, None if a higher version has it."""
    version = parse(tag)
    if version is None:
        raise ValueError(f"'{tag}' is not a tag vX.Y.Z")
    others = [found for name in tags if (found := parse(name))]
    if any(o[0] == version[0] and o > version for o in others):
        return None
    return f"v{version[0]}"


def main() -> int:
    tag, commit = os.environ["TAG"], os.environ["COMMIT"]
    try:
        # The checkout belongs to another user than the one of the job container.
        command = ["git", "-c", "safe.directory=*", "tag", "--list"]
        tags = subprocess.run(command, check=True, capture_output=True, text=True)
        major = major_to_move(tag, tags.stdout.split())
        if major is None:
            print(f"A version above {tag} exists: its major tag stays in place.")
            return 0
        found = api("GET", f"git/ref/tags/{major}")
        if found is None:
            api("POST", "git/refs", {"ref": f"refs/tags/{major}", "sha": commit})
        elif found["object"]["sha"] != commit:
            api("PATCH", f"git/refs/tags/{major}", {"sha": commit, "force": True})
    except (ValueError, PrereleaseError) as error:
        print(
            f"::error title=version::The major tag was not moved: {error}. "
            "The callers keep the previous version: run this job again."
        )
        return 1
    print(f"{major} is on {tag} ({commit}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
