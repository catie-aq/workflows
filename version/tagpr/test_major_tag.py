"""Tests of major_tag.py, with a real repository and a fake API."""

import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

import major_tag

NEW = "b" * 40
OLD = "a" * 40


@pytest.mark.parametrize(
    "tag, tags, expected",
    [
        ("v1.0.1", ["v1", "v1.0.0", "v1.0.1"], "v1"),
        ("v1.10.0", ["v1.9.0", "v1.10.0"], "v1"),
        ("v2.0.0", ["v1", "v1.4.0", "v2.0.0"], "v2"),
        # An old release run again must not take the callers back.
        ("v1.0.1", ["v1.0.1", "v1.1.0"], None),
        # A fix of an old major while a newer one exists.
        ("v1.4.1", ["v1.4.0", "v1.4.1", "v2.0.0"], "v1"),
        # Third-party tags and prereleases do not count.
        ("v1.0.1", ["v1.0.1", "v1.1.0-rc1", "sdk-v1.9.0", "1.9.0"], "v1"),
    ],
)
def test_the_major_tag_follows_the_highest_version(tag, tags, expected):
    assert major_tag.major_to_move(tag, tags) == expected


@pytest.mark.parametrize("tag", ["1.0.1", "v1", "v1.0", "v1.0.1-rc1", ""])
def test_another_format_is_refused(tag):
    with pytest.raises(ValueError):
        major_tag.major_to_move(tag, [tag])


@pytest.fixture
def run(tmp_path, monkeypatch):
    """Run main() on a repository with v1.0.0 and v1.0.1; returns the API calls."""

    def git(*args):
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.org"]
        subprocess.run(["git", *identity, *args], cwd=tmp_path, check=True)

    git("init", "-q")
    git("commit", "-q", "--allow-empty", "-m", "one")
    git("tag", "v1.0.0")
    git("tag", "v1.0.1")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("COMMIT", NEW)

    def call(tag, found):
        calls = []

        def api(method, path, body=None):
            calls.append((method, path, body))
            return found if method == "GET" else {}

        monkeypatch.setenv("TAG", tag)
        monkeypatch.setattr(major_tag, "api", api)
        return major_tag.main(), calls

    return call


def test_the_major_tag_is_moved(run):
    code, calls = run("v1.0.1", {"object": {"sha": OLD}})
    assert code == 0
    assert calls[1:] == [("PATCH", "git/refs/tags/v1", {"sha": NEW, "force": True})]


def test_the_major_tag_is_created_with_a_new_major(run):
    code, calls = run("v1.0.1", None)
    assert code == 0
    assert calls[1:] == [("POST", "git/refs", {"ref": "refs/tags/v1", "sha": NEW})]


def test_running_again_changes_nothing(run):
    code, calls = run("v1.0.1", {"object": {"sha": NEW}})
    assert code == 0
    assert [method for method, *_ in calls] == ["GET"]


def test_an_old_release_does_not_touch_the_api(run):
    assert run("v1.0.0", None) == (0, [])


def test_without_a_tag_the_run_fails(run):
    # The release exists but the callers would silently stay on the old version.
    code, calls = run("", None)
    assert (code, calls) == (1, [])


def test_a_refused_move_fails_the_run(run, monkeypatch):
    def refuse(*_):
        raise major_tag.PrereleaseError("PATCH: HTTP 403")

    run("v1.0.1", None)
    monkeypatch.setattr(major_tag, "api", refuse)
    assert major_tag.main() == 1
