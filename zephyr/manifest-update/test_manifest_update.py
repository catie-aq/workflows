"""Tests of manifest_update.py, with a fake GitHub API on localhost."""

import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest
import yaml

SCRIPT = Path(__file__).with_name("manifest_update.py")
ACTION = yaml.safe_load(Path(__file__).with_name("action.yml").read_text())
OLD, NEW, OTHER = "a" * 40, "b" * 40, "c" * 40

HEADER = """# Copyright
manifest:
  remotes:
    - name: catie-6tron
      url-base: https://github.com/catie-aq
    - name: zephyrproject-rtos
      url-base: https://github.com/zephyrproject-rtos
  defaults:
    remote: catie-6tron

  projects:
"""


def project(name: str, revision: str, *lines: str) -> str:
    fields = [f"- name: {name}", f"  revision: {revision}  # kept", *lines]
    return "".join(f"    {line}\n" for line in fields)


@pytest.fixture
def api():
    """heads: last commit, or list of HTTP statuses to answer first, by repository."""

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            server = self.server
            server.requests.append((self.path, self.headers["Authorization"]))
            name = self.path.removeprefix("/repos/").removesuffix("/commits/HEAD")
            answer = server.heads.get(name, 404)
            if isinstance(answer, list):
                answer = answer.pop(0) if len(answer) > 1 else answer[0]
            self.send_response(answer if isinstance(answer, int) else 200)
            if answer == "cut":
                self.send_header("Content-Length", "40")
            self.end_headers()
            self.wfile.write(str(answer).encode())

        def log_message(self, *_):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    server.heads, server.requests = {}, []
    threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
    yield server
    server.shutdown()
    server.server_close()


@pytest.fixture
def run(api, tmp_path):
    def _run(text: str, **env: str) -> subprocess.CompletedProcess:
        (tmp_path / "west.yml").write_bytes(text.encode())
        return subprocess.run(
            [sys.executable, "-I", str(SCRIPT)],
            cwd=tmp_path,
            check=False,
            capture_output=True,
            text=True,
            env={
                "PATH": os.environ["PATH"],
                "MANIFEST": "west.yml",
                "TOKEN": "secret-token",
                "GITHUB_REPOSITORY_OWNER": "catie-aq",
                "GITHUB_API_URL": f"http://127.0.0.1:{api.server_port}",
                "GITHUB_OUTPUT": str(tmp_path / "output"),
                "RUNNER_TEMP": str(tmp_path),
                "RETRY_DELAY": "0",
                **env,
            },
        )

    _run.manifest = lambda: (tmp_path / "west.yml").read_bytes().decode()
    _run.summary = lambda: Path(
        (tmp_path / "output").read_text().strip().removeprefix("summary=")
    ).read_text()
    return _run


def test_an_old_revision_is_replaced_and_the_rest_is_kept(run, api):
    api.heads = {"catie-aq/zephyr_board": NEW, "catie-aq/driver": OTHER}
    text = HEADER + project("board", OLD, "  repo-path: zephyr_board")
    text += "    # a comment\n" + project("driver", OTHER)
    result = run(text)
    assert result.returncode == 0, result.stdout + result.stderr
    assert run.manifest() == text.replace(OLD, NEW)
    assert run.summary() == (
        "- [catie-aq/zephyr_board](https://github.com/catie-aq/zephyr_board): "
        "`aaaaaaa` to `bbbbbbb` "
        f"([changes](https://github.com/catie-aq/zephyr_board/compare/{OLD}...{NEW}))\n"
    )


def test_two_projects_at_the_same_revision_are_told_apart(run, api):
    api.heads = {"catie-aq/one": OLD, "catie-aq/two": NEW}
    first, second = project("one", OLD), project("two", OLD)
    assert run(HEADER + first + second).returncode == 0
    assert run.manifest() == HEADER + first + second.replace(OLD, NEW)


def test_quotes_and_line_endings_are_kept(run, api):
    api.heads = {"catie-aq/one": NEW}
    text = (HEADER + project("one", f'"{OLD}"')).replace("\n", "\r\n")
    assert run(text).returncode == 0
    assert run.manifest() == text.replace(OLD, NEW)


def test_nothing_to_update(run, api):
    api.heads = {"catie-aq/one": OLD}
    text = HEADER + project("one", OLD)
    assert run(text).returncode == 0
    assert run.manifest() == text
    assert run.summary() == "No revision to update.\n"


def test_tags_and_other_owners_are_left_alone(run, api):
    text = HEADER + project("one", "v1.2.0")
    text += project("zephyr", OLD, "  remote: zephyrproject-rtos")
    text += project("lib", OLD, "  url: https://github.com/someone/lib")
    text += "    - name: bare\n" + project("pinned", OLD)
    api.heads = {"catie-aq/pinned": OLD}
    result = run(text)
    assert result.returncode == 0, result.stdout
    assert run.manifest() == text
    assert len(api.requests) == 1
    for name in ("one", "zephyr", "lib", "bare"):
        assert f"Left as it is: {name}," in result.stdout


def test_a_project_url_is_read(run, api):
    api.heads = {"catie-aq/lib": NEW}
    text = HEADER + project("x", OLD, "  url: https://github.com/catie-aq/lib.git")
    assert run(text).returncode == 0
    assert run.manifest() == text.replace(OLD, NEW)


