"""Tests of the script "Prepare the repository", read from action.yml, and of prepare.sh."""

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

HERE = Path(__file__).parent
WORKFLOWS = HERE.parents[1] / ".github" / "workflows"
ACTION = yaml.safe_load((HERE / "action.yml").read_text())
STEPS = {step["name"]: step for step in ACTION["runs"]["steps"]}
SCRIPT = STEPS["Prepare the repository"]["run"]
VERSION_FILE = (
    "VERSION_MAJOR = 0\nVERSION_MINOR = 0\nPATCHLEVEL = 0\nVERSION_TWEAK = 0\n"
)


def git(repo: Path, *args: str) -> str:
    identity = ["-c", "user.name=t", "-c", "user.email=t@example.org"]
    command = ["git", *identity, *args]
    return subprocess.run(
        command, cwd=repo, check=True, capture_output=True, text=True
    ).stdout


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / "app").mkdir(parents=True)
    (root / "app" / "VERSION").write_text(VERSION_FILE)
    (root / "pyproject.toml").write_text('[project]\nname = "my-package"\n')
    git(root, "init", "-q", "-b", "main")
    git(root, "add", ".")
    git(root, "commit", "-q", "-m", "one")
    return root


def settings(repo: Path, tool: str, directory: str):
    """Run the step as GitHub does; returns the process and its outputs."""
    tools = repo.parent / "bin"
    tools.mkdir(exist_ok=True)
    pip = tools / "pip"
    pip.write_text(f'#!/bin/sh\necho "$@" >> "{repo.parent}/pip.log"\n')
    pip.chmod(0o755)
    output = repo.parent / "output"
    output.write_text("")
    result = subprocess.run(
        ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", SCRIPT],
        cwd=repo,
        env={
            "PATH": os.pathsep.join(
                [str(tools), str(Path(sys.executable).parent), os.environ["PATH"]]
            ),
            "HOME": str(repo.parent),
            "GITHUB_WORKSPACE": str(repo),
            "GITHUB_REPOSITORY": "catie-aq/my-firmware",
            "GITHUB_ACTION_PATH": str(HERE),
            "GITHUB_OUTPUT": str(output),
            "MODE": "plan",
            "TOOL": tool,
            "DIRECTORY": directory,
            "BRANCH": "main",
            "COMMIT": git(repo, "rev-parse", "HEAD").strip(),
        },
        check=False,
        capture_output=True,
        text=True,
    )
    return result, parse(output.read_text())


def parse(text: str) -> dict[str, str]:
    """Read a GITHUB_OUTPUT file, with its `name<<delimiter` blocks."""
    outputs = {}
    lines = iter(text.splitlines())
    for line in lines:
        block = re.fullmatch(r"(\w+)<<(\w+)", line)
        if block:
            name, delimiter = block.groups()
            outputs[name] = "\n".join(iter(lines.__next__, delimiter))
        else:
            name, _, value = line.partition("=")
            outputs[name] = value
    return outputs


def description(outputs: dict[str, str]) -> str:
    """Template of the release pull request, with the expressions replaced."""
    text = STEPS["Run tagpr"]["env"]["TAGPR_TEMPLATE_TEXT"]
    text = text.replace("${{ inputs.default-branch }}", "main")
    return re.sub(
        r"\$\{\{ steps\.settings\.outputs\.(\w+) \}\}",
        lambda match: outputs[match[1]],
        text,
    )


def test_a_zephyr_application_is_released_without_version_file(repo):
    result, outputs = settings(repo, "zephyr", "./app")
    assert result.returncode == 0, result.stdout + result.stderr
    assert outputs["file"] == "-"
    assert outputs["vprefix"] == "true"
    assert "lock" not in outputs
    assert "prepare.sh' zephyr app" in outputs["prepare"]
    assert outputs["name"] == "my-firmware"
    assert outputs["last"] == "aucune"
    assert not (repo.parent / "pip.log").exists()


def test_only_the_firmware_tags_count_for_zephyr(repo):
    for tag in ("v0.1.0", "v0.2.0", "sdk-v0.4.1", "0.9.0"):
        git(repo, "tag", tag)
    result, outputs = settings(repo, "zephyr", "app")
    assert result.returncode == 0, result.stdout + result.stderr
    assert outputs["last"] == "v0.2.0"


def test_zephyr_needs_a_version_file(repo):
    (repo / "app" / "VERSION").unlink()
    result, _ = settings(repo, "zephyr", "app")
    assert result.returncode == 1
    assert "No VERSION in 'app'" in result.stdout
    for line in VERSION_FILE.splitlines():
        assert line in result.stdout


