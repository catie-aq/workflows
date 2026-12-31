"""Tests of the scripts of zephyr/build, read from action.yml."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

ACTION = yaml.safe_load(Path(__file__).with_name("action.yml").read_text())
STEPS = {step["name"]: step for step in ACTION["runs"]["steps"]}
CHECK = "Check the release"

VERSION_123 = "VERSION_MAJOR = 1\nVERSION_MINOR = 2\nPATCHLEVEL = 3\n"
SIGNED = "SB_CONFIG_BOOTLOADER_MCUBOOT=y\n"

# Lines of zephyr/.config, from builds with Zephyr 4.4.0.
PLAIN = "# CONFIG_BOOTLOADER_MCUBOOT is not set\n"
SYSBUILD = 'SB_CONFIG_BOOTLOADER_MCUBOOT=y\nSB_CONFIG_BOOT_SIGNATURE_KEY_FILE="x"\n'
UNSIGNED = "CONFIG_BOOTLOADER_MCUBOOT=y\nCONFIG_MCUBOOT_GENERATE_UNSIGNED_IMAGE=y\n"
BOOTLOADER_UNSIGNED = "CONFIG_MCUBOOT=y\nCONFIG_BOOT_SIGNATURE_TYPE_NONE=y\n"
DEVELOPMENT_KEY = "/mcuboot/root-rsa-2048.pem"


def image(key: object) -> str:
    """Configuration of an application that MCUboot starts."""
    return (
        "CONFIG_BOOTLOADER_MCUBOOT=y\n"
        "# CONFIG_MCUBOOT_GENERATE_UNSIGNED_IMAGE is not set\n"
        f'CONFIG_MCUBOOT_SIGNATURE_KEY_FILE="{key}"\n'
    )


def bootloader(key: object) -> str:
    """Configuration of MCUboot itself."""
    return (
        "CONFIG_MCUBOOT=y\n"
        "# CONFIG_BOOT_SIGNATURE_TYPE_NONE is not set\n"
        f'CONFIG_BOOT_SIGNATURE_KEY_FILE="{key}"\n'
    )


@pytest.fixture
def app(tmp_path: Path) -> Path:
    (tmp_path / "app").mkdir()
    (tmp_path / "bin").mkdir()
    (tmp_path / "temp").mkdir()
    west = tmp_path / "bin" / "west"
    west.write_text(
        '#!/bin/bash\n[ "$1" = list ] && { echo /mcuboot; exit 0; }\n'
        'printf "%s\\n" "$@" >> "$WEST_LOG"\n'
        '[ "$1" = build ] || exit 0\n'
        '[ -d "$FAKE_BUILD" ] || exit 0\n'
        'mkdir -p "$5" && cp -r "$FAKE_BUILD/." "$5"\n'
    )
    west.chmod(0o755)
    configure(tmp_path / "app", {".": PLAIN})
    return tmp_path / "app"


def configure(app: Path, images: dict[str, str]) -> None:
    """The .config files that the fake west writes, by directory of the build."""
    fake = app.parent / "fake"
    shutil.rmtree(fake, ignore_errors=True)
    for directory, content in images.items():
        (fake / directory / "zephyr").mkdir(parents=True)
        (fake / directory / "zephyr" / ".config").write_text(content)


def key_file(app: Path) -> Path:
    """The temporary file of the given key."""
    return app.parent / "temp" / "mcuboot-signing-key.pem"


def build(
    app: Path,
    version: str = "",
    require_key: str = "false",
    key: str = "",
    sysbuild: str = "false",
):
    """Run the check then west build, as the action does."""
    root = app.parent
    env = {
        "PATH": f"{root / 'bin'}:{os.environ['PATH']}",
        "RUNNER_TEMP": str(root / "temp"),
        "GITHUB_OUTPUT": str(root / "output"),
        "WEST_LOG": str(root / "west.log"),
        "FAKE_BUILD": str(root / "fake"),
        "VERSION": version,
        "REQUIRE_SIGNING_KEY": require_key,
        "SIGNING_KEY": key,
        "BOARD": "",
        "SYSBUILD": sysbuild,
    }
    for name in (CHECK, "west build"):
        result = subprocess.run(
            [
                "bash",
                "--noprofile",
                "--norc",
                "-eo",
                "pipefail",
                "-c",
                STEPS[name]["run"],
            ],
            cwd=app,
            env=env,
            check=False,
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            break
    return result


def west_args(app: Path) -> list[str]:
    log = app.parent / "west.log"
    return log.read_text().splitlines() if log.exists() else []


def expected_args(app: Path, *extra: str) -> list[str]:
    return [
        "build",
        "--pristine",
        "always",
        "--build-dir",
        f"{app.parent}/temp/zephyr-build",
        *extra,
    ]


@pytest.mark.parametrize("version", ["v1.2.3", "1.2.3"])
@pytest.mark.parametrize(
    "content",
    [VERSION_123, "VERSION_MAJOR=1\r\nVERSION_MINOR=2\r\nPATCHLEVEL=3\r\n"],
    ids=["spaced", "hand-written-crlf"],
)
def test_the_version_of_the_file_is_built(app, version, content):
    (app / "VERSION").write_bytes(content.encode())
    result = build(app, version=version)
    assert result.returncode == 0, result.stdout + result.stderr
    assert west_args(app) == expected_args(app, ".")


def test_another_version_is_refused(app):
    (app / "VERSION").write_text(VERSION_123.replace("LEVEL = 3", "LEVEL = 4"))
    result = build(app, version="v1.3.0")
    assert result.returncode == 1
    assert "::error title=zephyr-build::" in result.stdout
    assert "VERSION holds 1.2.4" in result.stdout
    assert "v1.3.0" in result.stdout
    assert "REF-027_pipeline-zephyr-artifact-release.md" in result.stdout
    assert west_args(app) == []


@pytest.mark.parametrize(
    "content",
    [
        None,
        "VERSION_MAJOR = 1\nVERSION_MINOR = 2\n",
        "VERSION_MAJOR = 1\nVERSION_MINOR = 2x\nPATCHLEVEL = 3\n",
    ],
    ids=["missing", "incomplete", "partial-number"],
)
def test_a_missing_or_incomplete_version_file_is_refused(app, content):
    if content is not None:
        (app / "VERSION").write_text(content)
    result = build(app, version="v1.2.3")
    assert result.returncode == 1
    assert "::error title=zephyr-build::" in result.stdout
    assert "VERSION" in result.stdout
    assert west_args(app) == []


@pytest.mark.parametrize("version", ["v1.2", "v1.2.3-rc1", "v01.2.3"])
def test_versions_are_compared_as_text(app, version):
    (app / "VERSION").write_text(VERSION_123)
    assert build(app, version=version).returncode == 1
    assert west_args(app) == []


def test_a_leading_zero_is_not_octal(app):
    (app / "VERSION").write_text(
        "VERSION_MAJOR = 08\nVERSION_MINOR = 2\nPATCHLEVEL = 3\n"
    )
    result = build(app, version="v10.2.3")
    assert result.returncode == 1
    assert "VERSION holds 08.2.3" in result.stdout


@pytest.mark.parametrize(
    "sysbuild",
    [SIGNED, SIGNED.replace("\n", "\r\n")],
    ids=["lf", "crlf"],
)
def test_a_release_without_the_signing_key_is_refused(app, sysbuild):
    (app / "sysbuild.conf").write_bytes(sysbuild.encode())
    result = build(app, require_key="true")
    assert result.returncode == 1
    assert "::error title=zephyr-build::" in result.stdout
    assert "MCUBOOT_SIGNATURE_KEY" in result.stdout
    assert west_args(app) == []


@pytest.mark.parametrize(
    "sysbuild",
    [
        None,
        "SB_CONFIG_BOOTLOADER_NONE=y\n",
        SIGNED + "SB_CONFIG_BOOT_SIGNATURE_TYPE_NONE=y\n",
        SIGNED + "SB_CONFIG_BOOT_SIGNATURE_TYPE_NONE=y\r\n",
    ],
    ids=["no-sysbuild", "no-mcuboot", "unsigned", "unsigned-crlf"],
)
def test_a_build_that_signs_nothing_needs_no_key(app, sysbuild):
    if sysbuild is not None:
        (app / "sysbuild.conf").write_bytes(sysbuild.encode())
    result = build(app, require_key="true")
    assert result.returncode == 0, result.stdout + result.stderr
    assert west_args(app)[0] == "build"


def test_the_given_key_passes_and_is_not_printed(app):
    (app / "sysbuild.conf").write_text(SIGNED)
    key = key_file(app)
    configure(app, {".": SYSBUILD, "app": image(key), "mcuboot": bootloader(key)})
    result = build(app, require_key="true", key="SECRET-PEM")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "SECRET-PEM" not in result.stdout + result.stderr
    assert west_args(app)[0] == "build"
    assert (app.parent / "output").read_text().startswith("build-dir=")
    assert not key.exists()


def assert_unsigned(app: Path, result, name: str) -> None:
    """The release was built, then refused because of the image `name`."""
    assert west_args(app)[0] == "build"
    assert result.returncode == 1
    assert f"::error title=zephyr-build::The image '{name}' is not" in result.stdout
    assert "MCUBOOT_SIGNATURE_KEY" in result.stdout
    assert f"{app}/sysbuild.conf" in result.stdout
    assert "SECRET-PEM" not in result.stdout + result.stderr
    assert not (app.parent / "output").exists()
    assert not key_file(app).exists()


@pytest.mark.parametrize("key", ["", "SECRET-PEM"], ids=["no-key", "key"])
@pytest.mark.parametrize("signed_with", ["", DEVELOPMENT_KEY])
def test_mcuboot_without_sysbuild_conf_is_refused(app, key, signed_with):
    (app / "prj.conf").write_text("CONFIG_BOOTLOADER_MCUBOOT=y\n")
    configure(app, {".": image(signed_with)})
    assert_unsigned(app, build(app, require_key="true", key=key), "app")


def test_mcuboot_enabled_by_the_board_without_key_is_refused(app):
    (app / "sysbuild.conf").write_text("# MCUboot comes from the board.\n")
    configure(
        app,
        {
            ".": SYSBUILD,
            "app": image(DEVELOPMENT_KEY),
            "mcuboot": bootloader(DEVELOPMENT_KEY),
        },
    )
    assert_unsigned(app, build(app, require_key="true"), "app")


@pytest.mark.parametrize("wrong", ["app", "mcuboot"])
def test_one_image_with_another_key_is_refused(app, wrong):
    (app / "sysbuild.conf").write_text(SIGNED)
    keys = {"app": key_file(app), "mcuboot": key_file(app), wrong: DEVELOPMENT_KEY}
    configure(
        app,
        {
            ".": SYSBUILD,
            "app": image(keys["app"]),
            "mcuboot": bootloader(keys["mcuboot"]),
        },
    )
    assert_unsigned(app, build(app, require_key="true", key="SECRET-PEM"), wrong)


def test_images_left_unsigned_on_purpose_are_accepted(app):
    (app / "sysbuild.conf").write_text(
        SIGNED + "SB_CONFIG_BOOT_SIGNATURE_TYPE_NONE=y\n"
    )
    configure(app, {".": SYSBUILD, "app": UNSIGNED, "mcuboot": BOOTLOADER_UNSIGNED})
    result = build(app, require_key="true")
    assert result.returncode == 0, result.stdout + result.stderr


def test_a_build_without_any_configuration_is_refused(app):
    shutil.rmtree(app.parent / "fake")
    result = build(app, require_key="true")
    assert result.returncode == 1
    assert "::error title=zephyr-build::No image configuration" in result.stdout
    assert not (app.parent / "output").exists()


@pytest.mark.parametrize("value", ["", "TRUE", "yes", "1", "true "])
def test_another_value_of_require_signing_key_is_refused(app, value):
    result = build(app, require_key=value)
    assert result.returncode == 1
    assert "::error title=zephyr-build::" in result.stdout
    assert "require-signing-key must be true or false" in result.stdout
    assert west_args(app) == []


def test_a_build_that_is_not_a_release_is_not_checked(app):
    configure(app, {".": image("")})
    result = build(app)
    assert result.returncode == 0, result.stdout + result.stderr
    assert west_args(app) == expected_args(app, ".")


@pytest.mark.parametrize(
    ("sysbuild", "option"), [("true", ["--sysbuild"]), ("false", [])]
)
def test_sysbuild_is_only_asked_by_the_input(app, sysbuild, option):
    """The key is given in both cases: the SDK of Nordic uses sysbuild unasked."""
    (app / "sysbuild.conf").write_text(
        SIGNED + 'SB_CONFIG_BOOT_SIGNATURE_KEY_FILE="k.pem"\n'
    )
    result = build(app, sysbuild=sysbuild)
    assert result.returncode == 0, result.stdout + result.stderr
    assert west_args(app) == expected_args(
        app,
        *option,
        ".",
        "--",
        '-DSB_CONFIG_BOOT_SIGNATURE_KEY_FILE="/mcuboot/root-rsa-2048.pem"',
    )


def test_sysbuild_does_not_need_a_sysbuild_conf(app):
    result = build(app, sysbuild="true")
    assert result.returncode == 0, result.stdout + result.stderr
    assert west_args(app) == expected_args(app, "--sysbuild", ".")


@pytest.mark.parametrize("used", [True, False])
def test_a_sysbuild_conf_left_aside_is_reported(app, used):
    (app / "sysbuild.conf").write_text(SIGNED)
    if used:
        (app.parent / "fake" / "domains.yaml").touch()
    result = build(app)
    assert result.returncode == 0, result.stdout + result.stderr
    assert ("::notice title=zephyr-build::" in result.stdout) is not used


@pytest.mark.parametrize("value", ["", "TRUE", "yes"])
def test_another_value_of_sysbuild_is_refused(app, value):
    result = build(app, sysbuild=value)
    assert result.returncode == 1
    assert "sysbuild must be true or false" in result.stdout
    assert west_args(app) == []


def test_the_check_comes_before_any_west_call(app):
    names = list(STEPS)
    assert names.index(CHECK) < names.index("Fetch blobs") < names.index("west build")
    # No condition: a wrong value of require-signing-key is always refused.
    assert "if" not in STEPS[CHECK]
    for name in (CHECK, "west build"):
        assert (
            STEPS[name]["env"]["REQUIRE_SIGNING_KEY"]
            == "${{ inputs.require-signing-key }}"
        )
        assert STEPS[name]["env"]["SYSBUILD"] == "${{ inputs.sysbuild }}"
    assert ACTION["inputs"]["sysbuild"]["default"] == "false"
    assert ACTION["inputs"]["version"]["default"] == ""
    assert ACTION["inputs"]["require-signing-key"]["default"] == "false"


def test_the_build_directory_is_an_output(app):
    result = build(app)
    assert result.returncode == 0, result.stdout + result.stderr
    assert (
        app.parent / "output"
    ).read_text() == f"build-dir={app.parent}/temp/zephyr-build\n"
    step = STEPS["west build"]
    assert (
        ACTION["outputs"]["build-dir"]["value"]
        == f"${{{{ steps.{step['id']}.outputs.build-dir }}}}"
    )
