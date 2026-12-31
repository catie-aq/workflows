"""Run setup.sh with fake ROS tools: inputs, import of dependencies, rosdep paths.

rosdep must only see the packages colcon discovers: given a source tree, it
reads every package.xml, including those of ignored trees (COLCON_IGNORE), and
fails on the first invalid one. The token of the organisation reaches `vcs
import` as an HTTP header and nothing else.
"""

import base64
import os
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent / "setup.sh"
GIT = shutil.which("git")

STUBS = {
    # colcon list prints the paths given in FAKE_COLCON_PATHS, one per line.
    "colcon": """#!/usr/bin/env bash
echo "colcon $*" >> "${FAKE_LOG}"
if [ "$1" = list ] && [ -n "${FAKE_COLCON_PATHS}" ]; then
  tr ':' '\\n' <<<"${FAKE_COLCON_PATHS}"
fi
""",
    # Records its arguments and environment, shows the global git config, can fail.
    "vcs": f"""#!/usr/bin/env bash
echo "vcs $*" >> "${{FAKE_LOG}}"
env > "${{FAKE_LOG}}.vcs-env"
{GIT} config --global --list > "${{FAKE_LOG}}.git-config" 2>&1
exit "${{FAKE_VCS_EXIT:-0}}"
""",
    "rosdep": """#!/usr/bin/env bash
echo "rosdep $*" >> "${FAKE_LOG}"
env >> "${FAKE_LOG}.rosdep-env"
[ "$1" = "${FAKE_ROSDEP_FAIL:-}" ] && exit 1
exit 0
""",
    "sudo": """#!/usr/bin/env bash
[ "$1" = -E ] && shift
exec "$@"
""",
    "apt-get": "#!/usr/bin/env bash\nexit 0\n",
    "tee": "#!/usr/bin/env bash\ncat >/dev/null\n",
}

REPOS = """repositories:
  {name}:
    type: git
    url: https://github.com/example/{name}.git
    version: main
"""


@pytest.fixture
def sandbox(tmp_path: Path) -> dict:
    ros_root = tmp_path / "ros"
    (ros_root / "jazzy").mkdir(parents=True)
    (ros_root / "jazzy" / "setup.bash").write_text("")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for name, text in STUBS.items():
        stub = bin_dir / name
        stub.write_text(text)
        stub.chmod(0o755)
    repo = tmp_path / "repo"
    (repo / "src" / "robot").mkdir(parents=True)
    (repo / "src" / "robot" / "package.xml").write_text("<package/>")
    (tmp_path / "home").mkdir()
    env = {k: v for k, v in os.environ.items() if not k.startswith("GITHUB_")}
    env.pop("GIT_TOKEN", None)
    env.update(
        PATH=f"{bin_dir}{os.pathsep}{env['PATH']}",
        HOME=str(tmp_path / "home"),
        TMPDIR=str(tmp_path),
        ROS_INSTALL_ROOT=str(ros_root),
        DISTRIBUTION="jazzy",
        SOURCE_DIRECTORY="src/robot",
        FAKE_LOG=str(tmp_path / "calls.log"),
        FAKE_COLCON_PATHS="ws/src/project:ws/src/dep/pkg_b",
    )
    return {"root": tmp_path, "repo": repo, "env": env, "log": tmp_path / "calls.log"}


def run(sandbox: dict, **variables: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["bash", str(SCRIPT)],
        cwd=sandbox["repo"],
        env={**sandbox["env"], **variables},
        check=False,
        capture_output=True,
        text=True,
    )


def calls(sandbox: dict, tool: str, subcommand: str = "") -> list[str]:
    if not sandbox["log"].exists():
        return []
    prefix = f"{tool} {subcommand}".strip()
    return [
        line
        for line in sandbox["log"].read_text().splitlines()
        if line.startswith(prefix)
    ]


def write_repos(sandbox: dict, name: str) -> None:
    (sandbox["repo"] / "deps.repos").write_text(REPOS.format(name=name))


def test_rosdep_gets_the_paths_colcon_discovers(sandbox: dict) -> None:
    result = run(sandbox)
    assert result.returncode == 0, result.stderr
    assert calls(sandbox, "colcon", "list") == [
        "colcon list --base-paths ws/src --paths-only"
    ]
    for subcommand in ("install", "check"):
        (line,) = calls(sandbox, "rosdep", subcommand)
        assert "--from-paths ws/src/project ws/src/dep/pkg_b --ignore-src" in line
        assert "--from-paths ws/src " not in line


def test_sources_copied_into_the_workspace(sandbox: dict) -> None:
    (sandbox["repo"] / "src" / "robot" / "launch").mkdir()
    (sandbox["repo"] / "src" / "robot" / "launch" / "a.py").write_text("")
    result = run(sandbox)
    assert result.returncode == 0, result.stderr
    assert (sandbox["repo"] / "ws" / "src" / "project" / "package.xml").is_file()
    assert (sandbox["repo"] / "ws" / "src" / "project" / "launch" / "a.py").is_file()


