import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

import write_version

FILE = "VERSION_MAJOR = 0\nVERSION_MINOR = 1\nPATCHLEVEL = 1\nVERSION_TWEAK = 7\nEXTRAVERSION = rc1\n"


def test_the_numbers_are_replaced():
    assert write_version.raise_version(FILE, "v1.2.3") == (
        "VERSION_MAJOR = 1\nVERSION_MINOR = 2\nPATCHLEVEL = 3\nVERSION_TWEAK = 0\nEXTRAVERSION =\n"
    )


def test_other_lines_and_optional_fields_are_left_alone():
    text = "# Firmware\nVERSION_MAJOR = 1\nVERSION_MINOR = 0\nPATCHLEVEL = 0\n"
    assert write_version.raise_version(text, "1.0.1") == text.replace(
        "PATCHLEVEL = 0", "PATCHLEVEL = 1"
    )


def test_spacing_and_line_endings():
    text = "VERSION_MAJOR=1\r\nVERSION_MINOR=0\r\nPATCHLEVEL=0\r\n"
    assert write_version.raise_version(text, "2.0.0") == (
        "VERSION_MAJOR = 2\r\nVERSION_MINOR = 0\r\nPATCHLEVEL = 0\r\n"
    )


def test_a_missing_field_is_refused():
    with pytest.raises(SystemExit, match="PATCHLEVEL"):
        write_version.raise_version("VERSION_MAJOR = 1\nVERSION_MINOR = 0\n", "1.0.1")


@pytest.mark.parametrize("version", ["1.2", "1.2.3-rc1", ""])
def test_a_version_that_is_not_x_y_z_is_refused(version):
    with pytest.raises(SystemExit):
        write_version.raise_version(FILE, version)


def test_the_file_of_a_nested_application_is_written(tmp_path, monkeypatch):
    folder = tmp_path / "app/base_application"
    folder.mkdir(parents=True)
    (folder / "VERSION").write_text(FILE)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("TAGPR_NEXT_VERSION", "v0.2.0")
    write_version.main("app/base_application")
    assert "VERSION_MINOR = 2\nPATCHLEVEL = 0\n" in (folder / "VERSION").read_text()
