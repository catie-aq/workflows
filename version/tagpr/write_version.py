"""Write the version of a Zephyr application in its VERSION file, after tagpr raised it.

tagpr gives the new version in TAGPR_NEXT_VERSION. Only the numbers change:
the other lines, their order and the line endings are kept as they are.

Usage: python3 -I write_version.py <directory of the application>, from the repository root.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

REQUIRED_FIELDS = ("VERSION_MAJOR", "VERSION_MINOR", "PATCHLEVEL")
OPTIONAL_FIELDS = ("VERSION_TWEAK", "EXTRAVERSION")


def raise_version(text: str, version: str) -> str:
    match = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", version)
    if match is None:
        raise SystemExit(
            f"Version {version!r} is not X.Y.Z (for example 1.2.3 or v1.2.3)."
        )
    major, minor, patch = match.groups()
    values = {
        "VERSION_MAJOR": major,
        "VERSION_MINOR": minor,
        "PATCHLEVEL": patch,
        "VERSION_TWEAK": "0",
        "EXTRAVERSION": "",
    }
    for field in REQUIRED_FIELDS + OPTIONAL_FIELDS:
        pattern = rf"^{field}[ \t]*=[^\r\n]*"
        line = f"{field} = {values[field]}".rstrip()  # no trailing space when empty
        text, count = re.subn(
            pattern, lambda _, line=line: line, text, flags=re.MULTILINE
        )
        if field in REQUIRED_FIELDS and count != 1:
            raise SystemExit(f"VERSION: expected one {field} line, found {count}.")
    return text


def main(directory: str) -> None:
    version = os.environ.get("TAGPR_NEXT_VERSION")
    if version is None:
        raise SystemExit("TAGPR_NEXT_VERSION is not set.")
    path = Path(directory) / "VERSION"
    if not path.is_file():
        raise SystemExit(f"{path}: VERSION file not found.")
    with path.open(encoding="utf-8", newline="") as file:
        text = file.read()
    text = raise_version(text, version)
    with path.open("w", encoding="utf-8", newline="") as file:
        file.write(text)


if __name__ == "__main__":
    main(sys.argv[1])
