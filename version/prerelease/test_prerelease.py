import http.client
import subprocess
import sys
import urllib.error
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

import prerelease
from prerelease import PrereleaseError, dev_version, level_of, stale_dev


@pytest.mark.parametrize("level", ["major", "minor", "patch"])
def test_a_level_is_read_among_other_labels(level):
    assert level_of([level, "prerelease", "bug"]) == level


@pytest.mark.parametrize("labels", [[], ["prerelease"], ["tagpr", "tagpr:minor"]])
def test_no_level_is_a_patch(labels):
    assert level_of(labels) == "patch"


def test_the_strongest_level_wins():
    assert level_of(["patch", "minor", "major"]) == "major"


@pytest.mark.parametrize(
    "level, version",
    [("major", "1.0.0.dev57"), ("minor", "0.11.0.dev57"), ("patch", "0.10.1.dev57")],
)
def test_the_highest_release_is_raised(level, version):
    tags = ["0.9.0", "0.10.0", "v3.0.0", "2.0.0.dev4", "1.2", "latest"]
    assert dev_version(tags, level, 57) == version


def test_the_first_version_starts_from_zero():
    assert dev_version([], "minor", 1) == "0.1.0.dev1"


def test_only_development_versions_up_to_the_release_are_stale():
    tags = ["0.2.0", "0.2.1.dev3", "0.3.0.dev12", "0.3.1.dev13", "1.0.0.dev9", "0.3.0"]
    assert stale_dev(tags, "0.3.0") == ["0.2.1.dev3", "0.3.0.dev12"]


def test_cleaning_needs_a_release_version():
    with pytest.raises(PrereleaseError):
        stale_dev([], "0.3.0.dev1")


@pytest.fixture
def repo(tmp_path, monkeypatch):
    def git(*args):
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.org"]
        subprocess.run(["git", *identity, *args], cwd=tmp_path, check=True)

    git("init", "-q")
    git("commit", "-q", "--allow-empty", "-m", "one")
    git("tag", "0.2.0")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GITHUB_OUTPUT", str(tmp_path / "output"))
    monkeypatch.setenv("RUN_NUMBER", "57")
    monkeypatch.setenv("MODE", "check")
    return git


def run_check(monkeypatch, *labels, head="feat/x", status=None, state="open"):
    """Run `check` on a pull request; returns the exit code and the API writes."""
    writes = []

    def api(method, path, body=None):
        if method == "GET":
            if path.startswith("labels/"):
                return {"name": path}
            named = [{"name": name} for name in labels]
            return {"labels": named, "head": {"ref": head}, "state": state}
        if status:
            raise prerelease.ApiError("refused", status)
        writes.append((method, path, body))

    monkeypatch.setattr(prerelease, "api", api)
    monkeypatch.setenv("PULL_REQUEST", "7")
    return prerelease.main(), writes


def test_a_pull_request_without_level_gets_patch(repo, monkeypatch):
    patch = ("POST", "issues/7/labels", {"labels": ["patch"]})
    assert run_check(monkeypatch, "bug") == (0, [patch])


def test_patch_leaves_when_a_stronger_level_is_added(repo, monkeypatch):
    removed = ("DELETE", "issues/7/labels/patch", None)
    assert run_check(monkeypatch, "patch", "minor") == (0, [removed])
    assert run_check(monkeypatch, "minor") == (0, [])


@pytest.mark.parametrize(
    "labels, head",
    [(["tagpr"], "x"), ([], "tagpr-from-0.1.6"), (["tagpr"], "tagpr-from-1")],
)
def test_the_release_pull_request_is_left_alone(repo, monkeypatch, labels, head):
    assert run_check(monkeypatch, *labels, head=head) == (0, [])


def test_a_merged_pull_request_gets_no_version(repo, monkeypatch, tmp_path):
    run_check(monkeypatch, "minor", "prerelease", state="closed")
    assert (tmp_path / "output").read_text() == "version=\n"


@pytest.mark.parametrize(
    "method, path, accepted",
    [
        ("DELETE", "git/refs/tags/0.3.0.dev1", True),
        ("POST", "labels", True),
        ("POST", "issues/7/labels", False),
    ],
)
def test_only_expected_refusals_are_ignored(monkeypatch, method, path, accepted):
    def refuse(request, timeout):
        raise urllib.error.HTTPError(request.full_url, 422, "", None, None)

    monkeypatch.setattr(prerelease.urllib.request, "urlopen", refuse)
    for name in ("GITHUB_API_URL", "GITHUB_REPOSITORY", "TOKEN"):
        monkeypatch.setenv(name, "https://example.org")
    if accepted:
        assert prerelease.api(method, path) is None
    else:
        with pytest.raises(PrereleaseError):
            prerelease.api(method, path)