def test_python_keeps_its_version_file(repo):
    result, outputs = settings(repo, "uv", ".")
    assert result.returncode == 0, result.stdout + result.stderr
    assert outputs["file"] == "pyproject.toml"
    assert outputs["vprefix"] == "false"
    assert outputs["name"] == "my-package"
    assert "lock_version.py" in outputs["lock"]
    assert (repo.parent / "pip.log").read_text().split()[-1] == "uv"


def test_the_tagpr_file_of_the_project_is_ignored():
    # tagpr runs from the root of the repository, where `.tagpr` would be read.
    assert STEPS["Run tagpr"]["with"]["config"] == "/nonexistent/tagpr"


@pytest.mark.parametrize(
    ("tool", "directory"),
    [("uv", "."), ("zephyr", "app"), ("actions", "."), ("docker", ".")],
)
def test_tagpr_has_no_setting_to_write_to_its_file(repo, tool, directory):
    # tagpr creates the file of `config` when one of these three is empty.
    env = STEPS["Run tagpr"]["env"]
    assert env["TAGPR_RELEASE_BRANCH"] == "${{ inputs.default-branch }}"
    assert env["TAGPR_VERSION_FILE"] == "${{ steps.settings.outputs.file }}"
    assert env["TAGPR_VPREFIX"] == "${{ steps.settings.outputs.vprefix }}"
    _, outputs = settings(repo, tool, directory)
    assert outputs["file"]
    assert outputs["vprefix"]


def test_the_description_speaks_of_a_package_or_of_a_firmware(repo):
    python = description(settings(repo, "uv", ".")[1])
    assert (
        "- Le dernier run de `main` est terminé et la CI de cette PR est verte.\n"
        "\n"
        "## Après la fusion\n"
        "\n"
        "1. Le paquet est testé et construit.\n"
        "2. Le tag `{{.NextVersion}}` et la release GitHub sont créés, avec la wheel et le sdist.\n"
        "3. Les pré-versions `.dev` que cette version remplace sont supprimées.\n"
        "\n"
        "Si les tests" in python
    )
    assert "VERSION`" not in python
    zephyr = description(settings(repo, "zephyr", "app")[1])
    assert (
        "est verte.\n"
        "- Ne pas modifier `VERSION` à la main : la release serait refusée. "
        "Pour changer le numéro, changer un label.\n"
        "\n"
        "## Après la fusion\n"
        "\n"
        "1. Le firmware est construit, et signé si le projet utilise MCUboot.\n"
        "2. Le tag et la release GitHub sont créés, avec les fichiers `.hex` et `.bin`.\n"
        "\n"
        "Si les tests" in zephyr
    )
    assert "wheel" not in zephyr


def test_prepare_writes_the_version_of_a_zephyr_application(repo):
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    subprocess.run(
        ["sh", str(HERE / "prepare.sh"), "zephyr", "app"],
        cwd=repo,
        env={
            "PATH": os.environ["PATH"],
            "TAGPR_RELEASE_BRANCH": "main",
            "TAGPR_CURRENT_VERSION": "v0.0.0",
            "TAGPR_NEXT_VERSION": "v0.1.0",
        },
        check=True,
    )
    assert "VERSION_MINOR = 1\n" in (repo / "app" / "VERSION").read_text()
    assert (repo / ".github" / "release.yml").exists()


def test_a_repository_of_actions_is_released_from_its_tags(repo):
    for tag in ("v1", "v1.0.0"):
        git(repo, "tag", tag)
    (repo / "pyproject.toml").unlink()
    result, outputs = settings(repo, "actions", ".")
    assert result.returncode == 0, result.stdout + result.stderr
    assert outputs["file"] == "-"
    assert outputs["vprefix"] == "true"
    assert outputs["last"] == "v1.0.0"
    assert "lock" not in outputs
    assert not (repo.parent / "pip.log").exists()
    text = description(outputs)
    assert "2. Le tag de la version majeure (`v1`, par exemple) est déplacé" in text
    assert ".hex" not in text and "wheel" not in text


def test_the_major_tag_only_moves_for_a_published_repository_of_actions():
    step = STEPS["Move the major tag"]
    assert step["if"] == "inputs.mode == 'apply' && inputs.tool == 'actions'"
    names = list(STEPS)
    assert names.index("Move the major tag") > names.index("Run tagpr")


