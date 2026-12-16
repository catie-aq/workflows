"""Put in French the fixed phrases of the release notes written by GitHub.

GitHub has no language setting for them, and tagpr writes them again at each
update. Works on the release pull request (PULL_REQUEST, JSON output of tagpr)
or on the release (TAG). A phrase that GitHub changes just stays in English.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "prerelease"))

from prerelease import PrereleaseError, api

PHRASES = (
    (r"^## What's Changed$", "## Changements"),
    (r"^### Other Changes$", "### Autres changements"),
    (r"^## New Contributors$", "## Nouveaux contributeurs"),
    (
        r"^(\* @\S+) made their first contribution in (https://\S+)$",
        r"\1 : première contribution dans \2",
    ),
    (r"^(\* .+) by (@\S+) in (https://\S+)$", r"\1, par \2 dans \3"),
    (r"^\*\*Full Changelog\*\*: ", "**Tous les commits** : "),
)


def translate(text: str) -> str:
    text = text.replace("\r\n", "\n")
    for pattern, french in PHRASES:
        text = re.sub(pattern, french, text, flags=re.MULTILINE)
    return text


def main() -> int:
    try:
        if pull := os.environ.get("PULL_REQUEST"):
            path = f"pulls/{json.loads(pull)['number']}"
            found = api("GET", path)
        elif tag := os.environ.get("TAG"):
            found = api("GET", f"releases/tags/{tag}")
            path = f"releases/{found['id']}" if found else ""
        else:
            return 0
        body = (found or {}).get("body") or ""
        if (french := translate(body)) != body:
            api("PATCH", path, {"body": french})
    except PrereleaseError as error:
        print(f"::warning title=version::Release notes left in English: {error}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
