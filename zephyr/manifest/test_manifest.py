"""Tests of the script of zephyr/manifest, read from action.yml."""

import os
import subprocess
from pathlib import Path

import pytest
import yaml

ACTION = yaml.safe_load(Path(__file__).with_name("action.yml").read_text())
SCRIPT = ACTION["runs"]["steps"][0]["run"]


def run(module: Path, modules: str = "hal_stm32", boards: str = "", **env):
    # The options GitHub gives to `shell: bash`.
    return subprocess.run(
        ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", SCRIPT],
        env={
            "PATH": os.environ["PATH"],
            "WORKSPACE_VERSION": "v4.4.0+202605",
            "MANIFEST_DIR": str(module),
            "ZEPHYR_MODULES": modules,
            "BOARDS": boards,
            "DEPENDENCIES": "",
            **env,
        },
        check=False,
        capture_output=True,
        text=True,
    )


@pytest.fixture
def module(tmp_path: Path) -> Path:
    (tmp_path / "zephyr").mkdir()
    (tmp_path / "zephyr" / "module.yml").touch()
    return tmp_path


def projects(module: Path) -> dict[str, dict]:
    manifest = yaml.safe_load((module / "west.yml").read_text())["manifest"]
    return {p["name"]: p for p in manifest["projects"]}


def at_main(repository: str) -> dict[str, str]:
    return {
        "name": repository,
        "remote": "catie-6tron",
        "revision": "main",
        "path": f"6tron/{repository}",
    }


def test_modules_are_imported_and_boards_are_taken_at_main(module):
    result = run(module, "hal_stm32, hal_nordic", "zest_core_b/cpuapp,z_a,z_a")
    assert result.returncode == 0, result.stdout + result.stderr
    found = projects(module)
    assert found["zephyr"]["revision"] == "v4.4.0"
    assert found["zephyr"]["import"] == {
        "name-allowlist": ["cmsis", "cmsis_6", "hal_nordic", "hal_stm32"]
    }
    assert list(found) == [
        "zephyr",
        "zephyr_6tron-connector",
        "zephyr_z-a",
        "zephyr_zest-core-b",
    ]
    assert found["zephyr_z-a"] == at_main("zephyr_z-a")
    assert found["zephyr_zest-core-b"] == at_main("zephyr_zest-core-b")


def test_all_imports_every_module_but_the_hals_of_other_vendors(module):
    assert run(module, "all").returncode == 0
    selection = projects(module)["zephyr"]["import"]
    assert list(selection) == ["name-blocklist"]
    assert "hal_nxp" in selection["name-blocklist"]
    assert not {"hal_stm32", "hal_nordic"} & set(selection["name-blocklist"])


def test_no_board_takes_the_connector_alone(module):
    assert run(module, boards="").returncode == 0
    found = projects(module)
    assert list(found) == ["zephyr", "zephyr_6tron-connector"]
    assert found["zephyr_6tron-connector"] == at_main("zephyr_6tron-connector")


def test_a_directory_that_is_not_a_module_is_refused(tmp_path):
    result = run(tmp_path)
    assert result.returncode == 1
    assert "No zephyr/module.yml" in result.stdout


def test_an_existing_manifest_is_kept(module):
    (module / "west.yml").write_text("mine")
    assert run(module).returncode == 1
    assert (module / "west.yml").read_text() == "mine"


def test_an_image_without_a_valid_version_is_refused(module):
    result = run(module, WORKSPACE_VERSION="latest")
    assert result.returncode == 1
    assert "WORKSPACE_VERSION" in result.stdout
    assert not (module / "west.yml").exists()


def test_dependencies_are_fetched_at_main(module):
    result = run(module, DEPENDENCIES="zephyr_b, zephyr_a,zephyr_b")
    assert result.returncode == 0, result.stdout + result.stderr
    found = projects(module)
    assert list(found) == [
        "zephyr",
        "zephyr_6tron-connector",
        "zephyr_a",
        "zephyr_b",
    ]
    assert found["zephyr_a"] == {
        "name": "zephyr_a",
        "remote": "catie-6tron",
        "revision": "main",
        "path": "6tron/dependencies/zephyr_a",
    }


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("DEPENDENCIES", "zephyr_a,../other"),
        ("DEPENDENCIES", "zephyr_a\n,b: c"),
        ("DEPENDENCIES", "https://github.com/other/repository"),
    ],
)
def test_an_unexpected_value_is_refused(module, name, value):
    result = run(module, **{name: value})
    assert result.returncode == 1
    assert "::error title=zephyr-manifest::" in result.stdout
    assert not (module / "west.yml").exists()
