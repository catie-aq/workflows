import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

import lock_version

FIXTURE = Path(__file__).parents[2] / "python/fixtures/package-uv"


@pytest.mark.parametrize("directory", [".", "packages/one"])
def test_only_the_version_of_the_project_changes(tmp_path, monkeypatch, directory):
    folder = tmp_path / directory
    folder.mkdir(parents=True, exist_ok=True)
    project = (FIXTURE / "pyproject.toml").read_text()
    project = project.replace("fixture-package-uv", "Fixture_Package.uv", 1)
    (folder / "pyproject.toml").write_text(project.replace("0.1.0", "0.2.0", 1))
    before = (FIXTURE / "uv.lock").read_text()
    (tmp_path / "uv.lock").write_text(before)
    monkeypatch.chdir(tmp_path)
    lock_version.main(directory)
    after = (tmp_path / "uv.lock").read_text()
    changed = [
        pair
        for pair in zip(before.splitlines(), after.splitlines())
        if len({*pair}) > 1
    ]
    assert changed == [('version = "0.1.0"', 'version = "0.2.0"')]


def test_a_project_without_a_lock_is_left_alone(tmp_path, monkeypatch):
    (tmp_path / "pyproject.toml").write_text('[project]\nname="a"\nversion="1.0.0"\n')
    monkeypatch.chdir(tmp_path)
    lock_version.main(".")
    assert not (tmp_path / "uv.lock").exists()


def test_a_lock_without_the_project_is_refused():
    with pytest.raises(SystemExit, match="expected one package"):
        lock_version.set_version('[[package]]\nname = "b"\nversion = "1"\n', "a", "2")