def test_no_vcs_without_a_repos_file(sandbox: dict) -> None:
    assert run(sandbox).returncode == 0
    assert calls(sandbox, "vcs") == []


def test_repos_file_is_imported_into_the_workspace(sandbox: dict) -> None:
    write_repos(sandbox, "dep")
    result = run(sandbox, REPOS_FILE="deps.repos")
    assert result.returncode == 0, result.stderr
    (line,) = calls(sandbox, "vcs", "import")
    assert line.endswith("--input deps.repos ws/src")


def test_no_package_is_refused(sandbox: dict) -> None:
    (sandbox["repo"] / "src" / "empty").mkdir()
    result = run(sandbox, SOURCE_DIRECTORY="src/empty")
    assert result.returncode == 1
    assert "::error title=ros-setup::" in result.stdout
    assert "No ROS package in src/empty" in result.stdout
    assert calls(sandbox, "rosdep") == []


def test_package_only_under_colcon_ignore_is_refused(sandbox: dict) -> None:
    ignored = sandbox["repo"] / "src" / "only_ignored"
    (ignored / "pkg").mkdir(parents=True)
    (ignored / "pkg" / "package.xml").write_text("<package/>")
    (ignored / "COLCON_IGNORE").write_text("")
    result = run(sandbox, SOURCE_DIRECTORY="src/only_ignored")
    assert result.returncode == 1
    assert "No ROS package in src/only_ignored" in result.stdout


@pytest.mark.parametrize("path", ["../x", "src/../../x", "/etc"])
@pytest.mark.parametrize("variable", ["SOURCE_DIRECTORY", "REPOS_FILE"])
def test_path_outside_the_repository(sandbox: dict, variable: str, path: str) -> None:
    result = run(sandbox, **{variable: path})
    assert result.returncode == 1
    assert "must be a relative path inside the repository" in result.stdout
    assert variable in result.stdout
    assert calls(sandbox, "vcs") == [] and calls(sandbox, "rosdep") == []


def test_source_directory_is_required(sandbox: dict) -> None:
    result = run(sandbox, SOURCE_DIRECTORY="")
    assert result.returncode == 1
    assert "SOURCE_DIRECTORY" in result.stdout


def test_missing_repos_file_is_refused(sandbox: dict) -> None:
    result = run(sandbox, REPOS_FILE="nope.repos")
    assert result.returncode == 1
    assert "nope.repos" in result.stdout


def test_repos_entry_already_in_the_workspace(sandbox: dict) -> None:
    write_repos(sandbox, "project")
    result = run(sandbox, REPOS_FILE="deps.repos")
    assert result.returncode == 1
    assert "already in ws/src: project" in result.stdout
    assert calls(sandbox, "vcs") == []


def test_token_sent_as_a_header_only(sandbox: dict) -> None:
    write_repos(sandbox, "dep")
    result = run(sandbox, REPOS_FILE="deps.repos", GIT_TOKEN="secret123")
    assert result.returncode == 0, result.stderr
    env = dict(
        line.split("=", 1)
        for line in (sandbox["root"] / "calls.log.vcs-env").read_text().splitlines()
        if "=" in line
    )
    assert env["GIT_CONFIG_COUNT"] == "1"
    assert env["GIT_CONFIG_KEY_0"] == "http.https://github.com/.extraheader"
    scheme, _, credentials = env["GIT_CONFIG_VALUE_0"].rpartition(" ")
    assert scheme == "AUTHORIZATION: basic"
    assert base64.b64decode(credentials) == b"x-access-token:secret123"
    assert "secret123" not in env.get("GIT_CONFIG_VALUE_0", "")
    assert "GIT_TOKEN" not in env
    assert "::add-mask::secret123" in result.stdout
    assert "::add-mask::" in result.stdout
    assert "secret123" not in (sandbox["root"] / "calls.log.git-config").read_text()
    for path in sandbox["root"].rglob("*"):
        if path.is_file() and path.parent != sandbox["root"] / "bin":
            assert "secret123" not in path.read_text(errors="ignore"), path


def test_rosdep_gets_no_token(sandbox: dict) -> None:
    write_repos(sandbox, "dep")
    result = run(sandbox, REPOS_FILE="deps.repos", GIT_TOKEN="secret123")
    assert result.returncode == 0, result.stderr
    names = [
        line.split("=", 1)[0]
        for line in (sandbox["root"] / "calls.log.rosdep-env").read_text().splitlines()
    ]
    assert not [n for n in names if n.startswith("GIT_CONFIG_")]
    assert "GIT_TOKEN" not in names


def test_private_import_without_token_names_the_secret(sandbox: dict) -> None:
    write_repos(sandbox, "dep")
    result = run(sandbox, REPOS_FILE="deps.repos", FAKE_VCS_EXIT="1", GIT_TOKEN="")
    assert result.returncode == 1
    assert "CI_ROS_RO" in result.stdout
    assert calls(sandbox, "rosdep") == []


