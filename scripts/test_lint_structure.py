"""Tests for lint_structure.py."""

from pathlib import Path

import lint_structure

WORKFLOW_OK = """\
name: python-ci
on:
  workflow_call:
    inputs:
      tool: {type: string, required: true}
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - run: echo ok
"""

PIPELINE_OK = """\
name: pipeline-python-ci-only
on:
  workflow_call:
jobs:
  ci:
    uses: ./.github/workflows/python-ci.yml
    secrets: inherit
"""


def make_repo(tmp_path: Path, files: dict[str, str], docs: bool = True) -> Path:
    wf = tmp_path / ".github" / "workflows"
    wf.mkdir(parents=True)
    (tmp_path / "docs").mkdir()
    for name, content in files.items():
        (wf / name).write_text(content)
        if docs and not name.startswith("internal-"):
            (tmp_path / "docs" / f"{Path(name).stem}.md").write_text("# doc\n")
    return tmp_path


def test_valid_repository_has_no_error(tmp_path):
    repo = make_repo(
        tmp_path,
        {"python-ci.yml": WORKFLOW_OK, "pipeline-python-ci-only.yml": PIPELINE_OK},
    )
    assert lint_structure.check(repo) == []


def test_unknown_prefix_is_refused(tmp_path):
    repo = make_repo(tmp_path, {"build.yml": WORKFLOW_OK})
    errors = lint_structure.check(repo)
    assert any("prefix" in e for e in errors)


def test_pipeline_with_steps_is_refused(tmp_path):
    bad = (
        PIPELINE_OK
        + "  glue:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo hi\n"
    )
    repo = make_repo(
        tmp_path, {"python-ci.yml": WORKFLOW_OK, "pipeline-python-ci-only.yml": bad}
    )
    errors = lint_structure.check(repo)
    assert any("steps" in e for e in errors)


def test_pipeline_calling_remote_workflow_is_refused(tmp_path):
    bad = PIPELINE_OK.replace(
        "./.github/workflows/python-ci.yml",
        "catie-aq/other/.github/workflows/x.yml@main",
    )
    repo = make_repo(
        tmp_path, {"python-ci.yml": WORKFLOW_OK, "pipeline-python-ci-only.yml": bad}
    )
    errors = lint_structure.check(repo)
    assert any("local path" in e for e in errors)


def test_pipeline_calling_missing_workflow_is_refused(tmp_path):
    repo = make_repo(tmp_path, {"pipeline-python-ci-only.yml": PIPELINE_OK})
    errors = lint_structure.check(repo)
    assert any("does not exist" in e for e in errors)


def test_workflow_reading_the_event_is_refused(tmp_path):
    bad = WORKFLOW_OK.replace("echo ok", "echo ${{ github.event_name }}")
    repo = make_repo(tmp_path, {"python-ci.yml": bad})
    errors = lint_structure.check(repo)
    assert any("event" in e for e in errors)


def test_workflow_calling_a_workflow_is_refused(tmp_path):
    bad = WORKFLOW_OK + "  other:\n    uses: ./.github/workflows/ci-pre-commit.yml\n"
    repo = make_repo(tmp_path, {"python-ci.yml": bad})
    errors = lint_structure.check(repo)
    assert any("only actions" in e for e in errors)


def test_shared_file_with_other_trigger_is_refused(tmp_path):
    bad = WORKFLOW_OK.replace("  workflow_call:\n", "  push:\n  workflow_call:\n")
    repo = make_repo(tmp_path, {"python-ci.yml": bad})
    errors = lint_structure.check(repo)
    assert any("workflow_call" in e for e in errors)


def test_missing_doc_is_refused(tmp_path):
    repo = make_repo(tmp_path, {"python-ci.yml": WORKFLOW_OK}, docs=False)
    errors = lint_structure.check(repo)
    assert any("docs/python-ci.md" in e for e in errors)


def test_internal_workflows_are_free(tmp_path):
    internal = "name: internal-test\non:\n  push:\njobs:\n  t:\n    runs-on: x\n    steps:\n      - run: echo ${{ github.event_name }}\n"
    repo = make_repo(tmp_path, {"internal-test-ci.yml": internal})
    assert lint_structure.check(repo) == []