def test_a_dropped_connection_is_explained(monkeypatch):
    def drop(request, timeout):
        raise http.client.RemoteDisconnected("closed")

    monkeypatch.setattr(prerelease.urllib.request, "urlopen", drop)
    for name in ("GITHUB_API_URL", "GITHUB_REPOSITORY", "TOKEN"):
        monkeypatch.setenv(name, "https://example.org")
    with pytest.raises(PrereleaseError, match="closed"):
        prerelease.api("GET", "labels/minor")


def test_a_read_only_token_does_not_fail_the_check(repo, monkeypatch):
    assert run_check(monkeypatch, status=403)[0] == 0
    assert run_check(monkeypatch, status=500)[0] == 1


def test_check_writes_the_version_only_with_the_label(repo, monkeypatch, tmp_path):
    assert run_check(monkeypatch, "minor")[0] == 0
    assert (tmp_path / "output").read_text() == "version=\n"
    assert run_check(monkeypatch, "minor", "prerelease")[0] == 0
    assert (tmp_path / "output").read_text().endswith("version=0.3.0.dev57\n")


def test_a_commit_keeps_its_version(repo, monkeypatch, capsys, tmp_path):
    repo("tag", "0.3.0.dev57")
    assert run_check(monkeypatch, "minor", "prerelease")[0] == 0
    monkeypatch.setenv("RUN_NUMBER", "58")
    assert run_check(monkeypatch, "minor", "prerelease")[0] == 0
    assert (tmp_path / "output").read_text() == "version=0.3.0.dev57\n" * 2
    assert run_check(monkeypatch, "major", "prerelease")[0] == 0
    assert (tmp_path / "output").read_text().endswith("version=1.0.0.dev58\n")
    monkeypatch.setenv("RUN_NUMBER", "57")
    repo("commit", "-q", "--allow-empty", "-m", "two")
    assert run_check(monkeypatch, "minor", "prerelease")[0] == 1
    assert "already exists on another commit" in capsys.readouterr().out


def test_clean_removes_the_release_then_the_tag(repo, monkeypatch):
    for tag in ("0.3.0", "0.3.0.dev4", "0.3.0.dev5", "0.4.0.dev6"):
        repo("tag", tag)
    calls = []

    def api(method, path):
        calls.append((method, path))
        return {"id": 8} if path == "releases/tags/0.3.0.dev4" else None

    monkeypatch.setattr(prerelease, "api", api)
    monkeypatch.setenv("MODE", "clean")
    monkeypatch.setenv("VERSION", "0.3.0")
    assert prerelease.main() == 0
    assert calls == [
        ("GET", "releases/tags/0.3.0.dev4"),
        ("DELETE", "releases/8"),
        ("DELETE", "git/refs/tags/0.3.0.dev4"),
        ("GET", "releases/tags/0.3.0.dev5"),
        ("DELETE", "git/refs/tags/0.3.0.dev5"),
    ]


def test_only_missing_labels_are_created(monkeypatch):
    created = []

    def api(method, path, body=None):
        if method == "POST":
            created.append(body["name"])
            return body
        return {"name": "minor"} if path == "labels/minor" else None

    monkeypatch.setattr(prerelease, "api", api)
    monkeypatch.setenv("MODE", "labels")
    assert prerelease.main() == 0
    assert created == ["major", "patch", "prerelease"]


def test_without_prereleases_the_label_is_not_created(monkeypatch):
    created = []

    def api(method, path, body=None):
        if method == "POST":
            created.append(body["name"])
            return body

    monkeypatch.setattr(prerelease, "api", api)
    monkeypatch.setenv("MODE", "labels")
    monkeypatch.setenv("PRERELEASES", "false")
    assert prerelease.main() == 0
    assert created == ["major", "minor", "patch"]


def test_without_prereleases_the_label_gives_no_version(repo, monkeypatch, tmp_path):
    monkeypatch.setenv("PRERELEASES", "false")
    assert run_check(monkeypatch, "minor", "prerelease") == (0, [])
    assert (tmp_path / "output").read_text() == "version=\n"
