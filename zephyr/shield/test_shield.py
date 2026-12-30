"""Tests of shield.sh with a fake west that records its calls."""

import os
import subprocess
from pathlib import Path

SCRIPT = Path(__file__).with_name("shield.sh")
# topdir: the workspace is the parent of the project. build: fails for the
# shield named in FAIL, and records its arguments and the overlay it is given.
WEST = """#!/usr/bin/env bash
if [ "$1" = topdir ]; then echo "$TOPDIR"; exit; fi
echo "$*" >> "$LOG"
for arg in "$@"; do
  case "$arg" in -DEXTRA_DTC_OVERLAY_FILE=*) cat "${arg#*=}" >> "$LOG" ;; esac
done
case " $* " in *" --shield ${FAIL:-none} "*) exit 1 ;; esac
"""


def sample(tmp_path: Path, path: str) -> None:
    (tmp_path / path).mkdir(parents=True)
    (tmp_path / path / "CMakeLists.txt").touch()


def project(tmp_path: Path, overlays: dict[str, str]) -> Path:
    root = tmp_path / "project"
    shield = root / "boards" / "shields" / "demo"
    shield.mkdir(parents=True)
    for name, text in overlays.items():
        (shield / f"{name}.overlay").write_text(text)
    sample(tmp_path, "zephyr/samples/basic/blinky")
    return root


def run(tmp_path: Path, root: Path, fail: str = "none", **extra: str):
    (tmp_path / "bin").mkdir()
    west = tmp_path / "bin" / "west"
    west.write_text(WEST)
    west.chmod(0o755)
    log = tmp_path / "log"
    log.touch()
    env = {
        "PATH": f"{tmp_path / 'bin'}:{os.environ['PATH']}",
        "TOPDIR": str(tmp_path),
        "LOG": str(log),
        "FAIL": fail,
        "RUNNER_TEMP": str(tmp_path),
        "MANIFEST_DIR": str(root),
        "BOARD": "some_board",
        **extra,
    }
    result = subprocess.run(
        ["bash", str(SCRIPT)], env=env, capture_output=True, text=True, check=False
    )
    return result, log.read_text()


def test_every_shield_is_built_and_instantiated(tmp_path):
    root = project(
        tmp_path,
        {
            "zest_p-t-rh": "#define ZEST_P_T_RH(port) \\\n",
            "zest_v2": "#define ZEST_V2(port) \\\n",
        },
    )
    result, log = run(tmp_path, root)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "--board some_board --shield zest_p-t-rh" in log
    assert "--board some_board --shield zest_v2" in log
    assert "ZEST_P_T_RH(1)" in log
    assert "ZEST_V2(1)" in log


def test_macro_defined_in_an_included_file_is_found(tmp_path):
    root = project(tmp_path, {"zest": '#include "zest.dtsi"\n'})
    (root / "boards/shields/demo/zest.dtsi").write_text("#define ZEST(port) x\n")
    _, log = run(tmp_path, root)
    assert "ZEST(1)" in log


def test_macro_with_other_parameters_is_not_instantiated(tmp_path):
    root = project(tmp_path, {"zest_irq": "#define ZEST_IRQ(port, irq) x\n"})
    result, log = run(tmp_path, root)
    assert result.returncode == 0
    assert "--shield zest_irq" in log
    assert "ZEST_IRQ(" not in log
    assert "::notice title=zephyr-shield::Shield 'zest_irq'" in result.stdout


def test_alternate_shields_are_left_aside(tmp_path):
    root = project(tmp_path, {"zest": "", "zest_alt": "", "zest_v2_alt": ""})
    result, log = run(tmp_path, root)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "--shield zest " in log
    assert "zest_alt" not in log
    assert "zest_v2_alt" not in log
    assert "Not built, pins chosen by the project: zest_alt zest_v2_alt." in (
        result.stdout
    )
    assert "1 shield(s) built." in result.stdout


def test_a_failure_does_not_hide_the_next_shields(tmp_path):
    root = project(tmp_path, {"a": "", "b": ""})
    result, log = run(tmp_path, root, fail="a")
    assert result.returncode == 1
    assert "--shield b" in log
    assert "::error title=zephyr-shield::These shields do not build: a." in (
        result.stdout
    )


def test_a_repository_with_alternate_shields_only_is_refused(tmp_path):
    root = project(tmp_path, {"zest_alt": ""})
    result, log = run(tmp_path, root)
    assert result.returncode == 1
    assert "::error title=zephyr-shield::No shield" in result.stdout
    assert log == ""


def test_a_repository_without_shield_is_refused(tmp_path):
    root = project(tmp_path, {})
    result, log = run(tmp_path, root)
    assert result.returncode == 1
    assert "::error title=zephyr-shield::No shield" in result.stdout
    assert log == ""


def test_blinky_is_built_by_default(tmp_path):
    root = project(tmp_path, {"zest": ""})
    _, log = run(tmp_path, root, SAMPLE="")
    assert f"{tmp_path}/zephyr/samples/basic/blinky" in log


def test_another_sample_is_built(tmp_path):
    root = project(tmp_path, {"zest": ""})
    sample(tmp_path, "zephyr/samples/sensor/some")
    result, log = run(tmp_path, root, SAMPLE="zephyr/samples/sensor/some")
    assert result.returncode == 0, result.stdout + result.stderr
    assert f"{tmp_path}/zephyr/samples/sensor/some" in log
    assert "blinky" not in log


def test_a_missing_sample_is_refused(tmp_path):
    root = project(tmp_path, {"zest": ""})
    result, log = run(tmp_path, root, SAMPLE="zephyr/samples/none")
    assert result.returncode == 1
    assert "::error title=zephyr-shield::No sample" in result.stdout
    assert log == ""
