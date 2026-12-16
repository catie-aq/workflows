"""Write the version of the project in uv.lock, after tagpr raised it.

Only this line changes in a release. `uv lock` would resolve the dependencies
again: it may run their code next to the token of tagpr, or change one of them.

Usage: lock_version.py <directory of the project>, from the repository root.
"""

from __future__ import annotations

import re
import sys
import tomllib
from pathlib import Path


def set_version(lock: str, name: str, version: str) -> str:
    name = re.sub(r"[-_.]+", "-", name).lower()  # as uv writes it
    pattern = rf'(^\[\[package\]\]\nname = "{re.escape(name)}"\nversion = ")[^"]*"'
    lock, count = re.subn(
        pattern, lambda m: f'{m[1]}{version}"', lock, flags=re.MULTILINE
    )
    if count != 1:
        raise SystemExit(f"uv.lock: expected one package {name}, found {count}.")
    return lock


def main(directory: str) -> None:
    root = Path.cwd().resolve()
    folder = (root / directory).resolve()
    project = tomllib.loads((folder / "pyproject.toml").read_text("utf-8"))["project"]
    # In a workspace, the lock is in a parent folder.
    while not (path := folder / "uv.lock").is_file():
        if folder == root or root not in folder.parents:
            return
        folder = folder.parent
    lock = path.read_text("utf-8")
    path.write_text(set_version(lock, project["name"], project["version"]), "utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
