"""Tests of tag.sh, with a fake docker placed first on PATH."""

import os
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent / "tag.sh"

FAKE_DOCKER = """#!/usr/bin/env bash
echo "$*" >>"$FAKE_LOG"
if [ "$3" = create ]; then exit "${FAKE_CREATE_CODE:-0}"; fi
printf '%s' "$FAKE_STDOUT"
printf '%s' "$FAKE_STDERR" >&2
exit "$FAKE_CODE"
"""

IMAGE_JSON = '{"config": {"Labels": {"org.opencontainers.image.revision": "%s"}}}'
CREATE = (
    "buildx imagetools create --prefer-index=false"
    " --tag ghcr.io/o/r:3.14.2 ghcr.io/o/r:sha-abc"
)


@pytest.fixture
def run(tmp_path):
    """Run tag.sh and return the process and the calls made to docker."""
    log = tmp_path / "calls"

    def fake(name, content):
        (tmp_path / name).write_text(content)
        (tmp_path / name).chmod(0o755)

    fake("docker", FAKE_DOCKER)

    def _run(version="3.14.2", stdout="", stderr="", code=0, create_code=0, jq=None):
        if jq is not None:
            fake("jq", jq)
        env = os.environ | {
            "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}",
            "IMAGE": "ghcr.io/o/r",
            "SOURCE_TAG": "sha-abc",
            "VERSION": version,
            "COMMIT": "abc",
            "FAKE_LOG": str(log),
            "FAKE_STDOUT": stdout,
            "FAKE_STDERR": stderr,
            "FAKE_CODE": str(code),
            "FAKE_CREATE_CODE": str(create_code),
        }
        result = subprocess.run(
            ["bash", str(SCRIPT)],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        return result, log.read_text().splitlines() if log.exists() else []

    return _run


def test_a_missing_version_is_added(run):
    result, calls = run(stderr="ERROR: ghcr.io/o/r:3.14.2: not found", code=1)
    assert result.returncode == 0 and calls[-1] == CREATE
    assert "published as" in result.stdout


def test_a_version_of_the_same_commit_is_kept(run):
    result, calls = run(stdout=IMAGE_JSON % "abc")
    assert result.returncode == 0 and CREATE not in calls
    assert "already published from this commit" in result.stdout


def test_the_revision_of_an_index_is_read(run):
    result, calls = run(stdout='{"linux/amd64": ' + IMAGE_JSON % "abc" + "}")
    assert result.returncode == 0 and CREATE not in calls
    assert "already published from this commit" in result.stdout


def test_another_missing_reference_is_not_a_missing_version(run):
    result, calls = run(stderr="ERROR: ghcr.io/o/r@sha256:abc: not found", code=1)
    assert result.returncode == 1 and CREATE not in calls
    assert "Could not read" in result.stdout


@pytest.mark.parametrize(
    "stdout",
    [
        IMAGE_JSON % "def",
        '{"config": {}}',
        '{"linux/amd64": ' + IMAGE_JSON % "def" + "}",
    ],
)
def test_a_version_of_another_commit_is_refused(run, stdout):
    result, calls = run(stdout=stdout)
    assert result.returncode == 1 and CREATE not in calls
    assert "already published from another commit" in result.stdout


@pytest.mark.parametrize(
    "stderr",
    [
        "ERROR: 403 Forbidden",
        "ERROR: dial tcp: lookup ghcr.io: no such host",
        "ERROR: context deadline exceeded",
    ],
)
def test_an_unreachable_registry_is_not_a_missing_version(run, stderr):
    result, calls = run(stderr=stderr, code=1)
    assert result.returncode == 1 and CREATE not in calls
    assert "Could not read" in result.stdout and stderr in result.stdout


@pytest.mark.parametrize("version", ["", "v3.14.2", "3.14", "3.14.2-rc1", "latest"])
def test_a_malformed_version_is_refused(run, version):
    result, calls = run(version=version)
    assert result.returncode == 1 and calls == []
    assert "is not a version X.Y.Z" in result.stdout


def test_a_missing_jq_is_not_another_commit(run):
    result, calls = run(stdout=IMAGE_JSON % "abc", jq="#!/bin/sh\nexit 127\n")
    assert result.returncode == 1 and CREATE not in calls
    assert "::error title=docker-tag::Could not read" in result.stdout
    assert "another commit" not in result.stdout


def test_a_failed_tag_is_reported(run):
    result, _ = run(
        stderr="ERROR: ghcr.io/o/r:3.14.2: not found", code=1, create_code=2
    )
    assert result.returncode == 1
    assert "::error title=docker-tag::Could not add" in result.stdout
    assert "published as" not in result.stdout
