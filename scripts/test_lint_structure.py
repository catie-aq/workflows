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


ACTION_OK = """\
name: python-test
description: Run the tests.
inputs:
  tool: {required: true}
runs:
  using: composite
  steps:
    - shell: bash
      run: echo ok
"""

WORKFLOW_USING_ACTION = WORKFLOW_OK.replace(
    "      - run: echo ok\n",
    "      - uses: catie-aq/workflows/python/test@main\n        with: {tool: uv}\n",
)


def add_action(
    repo: Path, rel: str, content: str = ACTION_OK, readme: bool = True
) -> None:
    folder = repo / rel
    folder.mkdir(parents=True)
    (folder / "action.yml").write_text(content)
    if readme:
        (folder / "README.md").write_text("# action\n")


def test_workflow_using_an_existing_action_is_accepted(tmp_path):
    repo = make_repo(tmp_path, {"python-ci.yml": WORKFLOW_USING_ACTION})
    add_action(repo, "python/test")
    assert lint_structure.check(repo) == []


def test_workflow_using_a_missing_action_is_refused(tmp_path):
    repo = make_repo(tmp_path, {"python-ci.yml": WORKFLOW_USING_ACTION})
    errors = lint_structure.check(repo)
    assert any("python/test" in e and "does not exist" in e for e in errors)


def test_action_of_this_repository_on_another_ref_is_refused(tmp_path):
    bad = WORKFLOW_USING_ACTION.replace("python/test@main", "python/test@v1")
    repo = make_repo(tmp_path, {"python-ci.yml": bad})
    add_action(repo, "python/test")
    errors = lint_structure.check(repo)
    assert any("@main" in e for e in errors)


def test_workflow_using_a_local_action_path_is_refused(tmp_path):
    bad = WORKFLOW_USING_ACTION.replace(
        "catie-aq/workflows/python/test@main", "./python/test"
    )
    repo = make_repo(tmp_path, {"python-ci.yml": bad})
    add_action(repo, "python/test")
    errors = lint_structure.check(repo)
    assert any("caller" in e for e in errors)


def test_action_without_readme_is_refused(tmp_path):
    repo = make_repo(tmp_path, {})
    add_action(repo, "python/test", readme=False)
    errors = lint_structure.check(repo)
    assert any("README.md" in e for e in errors)


def test_action_in_unknown_domain_is_refused(tmp_path):
    repo = make_repo(tmp_path, {})
    add_action(repo, "misc/test")
    errors = lint_structure.check(repo)
    assert any("domain" in e for e in errors)


def test_action_at_wrong_depth_is_refused(tmp_path):
    repo = make_repo(tmp_path, {})
    add_action(repo, "python/sub/test")
    errors = lint_structure.check(repo)
    assert any("<domain>/<action>" in e for e in errors)


def test_action_reading_the_event_is_refused(tmp_path):
    repo = make_repo(tmp_path, {})
    add_action(
        repo, "python/test", ACTION_OK.replace("echo ok", "echo ${{ github.ref }}")
    )
    errors = lint_structure.check(repo)
    assert any("event" in e for e in errors)


def test_non_composite_action_is_refused(tmp_path):
    repo = make_repo(tmp_path, {})
    add_action(repo, "python/test", ACTION_OK.replace("composite", "node20"))
    errors = lint_structure.check(repo)
    assert any("composite" in e for e in errors)


def test_run_step_without_shell_is_refused(tmp_path):
    repo = make_repo(tmp_path, {})
    add_action(
        repo,
        "python/test",
        ACTION_OK.replace("    - shell: bash\n      run", "    - run"),
    )
    errors = lint_structure.check(repo)
    assert any("shell" in e for e in errors)


def test_hidden_and_fixture_folders_are_ignored(tmp_path):
    repo = make_repo(tmp_path, {})
    add_action(repo, ".venv/lib/x", readme=False)
    assert lint_structure.check(repo) == []
