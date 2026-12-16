import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

import translate

URL = "https://github.com/o/r/pull"
NOTES = f"""## What's Changed
### ✨ Nouveautés
* Sort by name in lists by @a-b in {URL}/2
* Bump x by @dependabot[bot] in {URL}/3
## New Contributors
* @a-b made their first contribution in {URL}/2

**Full Changelog**: https://github.com/o/r/compare/0.1.0...0.2.0"""
FRENCH = f"""## Changements
### ✨ Nouveautés
* Sort by name in lists, par @a-b dans {URL}/2
* Bump x, par @dependabot[bot] dans {URL}/3
## Nouveaux contributeurs
* @a-b : première contribution dans {URL}/2

**Tous les commits** : https://github.com/o/r/compare/0.1.0...0.2.0"""


def test_fixed_phrases_are_translated_once():
    assert translate.translate(NOTES) == FRENCH
    assert translate.translate(NOTES.replace("\n", "\r\n")) == FRENCH
    assert translate.translate(FRENCH) == FRENCH


@pytest.mark.parametrize(
    "name, value, read, written",
    [
        ("PULL_REQUEST", json.dumps({"number": 7}), "pulls/7", "pulls/7"),
        ("TAG", "0.2.0", "releases/tags/0.2.0", "releases/9"),
    ],
)
def test_the_body_is_written_only_when_it_changes(
    monkeypatch, name, value, read, written
):
    bodies, writes = [NOTES, FRENCH], []

    def api(method, path, body=None):
        if method == "GET":
            assert path == read
            return {"id": 9, "body": bodies.pop(0)}
        writes.append((method, path, body))

    monkeypatch.setattr(translate, "api", api)
    monkeypatch.setenv(name, value)
    assert translate.main() == 0
    assert translate.main() == 0
    assert writes == [("PATCH", written, {"body": FRENCH})]


def test_a_refusal_never_fails_the_release(monkeypatch, capsys):
    def api(*args):
        raise translate.PrereleaseError("HTTP 500")

    monkeypatch.setattr(translate, "api", api)
    monkeypatch.setenv("TAG", "0.2.0")
    assert translate.main() == 0
    assert "::warning" in capsys.readouterr().out
