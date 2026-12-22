"""Tests of board.sh with a fake west that records its calls."""

import json
import os
import subprocess
from pathlib import Path

SCRIPT = Path(__file__).with_name("board.sh")
WEST = """#!/usr/bin/env bash
echo "$*" >> "$LOG"
while [ $# -gt 0 ]; do [ "$1" = --outdir ] && out=$2; shift; done
mkdir -p "$out" && printf '%s' "$REPORT" > "$out/twister.json"
exit "$CODE"
"""
BUILT = {"platform": "x/soc", "status": "not run"}
FILTERED = {"platform": "x/soc", "status": "filtered"}


def run(tmp_path: Path, boards: dict[str, str], suites=(BUILT,), code: int = 0):
    root = tmp_path / "project"
    (root / "boards").mkdir(parents=True)
    for path, text in boards.items():
        file = root / "boards" / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text)
    (tmp_path / "bin").mkdir()
    west = tmp_path / "bin" / "west"
    west.write_text(WEST)
    west.chmod(0o755)
    log = tmp_path / "log"
    log.touch()
    env = {
        "PATH": f"{tmp_path / 'bin'}:{os.environ['PATH']}",
        "LOG": str(log),
        "CODE": str(code),
        "REPORT": json.dumps({"testsuites": list(suites)}),
        "RUNNER_TEMP": str(tmp_path),
        "MANIFEST_DIR": str(root),
    }
    result = subprocess.run(
        ["bash", str(SCRIPT)], env=env, capture_output=True, text=True, check=False
    )
    return result, log.read_text()


def built(platform: str) -> dict[str, str]:
    return {"platform": platform, "status": "not run"}


def test_every_board_of_the_repository_is_tested_once(tmp_path):
    result, log = run(
        tmp_path,
        {
            "catie/x/x_cpuapp.yaml": "identifier: x/soc/cpuapp\nname: X\n",
            "catie/x/x_cpunet.yaml": 'identifier: "x/soc/cpunet"\n',
            "catie/x/x_cpunet_2.yaml": "identifier: x/soc/cpunet\n",
            "catie/x/board.yml": "board:\n  name: x\n",
        },
        suites=[built("x/soc/cpuapp"), built("x/soc/cpunet")],
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert log.count("--platform x/soc/cpuapp ") == 1
    assert log.count("--platform x/soc/cpunet ") == 1
    assert "--tag gpio" in log


def test_a_repository_without_board_is_refused(tmp_path):
    result, log = run(tmp_path, {"catie/x/board.yml": "board:\n  name: x\n"})
    assert result.returncode == 1
    assert "::error title=zephyr-board::No board" in result.stdout
    assert log == ""


def test_a_failure_of_twister_fails_the_step(tmp_path):
    result, _ = run(tmp_path, {"x.yaml": "identifier: x\n"}, code=1)
    assert result.returncode == 1


def test_a_run_that_builds_nothing_is_refused(tmp_path):
    result, _ = run(tmp_path, {"x.yaml": "identifier: x\n"}, suites=[FILTERED])
    assert result.returncode == 1
    assert "::error title=zephyr-board::Twister built no test" in result.stdout


def test_a_board_that_builds_nothing_is_not_hidden_by_another(tmp_path):
    result, _ = run(
        tmp_path,
        {
            "x_cpuapp.yaml": "identifier: x/soc/cpuapp\n",
            "x_ns.yaml": "identifier: x/soc/cpuapp/ns\n",
            "y.yaml": "identifier: y\n",
        },
        suites=[built("x/soc/cpuapp/ns"), built("y_2/soc"), FILTERED],
    )
    assert result.returncode == 1
    assert "Twister built no test for x/soc/cpuapp y:" in result.stdout


def test_short_identifiers_match_the_full_names_of_twister(tmp_path):
    result, _ = run(
        tmp_path,
        {
            "x.yaml": "identifier: x\n",
            "x_ns.yaml": "identifier: x//ns\n",
            "y.yaml": "identifier: y@1.2.0\n",
        },
        suites=[built("x/soc"), built("x/soc/ns"), built("y/soc")],
    )
    assert result.returncode == 0, result.stdout + result.stderr