def test_unreachable_repositories_are_all_named_and_nothing_is_written(run, api):
    api.heads = {"catie-aq/good": NEW, "catie-aq/closed": 403}
    text = HEADER + "".join(project(n, OLD) for n in ("good", "absent", "closed"))
    result = run(text)
    assert result.returncode == 1
    assert "::error title=zephyr-manifest-update::" in result.stdout
    assert "catie-aq/absent (HTTP 404)" in result.stdout
    assert "catie-aq/closed (HTTP 403)" in result.stdout
    assert "catie-aq/good" not in result.stdout
    assert run.manifest() == text


def test_a_passing_server_error_is_retried(run, api):
    api.heads = {"catie-aq/one": [502, NEW]}
    assert run(HEADER + project("one", OLD)).returncode == 0
    assert len(api.requests) == 2


def test_a_cut_answer_is_retried_then_refused(run, api):
    api.heads = {"catie-aq/one": "cut"}
    text = HEADER + project("one", OLD)
    result = run(text)
    assert result.returncode == 1
    assert "catie-aq/one (" in result.stdout
    assert "Traceback" not in result.stderr
    assert len(api.requests) == 3
    assert run.manifest() == text


@pytest.mark.parametrize(
    "base", ["https://github.com/CATIE-AQ", "git@github.com:catie-aq"]
)
def test_the_other_ways_to_write_the_organization(run, api, base):
    api.heads = {"catie-aq/one": NEW, "CATIE-AQ/one": NEW}
    text = HEADER.replace("https://github.com/catie-aq", base) + project("one", OLD)
    assert run(text).returncode == 0
    assert run.manifest() == text.replace(OLD, NEW)


def test_a_manifest_with_nothing_to_follow_is_refused(run):
    result = run(HEADER + project("one", "v1.2.0"))
    assert result.returncode == 1
    assert "no project of catie-aq is pinned on a commit" in result.stdout


@pytest.mark.parametrize(
    "projects",
    [
        project("one", f"&sha {OLD}") + project("two", "*sha"),
        project("one", OLD, f"  revision: {OLD}"),
    ],
    ids=["alias", "duplicate key"],
)
def test_a_result_that_would_be_wrong_is_not_written(run, api, projects):
    api.heads = {"catie-aq/one": OTHER, "catie-aq/two": NEW}
    result = run(HEADER + projects)
    assert result.returncode == 1
    assert "west.yml is unchanged" in result.stdout
    assert run.manifest() == HEADER + projects


def test_a_name_cannot_write_a_workflow_command(run, api):
    api.heads = {"catie-aq/one": OLD}
    text = HEADER + project("one", OLD)
    text += project('"x\\n::set-output name=summary::/etc/passwd"', "v1")
    result = run(text)
    assert result.returncode == 0
    assert not any(line.startswith("::") for line in result.stdout.splitlines())


def test_a_line_end_in_the_token_is_dropped(run, api):
    api.heads = {"catie-aq/one": NEW}
    assert run(HEADER + project("one", OLD), TOKEN="secret-token\n").returncode == 0
    assert api.requests[0][1] == "Bearer secret-token"


def test_an_answer_that_is_not_a_commit_is_refused(run, api):
    api.heads = {"catie-aq/one": "<html>"}
    text = HEADER + project("one", OLD)
    assert run(text).returncode == 1
    assert run.manifest() == text


@pytest.mark.parametrize(
    ("text", "message"),
    [
        (HEADER + f"    - revision: {OLD}\n", "a project has no name"),
        (
            HEADER + project("board", OLD, "  remote: gone"),
            "project board has no known remote",
        ),
        (
            HEADER + project("board", OLD, "  <<: {path: x}"),
            "project board uses a merge key",
        ),
        ("manifest: {}\n", "no manifest.projects list"),
        ("- a\n", "no manifest.projects list"),
        ("a: [\n", "not valid YAML"),
    ],
)
def test_an_incomplete_manifest_is_refused(run, text, message):
    result = run(text)
    assert result.returncode == 1
    assert message in result.stdout
    assert "Traceback" not in result.stderr


def test_a_missing_file_is_refused(run):
    result = run("", MANIFEST="other.yml")
    assert result.returncode == 1
    assert "other.yml: file not found" in result.stdout


def test_the_token_goes_in_the_header_and_never_in_the_log(run, api):
    api.heads = {"catie-aq/one": NEW}
    result = run(HEADER + project("one", OLD))
    assert api.requests == [("/repos/catie-aq/one/commits/HEAD", "Bearer secret-token")]
    assert "secret-token" not in result.stdout + result.stderr


def test_an_empty_token_is_refused(run):
    result = run(HEADER + project("one", OLD), TOKEN="")
    assert result.returncode == 1
    assert "token is empty" in result.stdout


def test_the_action_gives_its_inputs_by_the_environment():
    steps = ACTION["runs"]["steps"]
    assert "${{" not in json.dumps([step["run"] for step in steps])
    assert steps[-1]["env"] == {
        "MANIFEST": "${{ inputs.manifest }}",
        "TOKEN": "${{ inputs.token }}",
    }
