"""Tests of collect.py on fake build directories."""

import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from collect import collect

SCRIPT = Path(__file__).with_name("collect.py")
ACTION = yaml.safe_load(Path(__file__).with_name("action.yml").read_text())


def image(directory: Path, *names: str) -> None:
    """Files of one image, each holding its own path."""
    (directory / "zephyr").mkdir(parents=True, exist_ok=True)
    for name in names:
        file = directory / "zephyr" / name
        file.write_text(str(file))


def sysbuild(build: Path, *names: str) -> None:
    build.mkdir(parents=True, exist_ok=True)
    domains = [{"name": name, "build_dir": str(build / name)} for name in names]
    (build / "domains.yaml").write_text(
        yaml.safe_dump({"default": names[0], "domains": domains})
    )


def run(tmp_path: Path, application: str = "app/base_application") -> list[str]:
    return collect(tmp_path / "build", application, "v1.2.3", tmp_path / "files")


def files(tmp_path: Path) -> list[str]:
    return sorted(path.name for path in (tmp_path / "files").iterdir())


def test_without_sysbuild_the_image_takes_the_name_of_the_application(tmp_path):
    image(tmp_path / "build", "zephyr.hex", "zephyr.bin", "zephyr.elf")
    expected = ["base_application_v1.2.3.bin", "base_application_v1.2.3.hex"]
    assert run(tmp_path) == expected
    assert files(tmp_path) == expected
    assert (tmp_path / "files" / expected[1]).read_text() == str(
        tmp_path / "build/zephyr/zephyr.hex"
    )


def test_signed_files_replace_the_unsigned_ones_and_merged_is_kept(tmp_path):
    build = tmp_path / "build"
    sysbuild(build, "app", "mcuboot")
    image(
        build / "app",
        "zephyr.hex",
        "zephyr.bin",
        "zephyr.signed.hex",
        "zephyr.signed.bin",
    )
    image(build / "mcuboot", "zephyr.hex", "zephyr.bin")
    (build / "merged_board_1_0_0_soc.hex").write_text("merged")
    expected = [
        "app_v1.2.3.signed.bin",
        "app_v1.2.3.signed.hex",
        "mcuboot_v1.2.3.bin",
        "mcuboot_v1.2.3.hex",
        "merged_board_1_0_0_soc_v1.2.3.hex",
    ]
    assert run(tmp_path) == expected
    assert files(tmp_path) == expected
    out = tmp_path / "files"
    assert (out / "app_v1.2.3.signed.hex").read_text() == str(
        build / "app/zephyr/zephyr.signed.hex"
    )
    assert (out / "mcuboot_v1.2.3.bin").read_text() == str(
        build / "mcuboot/zephyr/zephyr.bin"
    )
    assert (out / "merged_board_1_0_0_soc_v1.2.3.hex").read_text() == "merged"


def test_hex_only_images(tmp_path):
    build = tmp_path / "build"
    sysbuild(build, "app", "ipc_radio")
    image(build / "app", "zephyr.hex")
    image(build / "ipc_radio", "zephyr.hex")
    assert run(tmp_path) == ["app_v1.2.3.hex", "ipc_radio_v1.2.3.hex"]


def test_a_build_without_firmware_is_refused(tmp_path):
    image(tmp_path / "build", "zephyr.elf")
    with pytest.raises(SystemExit, match="No firmware file"):
        run(tmp_path)


def test_an_image_without_firmware_is_named(tmp_path):
    build = tmp_path / "build"
    sysbuild(build, "app", "ipc_radio")
    image(build / "app", "zephyr.hex")
    image(build / "ipc_radio", "zephyr.elf")
    with pytest.raises(SystemExit, match="No firmware file.*'ipc_radio'"):
        run(tmp_path)


def test_two_files_with_the_same_name_are_refused(tmp_path):
    build = tmp_path / "build"
    sysbuild(build, "merged_board")
    image(build / "merged_board", "zephyr.hex")
    (build / "merged_board.hex").write_text("merged")
    with pytest.raises(SystemExit, match="merged_board_v1.2.3.hex"):
        run(tmp_path)


def test_a_rerun_keeps_no_old_file(tmp_path):
    image(tmp_path / "build", "zephyr.hex")
    (tmp_path / "files").mkdir()
    (tmp_path / "files" / "old_v1.0.0.hex").write_text("old")
    run(tmp_path)
    assert files(tmp_path) == ["base_application_v1.2.3.hex"]


def test_a_trailing_slash_does_not_change_the_name(tmp_path):
    image(tmp_path / "build", "zephyr.hex")
    assert run(tmp_path, "project/app/demo/") == ["demo_v1.2.3.hex"]


def script(tmp_path: Path, cwd: Path) -> subprocess.CompletedProcess:
    env = {
        "PATH": os.environ["PATH"],
        "BUILD_DIR": str(tmp_path / "build"),
        "APPLICATION": "app/demo",
        "VERSION": "v1.2.3",
        "RUNNER_TEMP": str(tmp_path),
        "GITHUB_OUTPUT": str(tmp_path / "output"),
    }
    return subprocess.run(
        [sys.executable, "-I", str(SCRIPT)],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def test_the_script_gives_the_directory_as_output(tmp_path):
    image(tmp_path / "build", "zephyr.hex")
    # A file of the project must not be imported instead of the module.
    (tmp_path / "shutil.py").write_text("raise RuntimeError('project file')\n")
    result = script(tmp_path, cwd=tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    target = tmp_path / "zephyr-release"
    assert (tmp_path / "output").read_text() == f"files={target}\n"
    assert [path.name for path in target.iterdir()] == ["demo_v1.2.3.hex"]
    assert "demo_v1.2.3.hex" in result.stdout


def test_the_script_reports_an_error_annotation(tmp_path):
    (tmp_path / "build").mkdir()
    result = script(tmp_path, cwd=tmp_path)
    assert result.returncode == 1
    assert "::error title=zephyr-collect::No firmware file" in result.stderr
    assert not (tmp_path / "output").exists()


def test_the_action_runs_the_script_with_its_inputs():
    (step,) = ACTION["runs"]["steps"]
    assert step["run"] == 'python3 -I "$GITHUB_ACTION_PATH/collect.py"'
    assert step["env"] == {
        "BUILD_DIR": "${{ inputs.build-dir }}",
        "APPLICATION": "${{ inputs.application }}",
        "VERSION": "${{ inputs.version }}",
    }
    assert ACTION["outputs"]["files"]["value"] == (
        f"${{{{ steps.{step['id']}.outputs.files }}}}"
    )
