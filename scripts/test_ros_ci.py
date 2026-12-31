"""Tests of the shell steps of .github/workflows/ros-ci.yml.

The script text is read from the workflow, so the tests run what CI runs.
"""

import os
import re
import subprocess
from pathlib import Path

import pytest
import yaml

WORKFLOW = (
    Path(__file__).resolve().parent.parent / ".github" / "workflows" / "ros-ci.yml"
)

ACCEPTED = [".", "a/b", "./a/b/", "foo..bar", "my dir/x"]
REFUSED = ["/etc", "..", "../x", "a/..", "a/../b"]


def script(job: str, step: str) -> str:
    steps = yaml.safe_load(WORKFLOW.read_text())["jobs"][job]["steps"]
    [found] = [s for s in steps if s.get("name") == step]
    return found["run"]


def run(job: str, step: str, env: dict[str, str]) -> subprocess.CompletedProcess:
    # The options GitHub gives to `shell: bash`.
    return subprocess.run(
        ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", script(job, step)],
        env={"PATH": os.environ["PATH"], **env},
        check=False,
        capture_output=True,
        text=True,
    )


def check(working_directory: str, repos_file: str) -> subprocess.CompletedProcess:
    env = {"WORKING_DIRECTORY": working_directory, "REPOS_FILE": repos_file}
    return run("lint", "Check the input paths", env)


@pytest.mark.parametrize("path", ACCEPTED)
def test_relative_paths_are_accepted(path):
    for result in (check(path, ""), check(".", path)):
        assert result.returncode == 0, result.stdout + result.stderr
        assert "::error" not in result.stdout


def test_empty_repos_file_is_accepted():
    assert check(".", "").returncode == 0


@pytest.mark.parametrize("path", REFUSED)
@pytest.mark.parametrize("name", ["working-directory", "repos-file"])
def test_paths_outside_the_repository_are_refused(name, path):
    inputs = {"working-directory": ".", "repos-file": "", name: path}
    result = check(inputs["working-directory"], inputs["repos-file"])
    assert result.returncode == 1, result.stdout + result.stderr
    assert f"::error title=ros-ci::Input {name} '{path}'" in result.stdout


def directory_name(working_directory: str, tmp_path: Path) -> str:
    output = tmp_path / "output"
    env = {"WORKING_DIRECTORY": working_directory, "GITHUB_OUTPUT": str(output)}
    result = run("build-test", "Name the working directory", env)
    assert result.returncode == 0, result.stdout + result.stderr
    [line] = output.read_text().splitlines()
    key, _, value = line.partition("=")
    assert key == "directory"
    return value


@pytest.mark.parametrize(
    "path, expected",
    [(".", "root"), ("./", "root"), ("", "root"), ("a/b", "a-b"), ("./a/b/", "a-b")],
)
def test_directory_name(path, expected, tmp_path):
    assert directory_name(path, tmp_path) == expected


@pytest.mark.parametrize("path", ["my dir/x", "démo"])
def test_directory_name_is_valid_in_an_artifact_name(path, tmp_path):
    assert re.fullmatch(r"[A-Za-z0-9._-]+", directory_name(path, tmp_path))
