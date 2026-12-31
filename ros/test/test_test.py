"""Run test.sh against a fake ROS installation and a fake colcon.

The fake colcon writes one JUnit file, as `colcon test` would, and records its
arguments and the ROS_LOG_DIR it sees; the real script then summarises it.
"""

import os
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent / "test.sh"

FAKE_COLCON = """#!/usr/bin/env bash
case "$1" in
  test)
    printf '%s\\n' "$@" > "${FAKE_COLCON_ARGS}"
    echo "${ROS_LOG_DIR}" > "${FAKE_COLCON_ARGS}.log-dir"
    mkdir -p build/fake_pkg
    echo '<testsuites><testsuite name="pytest"><testcase classname="fake" name="test_ok"/></testsuite>'\\
'</testsuites>' > build/fake_pkg/pytest.xml
    exit "${FAKE_TEST_EXIT:-0}"
    ;;
  list | test-result) ;;
esac
"""


@pytest.fixture
def sandbox(tmp_path: Path) -> dict:
    ros_root = tmp_path / "ros"
    (ros_root / "jazzy").mkdir(parents=True)
    (ros_root / "jazzy" / "setup.bash").write_text("")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for name, text in {
        "colcon": FAKE_COLCON,
        "sudo": '#!/usr/bin/env bash\n[ "$1" = -E ] && shift\nexec "$@"\n',
        "apt-get": "#!/usr/bin/env bash\nexit 0\n",
        "tee": "#!/usr/bin/env bash\ncat >/dev/null\n",
    }.items():
        (bin_dir / name).write_text(text)
        (bin_dir / name).chmod(0o755)
    repo = tmp_path / "repo"
    (repo / "ws" / "install").mkdir(parents=True)
    (repo / "ws" / "install" / "setup.bash").write_text("")
    env = {k: v for k, v in os.environ.items() if not k.startswith("GITHUB_")}
    env.update(
        PATH=f"{bin_dir}{os.pathsep}{env['PATH']}",
        TMPDIR=str(tmp_path),
        ROS_INSTALL_ROOT=str(ros_root),
        DISTRIBUTION="jazzy",
        FAKE_COLCON_ARGS=str(tmp_path / "colcon-args"),
    )
    return {"repo": repo, "env": env, "args": tmp_path / "colcon-args"}


def run(sandbox: dict, **variables: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["bash", str(SCRIPT)],
        cwd=sandbox["repo"],
        env={**sandbox["env"], **variables},
        check=False,
        capture_output=True,
        text=True,
    )


def test_relative_report_dir_is_relative_to_the_starting_directory(
    sandbox: dict,
) -> None:
    result = run(sandbox, REPORT_DIR="ws/test-reports")
    assert result.returncode == 0, result.stderr
    reports = sandbox["repo"] / "ws" / "test-reports"
    assert (reports / "summary.md").is_file()
    assert (reports / "fake_pkg" / "pytest.xml").is_file()
    assert not (sandbox["repo"] / "ws" / "ws").exists()


def test_default_report_dir(sandbox: dict) -> None:
    result = run(sandbox)
    assert result.returncode == 0, result.stderr
    assert (sandbox["repo"] / "ws" / "test-reports" / "summary.md").is_file()


def test_report_title(sandbox: dict) -> None:
    run(sandbox, REPORT_TITLE="Tests robot")
    summary = (sandbox["repo"] / "ws" / "test-reports" / "summary.md").read_text()
    assert summary.startswith("## Tests robot")


def test_coverage_is_always_on_and_nothing_else_is_passed(sandbox: dict) -> None:
    result = run(sandbox)
    assert result.returncode == 0, result.stderr
    args = sandbox["args"].read_text().splitlines()
    assert "--pytest-with-coverage" in args
    # Without it, colcon runs unittest on a package that does not declare pytest:
    # its pytest tests are never run (green on Humble, exit code 5 on Jazzy).
    assert args[args.index("--python-testing") + 1] == "pytest"
    assert "--pytest-args" not in args
    assert "--retest-until-pass" not in args
    assert "--packages-select" not in args


def test_ros_log_dir_is_inside_the_workspace(sandbox: dict) -> None:
    result = run(sandbox)
    assert result.returncode == 0, result.stderr
    log_dir = Path(sandbox["args"].with_name("colcon-args.log-dir").read_text().strip())
    assert log_dir == sandbox["repo"] / "ws" / "log" / "ros"


def test_failing_tests_fail_the_script(sandbox: dict) -> None:
    result = run(sandbox, FAKE_TEST_EXIT="3")
    assert result.returncode == 3
    assert "::error title=ros-test::" in result.stdout