def test_prepare_changes_no_version_for_a_repository_of_actions(repo):
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    subprocess.run(
        ["sh", str(HERE / "prepare.sh"), "actions", "."],
        cwd=repo,
        env={
            "PATH": os.environ["PATH"],
            "TAGPR_RELEASE_BRANCH": "main",
            "TAGPR_CURRENT_VERSION": "v1.0.0",
            "TAGPR_NEXT_VERSION": "v1.0.1",
        },
        check=True,
    )
    assert git(repo, "status", "--porcelain").split() == ["A", ".github/release.yml"]


def test_a_docker_image_is_released_from_its_tags(repo):
    for tag in ("3.12-old", "3.14", "3.14.1", "v9.0.0"):
        git(repo, "tag", tag)
    (repo / "pyproject.toml").unlink()
    result, outputs = settings(repo, "docker", ".")
    assert result.returncode == 0, result.stdout + result.stderr
    assert outputs["file"] == "-"
    assert outputs["vprefix"] == "false"
    assert outputs["last"] == "3.14.1"
    assert "lock" not in outputs
    assert not (repo.parent / "pip.log").exists()
    text = description(outputs)
    assert "1. L’image est construite et testée." in text
    assert (
        "2. Le tag `{{.NextVersion}}` et la release GitHub sont créés, "
        "puis l’image reçoit ce numéro." in text
    )
    assert ".hex" not in text and "wheel" not in text and ".dev" not in text


def test_prepare_changes_no_version_for_a_docker_image(repo):
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    subprocess.run(
        ["sh", str(HERE / "prepare.sh"), "docker", "."],
        cwd=repo,
        env={
            "PATH": os.environ["PATH"],
            "TAGPR_RELEASE_BRANCH": "main",
            "TAGPR_CURRENT_VERSION": "3.14.1",
            "TAGPR_NEXT_VERSION": "3.14.2",
        },
        check=True,
    )
    assert git(repo, "status", "--porcelain").split() == ["A", ".github/release.yml"]


def test_only_python_has_development_versions():
    plan = yaml.safe_load((WORKFLOWS / "version-plan.yml").read_text())["jobs"]
    steps = plan["labels"]["steps"] + plan["release"]["steps"]
    found = [
        s["with"]["prereleases"] for s in steps if "prereleases" in s.get("with", {})
    ]
    python_only = """${{ contains(fromJSON('["uv", "poetry"]'), inputs.tool) }}"""
    assert found == [python_only] * 2


def test_a_release_without_files_skips_them():
    workflow = yaml.safe_load((WORKFLOWS / "version-publish.yml").read_text())
    steps = workflow["jobs"]["publish"]["steps"]
    by_name = {s["name"]: s for s in steps}
    for name in ("Download the files", "Attach the files, create the prerelease"):
        assert by_name[name]["if"] == "inputs.artifact != ''"


def publish_steps() -> list[dict]:
    workflow = yaml.safe_load((WORKFLOWS / "version-publish.yml").read_text())
    return workflow["jobs"]["publish"]["steps"]


@pytest.mark.parametrize(
    ("tool", "kind", "artifact", "accepted"),
    [
        ("uv", "release", "", False),
        ("poetry", "release", "", False),
        ("zephyr", "release", "", False),
        ("docker", "prerelease", "", False),
        ("docker", "release", "", True),
        ("uv", "release", "dist", True),
    ],
)
def test_only_a_docker_release_has_no_files(tool, kind, artifact, accepted):
    by_name = {s["name"]: s for s in publish_steps()}
    step = by_name["Require the files of the release"]
    assert step["env"] == {
        "TOOL": "${{ inputs.tool }}",
        "KIND": "${{ inputs.kind }}",
        "ARTIFACT": "${{ inputs.artifact }}",
    }
    assert "if" not in step
    result = subprocess.run(
        ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", step["run"]],
        env={
            "PATH": os.environ["PATH"],
            "TOOL": tool,
            "KIND": kind,
            "ARTIFACT": artifact,
        },
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == (0 if accepted else 1), result.stdout + result.stderr
    assert ("::error title=version::" in result.stdout) != accepted


def test_the_files_are_required_before_anything_is_published():
    names = [s["name"] for s in publish_steps()]
    required = names.index("Require the files of the release")
    assert required < names.index("Download the files")
    assert required < names.index("Tag the release")


def test_only_python_has_development_versions_to_remove():
    by_name = {s["name"]: s for s in publish_steps()}
    assert by_name["Remove the development versions it replaces"]["if"] == (
        """inputs.kind == 'release' && contains(fromJSON('["uv", "poetry"]'), inputs.tool)"""
    )
