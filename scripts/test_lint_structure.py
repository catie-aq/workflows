"""Tests for lint_structure.py."""

import html
import json
from pathlib import Path

import lint_structure
import yaml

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
name: pipeline-python-ci
on:
  workflow_call:
jobs:
  ci:
    uses: ./.github/workflows/python-ci.yml
    secrets: inherit
"""


def doc_text(code: str, interface: dict, sections: dict, level: str = "#") -> str:
    """A documentation page whose tables match `interface`."""
    body = (
        f"---\ntitre: Doc\nprojet_id: {code}\nprojet_name: Doc\n---\n\n# Contexte\n\n"
    )
    for key, section in sections.items():
        body += f"{level} {section}\n\n| Nom | Description |\n| --- | --- |\n"
        body += "".join(f"| `{name}` | x |\n" for name in interface.get(key) or {})
        body += "\n"
    return body


def write_readme(repo: Path) -> None:
    links = "".join(
        f"- [doc](docs/{d.name})\n" for d in sorted((repo / "docs").glob("*.md"))
    )
    (repo / "README.md").write_text(f"# repo\n\n{links}")


def add_diagram(repo: Path, stem: str) -> str:
    """Write the diagram of a pipeline in docs/img and return its Markdown embed."""
    img = repo / "docs" / "img"
    img.mkdir(exist_ok=True)
    (img / f"{stem}.png").write_bytes(b"png")
    (img / f"{stem}.html").write_text("<html></html>")
    return f"\n![Schéma](img/{stem}.png)\n"


def make_repo(tmp_path: Path, files: dict[str, str], docs: bool = True) -> Path:
    wf = tmp_path / ".github" / "workflows"
    wf.mkdir(parents=True)
    (tmp_path / "docs").mkdir()
    for number, (name, content) in enumerate(files.items(), start=3):
        (wf / name).write_text(content)
        if docs and name != "internal.yml":
            on = lint_structure._triggers(yaml.safe_load(content))
            interface = on.get("workflow_call") or {}
            text = doc_text(
                f"REF-{number:03d}", interface, lint_structure.WORKFLOW_SECTIONS
            )
            if name.startswith("pipeline-"):
                text += add_diagram(tmp_path, Path(name).stem)
            (tmp_path / "docs" / f"REF-{number:03d}_{Path(name).stem}.md").write_text(
                text
            )
    write_readme(tmp_path)
    return tmp_path


def doc_path(repo: Path, stem: str) -> Path:
    return lint_structure.doc_of(repo, stem)[0]


def test_valid_repository_has_no_error(tmp_path):
    repo = make_repo(
        tmp_path,
        {"python-ci.yml": WORKFLOW_OK, "pipeline-python-ci.yml": PIPELINE_OK},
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
        tmp_path, {"python-ci.yml": WORKFLOW_OK, "pipeline-python-ci.yml": bad}
    )
    errors = lint_structure.check(repo)
    assert any("steps" in e for e in errors)


def test_pipeline_calling_remote_workflow_is_refused(tmp_path):
    bad = PIPELINE_OK.replace(
        "./.github/workflows/python-ci.yml",
        "catie-aq/other/.github/workflows/x.yml@main",
    )
    repo = make_repo(
        tmp_path, {"python-ci.yml": WORKFLOW_OK, "pipeline-python-ci.yml": bad}
    )
    errors = lint_structure.check(repo)
    assert any("local path" in e for e in errors)


def test_pipeline_calling_missing_workflow_is_refused(tmp_path):
    repo = make_repo(tmp_path, {"pipeline-python-ci.yml": PIPELINE_OK})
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
    assert any("<TYPE>-<NNN>_python-ci.md" in e for e in errors)


def test_internal_parts_are_refused(tmp_path):
    internal = "name: internal-test\non:\n  push:\njobs:\n  t:\n    runs-on: x\n    steps:\n      - run: echo ${{ github.event_name }}\n"
    repo = make_repo(tmp_path, {"internal-test-ci.yml": internal})
    errors = lint_structure.check(repo)
    assert any("internal-test-ci.yml: unknown prefix" in e for e in errors)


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
        (folder / "README.md").write_text(
            doc_text("x", yaml.safe_load(content), lint_structure.ACTION_SECTIONS, "##")
        )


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


def test_undocumented_input_is_refused(tmp_path):
    repo = make_repo(tmp_path, {"python-ci.yml": WORKFLOW_OK})
    doc = doc_path(repo, "python-ci")
    doc.write_text(doc.read_text().replace("| `tool` | x |\n", ""))
    errors = lint_structure.check(repo)
    assert any("`tool` not documented" in e for e in errors)


def test_documented_input_absent_from_code_is_refused(tmp_path):
    repo = make_repo(tmp_path, {"python-ci.yml": WORKFLOW_OK})
    doc = doc_path(repo, "python-ci")
    doc.write_text(
        doc.read_text().replace("| `tool` | x |\n", "| `tool` | x |\n| `old` | x |\n")
    )
    errors = lint_structure.check(repo)
    assert any("`old` documented but absent" in e for e in errors)


def test_wrong_documented_default_is_refused(tmp_path):
    workflow = WORKFLOW_OK.replace("required: true}", "required: false, default: uv}")
    repo = make_repo(tmp_path, {"python-ci.yml": workflow})
    doc = doc_path(repo, "python-ci")
    text = doc.read_text().replace(
        "| Nom | Description |\n| --- | --- |\n| `tool` | x |",
        "| Nom | Description | Défaut |\n| --- | --- | --- |\n| `tool` | x | `poetry` |",
    )
    doc.write_text(text)
    errors = lint_structure.check(repo)
    assert any("Défaut" in e for e in errors)


def test_missing_section_is_refused(tmp_path):
    repo = make_repo(tmp_path, {"python-ci.yml": WORKFLOW_OK})
    doc = doc_path(repo, "python-ci")
    doc.write_text(doc.read_text().replace("# Secrets", "# Autre"))
    errors = lint_structure.check(repo)
    assert any("missing section 'Secrets'" in e for e in errors)


def test_action_readme_must_match_inputs(tmp_path):
    repo = make_repo(tmp_path, {})
    add_action(repo, "python/test")
    readme = repo / "python/test/README.md"
    readme.write_text(readme.read_text().replace("| `tool` | x |\n", ""))
    errors = lint_structure.check(repo)
    assert any("python/test/README.md" in e and "`tool`" in e for e in errors)


def test_badly_named_doc_is_refused(tmp_path):
    repo = make_repo(tmp_path, {})
    (repo / "docs" / "notes.md").write_text("# notes\n")
    errors = lint_structure.check(repo)
    assert any("docs/notes.md" in e and "<TYPE>-<NNN>" in e for e in errors)


def test_projet_id_must_match_the_code(tmp_path):
    repo = make_repo(tmp_path, {"python-ci.yml": WORKFLOW_OK})
    doc = doc_path(repo, "python-ci")
    doc.write_text(doc.read_text().replace("projet_id: REF-003", "projet_id: REF-009"))
    errors = lint_structure.check(repo)
    assert any("projet_id" in e for e in errors)


def test_duplicate_code_is_refused(tmp_path):
    repo = make_repo(tmp_path, {})
    for slug in ("guide-a", "guide-b"):
        (repo / "docs" / f"GU-001_{slug}.md").write_text(
            "---\nprojet_id: GU-001\n---\n"
        )
    write_readme(repo)
    errors = lint_structure.check(repo)
    assert any("already used" in e for e in errors)


def test_doc_missing_from_readme_index_is_refused(tmp_path):
    repo = make_repo(tmp_path, {"python-ci.yml": WORKFLOW_OK})
    (repo / "README.md").write_text("# repo\n")
    errors = lint_structure.check(repo)
    assert any("index" in e for e in errors)


def test_doc_of_a_missing_workflow_is_refused(tmp_path):
    repo = make_repo(tmp_path, {})
    (repo / "docs" / "REF-003_python-ci.md").write_text(
        "---\nprojet_id: REF-003\n---\n"
    )
    write_readme(repo)
    errors = lint_structure.check(repo)
    assert any("does not exist" in e for e in errors)


def test_dead_link_is_refused(tmp_path):
    repo = make_repo(tmp_path, {})
    (repo / "README.md").write_text("# repo\n\nSee [x](docs/missing.md).\n")
    errors = lint_structure.check(repo)
    assert any("dead link docs/missing.md" in e for e in errors)


def test_internal_entry_point_is_free(tmp_path):
    internal = "name: internal\non:\n  push:\njobs:\n  t:\n    runs-on: x\n    steps:\n      - run: echo ${{ github.event_name }}\n"
    repo = make_repo(tmp_path, {"internal.yml": internal})
    assert lint_structure.check(repo) == []


PIPELINES = {"python-ci.yml": WORKFLOW_OK, "pipeline-python-ci.yml": PIPELINE_OK}


def test_pipeline_doc_without_diagram_is_refused(tmp_path):
    repo = make_repo(tmp_path, PIPELINES)
    doc = doc_path(repo, "pipeline-python-ci")
    doc.write_text(doc.read_text().replace("![Schéma](img/pipeline-python-ci.png)", ""))
    errors = lint_structure.check(repo)
    assert any("diagram" in e and "pipeline-python-ci" in e for e in errors)


def test_diagram_without_html_source_is_refused(tmp_path):
    repo = make_repo(tmp_path, PIPELINES)
    (repo / "docs" / "img" / "pipeline-python-ci.html").unlink()
    errors = lint_structure.check(repo)
    assert any("source" in e for e in errors)


def test_html_source_without_diagram_is_refused(tmp_path):
    repo = make_repo(tmp_path, PIPELINES)
    (repo / "docs" / "img" / "old.html").write_text("<html></html>")
    errors = lint_structure.check(repo)
    assert any("old.html" in e for e in errors)


def test_unused_image_is_refused(tmp_path):
    repo = make_repo(tmp_path, PIPELINES)
    (repo / "docs" / "img" / "old.png").write_bytes(b"png")
    (repo / "docs" / "img" / "old.html").write_text("<html></html>")
    errors = lint_structure.check(repo)
    assert any("old.png" in e and "not used" in e for e in errors)


def test_other_file_in_docs_img_is_refused(tmp_path):
    repo = make_repo(tmp_path, PIPELINES)
    (repo / "docs" / "img" / "photo.jpg").write_bytes(b"jpg")
    errors = lint_structure.check(repo)
    assert any("photo.jpg" in e for e in errors)


def test_other_folder_in_docs_is_refused(tmp_path):
    repo = make_repo(tmp_path, PIPELINES)
    (repo / "docs" / "assets").mkdir()
    errors = lint_structure.check(repo)
    assert any("docs/assets" in e for e in errors)


def add_overview(repo: Path, links: dict[str, list[str]]) -> None:
    img = repo / "docs" / "img"
    (img / "overview.png").write_bytes(b"png")
    content = html.escape(json.dumps(links))
    (img / "overview.html").write_text(
        f'<meta name="{lint_structure.OVERVIEW_LINKS}" content="{content}">'
    )
    doc = doc_path(repo, "python-ci")
    doc.write_text(doc.read_text() + "\n![Vue](img/overview.png)\n")


def test_overview_that_follows_the_code_passes(tmp_path):
    repo = make_repo(tmp_path, PIPELINES)
    links = lint_structure.read_links(repo)
    assert links["pipeline-python-ci"] == ["python-ci"]
    add_overview(repo, links)
    assert lint_structure.check(repo) == []


def test_overview_with_a_stale_call_is_refused(tmp_path):
    repo = make_repo(tmp_path, PIPELINES)
    add_overview(repo, lint_structure.read_links(repo) | {"pipeline-python-ci": []})
    [error] = lint_structure.check(repo)
    assert "overview.html: out of date for pipeline-python-ci;" in error


def test_overview_without_a_workflow_is_refused(tmp_path):
    repo = make_repo(tmp_path, PIPELINES)
    links = lint_structure.read_links(repo)
    del links["python-ci"]
    add_overview(repo, links)
    [error] = lint_structure.check(repo)
    assert "out of date for python-ci;" in error


def test_links_name_the_actions_of_a_workflow(tmp_path):
    step = "      - uses: catie-aq/workflows/python/test@main\n"
    files = {"python-ci.yml": WORKFLOW_OK + step, "internal.yml": WORKFLOW_OK + step}
    repo = make_repo(tmp_path, files)
    assert lint_structure.read_links(repo) == {"python-ci": ["python/test"]}