def test_failed_import_with_token_does_not_blame_the_secret(sandbox: dict) -> None:
    write_repos(sandbox, "dep")
    result = run(
        sandbox, REPOS_FILE="deps.repos", FAKE_VCS_EXIT="1", GIT_TOKEN="secret123"
    )
    assert result.returncode == 1
    assert "::error title=ros-setup::" in result.stdout
    assert "CI_ROS_RO" not in result.stdout.replace("::add-mask::", "")


def test_no_package_after_import_fails_before_rosdep(sandbox: dict) -> None:
    result = run(sandbox, FAKE_COLCON_PATHS="")
    assert result.returncode == 1
    assert "::error title=ros-setup::No ROS package found under ws/src" in result.stdout
    assert calls(sandbox, "rosdep", "install") == []


def test_missing_ros_installation(sandbox: dict) -> None:
    result = run(sandbox, DISTRIBUTION="humble")
    assert result.returncode == 1
    assert "::error title=ros-setup::" in result.stdout


@pytest.mark.parametrize("subcommand", ["install", "check"])
def test_rosdep_failure_is_annotated(sandbox: dict, subcommand: str) -> None:
    result = run(sandbox, FAKE_ROSDEP_FAIL=subcommand)
    assert result.returncode == 1
    assert f"::error title=ros-setup::rosdep {subcommand} failed" in result.stdout


@pytest.mark.parametrize(
    "content",
    ["repositories: [unclosed", "- just\n- a list\n", "repositories: [a, b]\n"],
)
def test_malformed_repos_file_is_annotated(sandbox: dict, content: str) -> None:
    (sandbox["repo"] / "deps.repos").write_text(content)
    result = run(sandbox, REPOS_FILE="deps.repos")
    assert result.returncode == 1
    assert (
        "::error title=ros-setup::REPOS_FILE 'deps.repos' is not a valid .repos file"
        in result.stdout
    )
    assert "Traceback" not in result.stderr
    assert calls(sandbox, "vcs") == []


def test_failed_apt_update_is_annotated_and_not_remembered(sandbox: dict) -> None:
    apt = sandbox["root"] / "bin" / "apt-get"
    apt.write_text('#!/usr/bin/env bash\n[ "$1" = update ] && exit 1\nexit 0\n')
    result = run(sandbox)
    assert result.returncode == 1
    assert "::error title=ros-setup::apt-get update failed" in result.stdout
    assert not (sandbox["root"] / ".ros-ci-apt-updated").exists()
    assert calls(sandbox, "rosdep", "install") == []


@pytest.mark.parametrize("path", [".", "./", "./."])
def test_repository_root_is_copied_without_ws_and_ccache(
    sandbox: dict, path: str
) -> None:
    repo = sandbox["repo"]
    (repo / ".git").mkdir()
    (repo / ".git" / "HEAD").write_text("")
    (repo / ".dotfile").write_text("")
    (repo / ".ccache").mkdir()
    (repo / ".ccache" / "stats").write_text("")
    (repo / "ws").mkdir()
    (repo / "ws" / "leftover").write_text("")
    result = run(sandbox, SOURCE_DIRECTORY=path)
    assert result.returncode == 0, result.stdout + result.stderr
    project = repo / "ws" / "src" / "project"
    assert (project / "src" / "robot" / "package.xml").is_file()
    assert (project / ".dotfile").is_file()
    assert (project / ".git" / "HEAD").is_file()
    assert not (project / "ws").exists()
    assert not (project / ".ccache").exists()


def test_subdirectory_with_a_trailing_dot(sandbox: dict) -> None:
    source = sandbox["repo"] / "repo"
    (source / "ws").mkdir(parents=True)
    (source / "ws" / "kept").write_text("")
    (source / "package.xml").write_text("<package/>")
    result = run(sandbox, SOURCE_DIRECTORY="repo/.")
    assert result.returncode == 0, result.stdout + result.stderr
    project = sandbox["repo"] / "ws" / "src" / "project"
    assert (project / "package.xml").is_file()
    # Only the workspace of the repository root is left out.
    assert (project / "ws" / "kept").is_file()


@pytest.mark.parametrize("path", ["ws", "ws/src", "./ws/", "ws/./src"])
def test_source_inside_the_workspace_is_refused(sandbox: dict, path: str) -> None:
    (sandbox["repo"] / "ws" / "src").mkdir(parents=True)
    (sandbox["repo"] / "ws" / "src" / "package.xml").write_text("<package/>")
    result = run(sandbox, SOURCE_DIRECTORY=path)
    assert result.returncode == 1
    assert "::error title=ros-setup::" in result.stdout
    assert "is inside the workspace ws" in result.stdout
    assert calls(sandbox, "rosdep") == []


@pytest.mark.parametrize("path", [".", "src/robot"])
def test_failed_copy_is_annotated(sandbox: dict, path: str) -> None:
    cp = sandbox["root"] / "bin" / "cp"
    cp.write_text("#!/usr/bin/env bash\nexit 1\n")
    cp.chmod(0o755)
    result = run(sandbox, SOURCE_DIRECTORY=path)
    assert result.returncode == 1
    assert f"::error title=ros-setup::Cannot copy {path} into" in result.stdout
    assert calls(sandbox, "rosdep") == []
