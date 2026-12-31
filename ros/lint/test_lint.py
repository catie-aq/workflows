"""Run lint.sh with fake ament linters and check which packages they receive."""

import os
import subprocess
from pathlib import Path

import pytest

LINT = Path(__file__).parent / "lint.sh"

FAKE_LINTER = """#!/usr/bin/env bash
echo "$(basename "$0") $*" >> "${FAKE_LOG}"
exit "${FAKE_EXIT:-0}"
"""


@pytest.fixture
def sandbox(tmp_path: Path) -> dict:
    ros_root = tmp_path / "ros"
    (ros_root / "jazzy").mkdir(parents=True)
    (ros_root / "jazzy" / "setup.bash").write_text("")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for name in ("ament_xmllint", "ament_lint_cmake", "sudo", "apt-get", "tee"):
        stub = bin_dir / name
        stub.write_text(
            FAKE_LINTER if name.startswith("ament") else "#!/usr/bin/env bash\nexit 0\n"
        )
        stub.chmod(0o755)
    repo = tmp_path / "repo"
    repo.mkdir()
    env = {k: v for k, v in os.environ.items() if not k.startswith("GITHUB_")}
    env.update(
        PATH=f"{bin_dir}{os.pathsep}{env['PATH']}",
        TMPDIR=str(tmp_path),
        ROS_INSTALL_ROOT=str(ros_root),
        DISTRIBUTION="jazzy",
        FAKE_LOG=str(tmp_path / "calls.log"),
    )
    return {"repo": repo, "env": env, "log": tmp_path / "calls.log"}


def run(sandbox: dict, **variables: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["bash", str(LINT)],
        cwd=sandbox["repo"],
        env={**sandbox["env"], **variables},
        check=False,
        capture_output=True,
        text=True,
    )


def make_package(root: Path, name: str, cmake: bool = False) -> None:
    (root / name).mkdir(parents=True)
    (root / name / "package.xml").write_text("<package/>")
    if cmake:
        (root / name / "CMakeLists.txt").write_text("")


def calls(sandbox: dict) -> list[str]:
    return sandbox["log"].read_text().splitlines() if sandbox["log"].exists() else []


def test_linters_get_the_packages_of_the_tree(sandbox: dict) -> None:
    src = sandbox["repo"] / "ws" / "src"
    make_package(src, "pkg_a", cmake=True)
    make_package(src, "pkg_b")
    result = run(sandbox)
    assert result.returncode == 0, result.stderr
    assert calls(sandbox) == [
        "ament_xmllint ws/src/pkg_a/package.xml ws/src/pkg_b/package.xml",
        "ament_lint_cmake ws/src/pkg_a/CMakeLists.txt",
    ]


def test_lint_path_is_configurable(sandbox: dict) -> None:
    make_package(sandbox["repo"] / "other", "pkg_a")
    result = run(sandbox, LINT_PATH="other")
    assert result.returncode == 0, result.stderr
    assert calls(sandbox) == ["ament_xmllint other/pkg_a/package.xml"]


def test_ignored_tree_not_linted(sandbox: dict) -> None:
    src = sandbox["repo"] / "ws" / "src"
    make_package(src, "pkg_a")
    make_package(src / "ignored", "broken_pkg", cmake=True)
    (src / "ignored" / "COLCON_IGNORE").write_text("")
    result = run(sandbox)
    assert result.returncode == 0, result.stderr
    assert calls(sandbox) == ["ament_xmllint ws/src/pkg_a/package.xml"]
    assert "broken_pkg" not in sandbox["log"].read_text()


def test_failing_linter_fails_with_an_annotation(sandbox: dict) -> None:
    make_package(sandbox["repo"] / "ws" / "src", "pkg_a")
    result = run(sandbox, FAKE_EXIT="1")
    assert result.returncode == 1
    assert "::error title=ros-lint::" in result.stdout
    assert "ament_xmllint" in result.stdout
