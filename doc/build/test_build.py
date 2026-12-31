"""build.sh refuses what the document engine only reports in its log."""

import os
import subprocess
from pathlib import Path

BUILD = Path(__file__).parent / "build.sh"

# Stands in for the engine: prints the LOG: lines of each document, writes
# out/<name>.pdf unless the document says NOPDF, exits with ENGINE_CODE.
FAKE_COMPILE = r"""#!/bin/bash
for arg in "$@"; do
  case $arg in --src-dir=*) dir="${arg#*=}" ;; esac
done
mkdir -p out
for md in "$dir"/*.md; do
  grep '^LOG:' "$md" | sed 's/^LOG://'
  if ! grep -q NOPDF "$md"; then
    echo pdf > "out/$(basename "$md" .md).pdf"
  fi
done
exit "${ENGINE_CODE:-0}"
"""


def make_engine(root: Path, script: str = FAKE_COMPILE) -> Path:
    engine = root / "engine"
    engine.mkdir(exist_ok=True)
    (engine / "compile.sh").write_text(script)
    return engine


def run(tmp_path: Path, files=None, directory="src", engine=True, **env):
    """Run build.sh in tmp_path, with the documents given as {name: content}."""
    (tmp_path / "project").mkdir(exist_ok=True)
    project = tmp_path / "project"
    if files is not None:
        target = project / directory
        target.mkdir(parents=True, exist_ok=True)
        for name, content in files.items():
            (target / name).write_text(content)
    output = tmp_path / "github_output"
    output.write_text("")
    variables = {
        "PATH": os.environ["PATH"],
        "SOURCE_DIRECTORY": directory,
        "SHA": "abc123",
        "GITHUB_OUTPUT": str(output),
        "DOC_ENGINE": str(make_engine(tmp_path) if engine else tmp_path / "no-engine"),
        **env,
    }
    result = subprocess.run(
        ["bash", str(BUILD)],
        cwd=project,
        env=variables,
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
    )
    outputs = dict(
        line.split("=", 1) for line in output.read_text().splitlines() if "=" in line
    )
    return result, outputs, project


def test_every_document_compiled(tmp_path):
    result, outputs, project = run(tmp_path, {"a.md": "a", "b c.md": "b"})
    assert result.returncode == 0, result.stdout
    assert (project / "out/a.pdf").is_file()
    assert (project / "out/b c.pdf").is_file()
    assert outputs == {"pdf-directory": "out", "artifact-name": "documents-src-abc123"}


def test_nested_directory_in_the_artifact_name(tmp_path):
    result, outputs, _ = run(tmp_path, {"a.md": "a"}, directory="doc/guides")
    assert result.returncode == 0, result.stdout
    assert outputs["artifact-name"] == "documents-doc-guides-abc123"


def test_root_directory_in_the_artifact_name(tmp_path):
    for directory in (".", "./"):
        result, outputs, _ = run(tmp_path, {"a.md": "a"}, directory=directory)
        assert result.returncode == 0, result.stdout
        assert outputs["artifact-name"] == "documents-root-abc123"


def test_missing_pdf_names_the_document(tmp_path):
    result, outputs, _ = run(tmp_path, {"bad.md": "NOPDF"}, ENGINE_CODE="1")
    assert result.returncode == 1
    assert "No PDF for: src/bad.md" in result.stdout
    assert outputs == {}


def test_missing_pdf_with_an_engine_that_succeeds(tmp_path):
    result, _, _ = run(tmp_path, {"bad.md": "NOPDF"}, ENGINE_CODE="0")
    assert result.returncode == 1
    assert "No PDF for: src/bad.md" in result.stdout


def test_stale_pdf_is_not_accepted(tmp_path):
    (tmp_path / "project/out").mkdir(parents=True)
    (tmp_path / "project/out/bad.pdf").write_text("old")
    result, _, _ = run(tmp_path, {"bad.md": "NOPDF"})
    assert result.returncode == 1
    assert "No PDF for: src/bad.md" in result.stdout


def test_engine_failure_with_every_pdf(tmp_path):
    result, _, _ = run(tmp_path, {"a.md": "a"}, ENGINE_CODE="3")
    assert result.returncode == 1
    assert "The document engine failed (exit code 3)" in result.stdout


def test_failed_mermaid_diagram(tmp_path):
    log = "LOG:[mermaid] Rendering failed for block 1b4f4032"
    result, _, _ = run(tmp_path, {"a.md": log})
    assert result.returncode == 1
    assert "A Mermaid diagram could not be drawn" in result.stdout


def test_mermaid_output_not_generated(tmp_path):
    log = "LOG:[mermaid] Output file not generated for block 1b4f4032"
    result, _, _ = run(tmp_path, {"a.md": log})
    assert result.returncode == 1
    assert "A Mermaid diagram could not be drawn" in result.stdout


def test_missing_image(tmp_path):
    log = "LOG:[WARNING] Could not fetch resource img/absent.png: replacing image with description"
    result, _, _ = run(tmp_path, {"a.md": log})
    assert result.returncode == 1
    assert "Image not found: img/absent.png" in result.stdout


def test_a_broken_document_does_not_hide_a_missing_image(tmp_path):
    log = "LOG:[WARNING] Could not fetch resource img/absent.png: replacing image with description"
    files = {"a.md": log, "bad.md": "NOPDF"}
    result, _, _ = run(tmp_path, files, ENGINE_CODE="1")
    assert result.returncode == 1
    assert "No PDF for: src/bad.md" in result.stdout
    assert "Image not found: img/absent.png" in result.stdout


def test_missing_character_only_warns(tmp_path):
    log = "LOG:[WARNING] Missing character: There is no ✅ (U+2705)"
    result, _, _ = run(tmp_path, {"a.md": log})
    assert result.returncode == 0, result.stdout
    warnings = [x for x in result.stdout.splitlines() if x.startswith("::warning")]
    assert len(warnings) == 1
    assert "U+2705" in warnings[0]


def test_engine_of_the_project_is_replaced(tmp_path):
    config = tmp_path / "project/.config"
    config.mkdir(parents=True)
    (config / "compile.sh").write_text("exit 9\n")
    result, _, project = run(tmp_path, {"a.md": "a"})
    assert result.returncode == 0, result.stdout
    assert (project / ".config").is_symlink()


def test_no_directory(tmp_path):
    result, _, _ = run(tmp_path)
    assert result.returncode == 1
    assert "No directory src in the repository (source-directory)" in result.stdout


def test_no_document(tmp_path):
    result, _, _ = run(tmp_path, {"notes.txt": "x"})
    assert result.returncode == 1
    assert "No .md file directly in src" in result.stdout


def test_no_engine(tmp_path):
    result, _, _ = run(tmp_path, {"a.md": "a"}, engine=False)
    assert result.returncode == 1
    assert "The document engine is not in" in result.stdout


def test_directory_outside_the_repository(tmp_path):
    for directory in ("../x", "/etc", "a/../../x"):
        result, _, _ = run(tmp_path, directory=directory)
        assert result.returncode == 1, directory
        assert (
            "source-directory must be a relative path inside the repository"
            in result.stdout
        ), directory
