# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml>=6"]
# ///
"""Check the structure rules of the monorepo.

Rules (see docs/REF-002_modele-pipelines.md):
- every file of .github/workflows/ starts with a known prefix;
- internal.yml is the only CI file of the repository itself; every other file
  is shared, only triggered by workflow_call
  and has its documentation in docs/REF-<NNN>_<name>.md;
- a pipeline (pipeline-*) has no steps and only calls workflows of this
  repository, by local path, that exist;
- a workflow never reads the triggering event and only calls actions;
- an action lives in <domain>/<action>/, is composite, has a README.md, never
  reads the triggering event and gives a shell to each run step;
- an action of this repository is referenced as catie-aq/workflows/<path>@main
  (never ./<path>, which resolves in the caller repository) and exists.

Documentation rules (see docs/MO-001_modifier-le-monorepo.md):
- docs/ only holds <TYPE>-<NNN>_<slug>.md files (TYPE in GU, MO, REF), each with
  a unique code matching its projet_id, a projet_name of 40 characters at
  most, and a link from the README index, plus the img/ folder;
- docs/img/ only holds <name>.png diagrams, each with its <name>.html source
  and used by a document; the documentation of a pipeline embeds
  img/<pipeline>.png (diagrams: .claude/skills/schemas-pipelines);
- docs/img/overview.html, the diagram of the whole catalogue, shows the same
  pipelines, workflows, actions and calls as the code;
- the Entrées, Secrets and Sorties tables of a workflow documentation, and the
  Entrées and Sorties tables of an action README, match the code (names, and
  the Type, Requis and Défaut columns when present);
- relative links of the README, CONTRIBUTING, docs/ and action READMEs resolve.

Usage: uv run scripts/lint_structure.py [repository root]
"""

from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

import yaml

INTERNAL_ENTRY = "internal.yml"
PREFIXES = (
    "ci-",
    "version-",
    "delivery-",
    "deploy-",
    "python-",
    "ros-",
    "zephyr-",
    "pipeline-",
)
EVENT_CONTEXT = re.compile(
    r"github\.(event_name|event\b|event\.|ref_type|ref_name|ref\b|head_ref|base_ref)"
)
LOCAL_WORKFLOW = re.compile(r"^\./\.github/workflows/([\w.-]+\.ya?ml)$")
ACTION_DOMAINS = (
    "ci",
    "version",
    "delivery",
    "deploy",
    "doc",
    "python",
    "ros",
    "zephyr",
)
SELF_PREFIX = "catie-aq/workflows/"
# Temporary: while the repository is private, callers cannot check it out, so its
# actions are referenced remotely on main (see REF-002).
SELF_REF = "main"


def is_internal(name: str) -> bool:
    """CI of the repository itself: one file, internal.yml."""
    return name == INTERNAL_ENTRY


DOC_NAME = re.compile(r"^(GU|MO|REF)-(\d{3})_([a-z0-9-]+)\.md$")
PROJECT_NAME_MAX = 40
WORKFLOW_SECTIONS = {"inputs": "Entrées", "secrets": "Secrets", "outputs": "Sorties"}
ACTION_SECTIONS = {"inputs": "Entrées", "outputs": "Sorties"}
MD_LINK = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")
IMG_DIR = "img"
OVERVIEW_LINKS = "catalogue-links"  # <meta> of overview.html that holds read_links()


def doc_of(root: Path, stem: str) -> list[Path]:
    """Documentation files of a shared workflow: docs/<TYPE>-<NNN>_<stem>.md."""
    return sorted(
        path
        for path in (root / "docs").glob(f"*_{stem}.md")
        if (match := DOC_NAME.match(path.name)) and match.group(3) == stem
    )


def table_rows(text: str) -> dict[str, dict[str, str]]:
    """Rows of the tables of `text` whose first cell is a name in backticks, by name then column."""
    rows: dict[str, dict[str, str]] = {}
    header: list[str] = []
    for line in text.splitlines():
        if not line.startswith("|"):
            header = []
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        name = re.fullmatch(r"`([^`]+)`", cells[0])
        if name and header:
            rows[name.group(1)] = dict(zip(header, cells))
        elif not header:
            header = cells
    return rows


def literal(value) -> str:
    if isinstance(value, bool):
        return str(value).lower()
    return "" if value is None else str(value)


def check_cells(where: str, name: str, spec, row: dict[str, str]) -> list[str]:
    """Compare the Type, Requis and Défaut columns of a documented row with the code."""
    spec = spec or {}
    errors = []
    expected = {"Requis": "oui" if spec.get("required") else "non"}
    if "type" in spec:
        expected["Type"] = str(spec["type"])
    for column, value in expected.items():
        cell = row.get(column, "").strip("`")
        if column in row and cell != value:
            errors.append(
                f"{where} `{name}`: {column} {cell!r} in the documentation, {value!r} in the code"
            )
    if "Défaut" in row:
        cell, default = row["Défaut"], literal(spec.get("default")).strip()
        quoted = re.fullmatch(r"`([^`]*)`", cell)
        if quoted:
            shown = quoted.group(1).strip()
            if len(shown) >= 2 and shown[0] == shown[-1] == '"':
                shown = shown[
                    1:-1
                ]  # string written in quotes, `""` for the empty string
        elif cell in ("", "-"):
            shown = ""
        else:
            return errors  # default described in prose
        if " ".join(shown.split()) != " ".join(default.split()):
            errors.append(
                f"{where} `{name}`: Défaut {shown!r} in the documentation, {default!r} in the code"
            )
    return errors


def check_interface(
    doc_path: Path, interface: dict, sections: dict, root: Path
) -> list[str]:
    """Check that the documented tables of `doc_path` match the declared interface."""
    rel = doc_path.relative_to(root)
    doc = doc_path.read_text()
    errors = []
    for key, section in sections.items():
        if len(re.findall(rf"^#{{1,2}} {section}$", doc, re.MULTILINE)) > 1:
            errors.append(f"{rel}: section {section!r} appears twice")
        match = re.search(
            rf"^#{{1,2}} {section}\n(.*?)(?=^#{{1,2}} |\Z)",
            doc,
            re.MULTILINE | re.DOTALL,
        )
        if match is None:
            errors.append(f"{rel}: missing section {section!r}")
            continue
        declared = interface.get(key) or {}
        found = table_rows(match.group(1))
        errors += [
            f"{rel}: {section} `{n}` not documented"
            for n in sorted(set(declared) - set(found))
        ]
        errors += [
            f"{rel}: {section} `{n}` documented but absent from the code"
            for n in sorted(set(found) - set(declared))
        ]
        for name in sorted(set(declared) & set(found)):
            errors += check_cells(
                f"{rel}: {section}", name, declared[name], found[name]
            )
    return errors


def check_step_uses(rel: Path, where: str, uses: str, root: Path) -> list[str]:
    if uses.startswith("./"):
        return [
            f"{rel}: {where}: {uses!r} resolves in the caller repository; reference an action of this repository as {SELF_PREFIX}<domain>/<action>@{SELF_REF}"
        ]
    if not uses.startswith(SELF_PREFIX):
        return []
    path, _, ref = uses[len(SELF_PREFIX) :].partition("@")
    errors = []
    if ref != SELF_REF:
        errors.append(
            f"{rel}: {where}: actions of this repository are referenced with @{SELF_REF} until the first version, found {uses!r}"
        )
    if not (root / path / "action.yml").is_file():
        errors.append(f"{rel}: {where}: action {path} does not exist")
    return errors


def check_steps(rel: Path, where: str, steps: list, root: Path) -> list[str]:
    errors = []
    for index, step in enumerate(steps or []):
        if isinstance(step, dict) and "uses" in step:
            errors.extend(
                check_step_uses(rel, f"{where} step {index + 1}", step["uses"], root)
            )
    return errors


def _triggers(doc: dict) -> dict:
    # PyYAML (YAML 1.1) reads the bare key `on` as the boolean True.
    on = doc.get("on", doc.get(True))
    if isinstance(on, str):
        return {on: None}
    if isinstance(on, list):
        return {name: None for name in on}
    return on or {}


def check_file(path: Path, root: Path) -> list[str]:
    name = path.name
    rel = path.relative_to(root)
    if is_internal(name):
        return []
    if not name.startswith(PREFIXES):
        return [f"{rel}: unknown prefix, expected one of {', '.join(PREFIXES)}"]

    errors: list[str] = []
    text = path.read_text()
    doc = yaml.safe_load(text) or {}
    triggers = _triggers(doc)
    if set(triggers) != {"workflow_call"}:
        errors.append(
            f"{rel}: a shared file is only triggered by workflow_call, found {sorted(map(str, triggers))}"
        )
    docs = doc_of(root, path.stem)
    if len(docs) != 1:
        errors.append(
            f"{rel}: expected one documentation docs/<TYPE>-<NNN>_{path.stem}.md, found {len(docs)}"
        )
    elif "workflow_call" in triggers:
        errors.extend(
            check_interface(
                docs[0], triggers["workflow_call"] or {}, WORKFLOW_SECTIONS, root
            )
        )

    jobs = doc.get("jobs") or {}
    if name.startswith("pipeline-"):
        for job_id, job in jobs.items():
            if "steps" in job:
                errors.append(
                    f"{rel}: job {job_id}: a pipeline has no steps, only calls to workflows"
                )
                continue
            uses = job.get("uses", "")
            match = LOCAL_WORKFLOW.match(uses)
            if not match:
                errors.append(
                    f"{rel}: job {job_id}: a pipeline calls workflows by local path (./.github/workflows/...), found {uses!r}"
                )
            elif not (root / ".github" / "workflows" / match.group(1)).is_file():
                errors.append(
                    f"{rel}: job {job_id}: called workflow {match.group(1)} does not exist"
                )
    else:
        if EVENT_CONTEXT.search(text):
            errors.append(
                f"{rel}: a workflow never reads the triggering event (github.event_name, github.ref...): take it as an input"
            )
        for job_id, job in jobs.items():
            if "uses" in job:
                errors.append(
                    f"{rel}: job {job_id}: a workflow calls only actions, not workflows"
                )
            errors.extend(check_steps(rel, f"job {job_id}", job.get("steps"), root))
    return errors


def check_action(path: Path, root: Path) -> list[str]:
    rel = path.relative_to(root)
    parts = rel.parent.parts
    if len(parts) != 2:
        return [f"{rel}: an action lives in <domain>/<action>/"]
    errors: list[str] = []
    if parts[0] not in ACTION_DOMAINS:
        errors.append(
            f"{rel}: unknown domain {parts[0]!r}, expected one of {', '.join(ACTION_DOMAINS)}"
        )
    text = path.read_text()
    spec = yaml.safe_load(text) or {}
    readme = path.parent / "README.md"
    if not readme.is_file():
        errors.append(f"{rel}: missing documentation {rel.parent}/README.md")
    else:
        errors.extend(check_interface(readme, spec, ACTION_SECTIONS, root))
    if EVENT_CONTEXT.search(text):
        errors.append(
            f"{rel}: an action never reads the triggering event (github.event_name, github.ref...): take it as an input"
        )
    runs = spec.get("runs") or {}
    if runs.get("using") != "composite":
        errors.append(
            f"{rel}: an action of this repository is composite, found {runs.get('using')!r}"
        )
    for index, step in enumerate(runs.get("steps") or []):
        if isinstance(step, dict) and "run" in step and "shell" not in step:
            errors.append(f"{rel}: step {index + 1}: a run step needs a shell")
    errors.extend(check_steps(rel, "runs", runs.get("steps"), root))
    return errors


def check_images(root: Path, docs: list[Path], shared: set[str]) -> list[str]:
    """Check docs/img/ and the diagram embedded in each pipeline documentation."""
    errors: list[str] = []
    img = root / "docs" / IMG_DIR
    files = sorted(img.iterdir()) if img.is_dir() else []
    links: dict[Path, set[str]] = {
        doc: set(MD_LINK.findall(doc.read_text())) for doc in docs if doc.is_file()
    }
    used = {target for targets in links.values() for target in targets}
    for path in files:
        rel = path.relative_to(root)
        if path.is_dir() or path.suffix not in (".png", ".html"):
            errors.append(
                f"{rel}: docs/img/ only holds <name>.png diagrams and their <name>.html source"
            )
        elif path.suffix == ".png":
            if not path.with_suffix(".html").is_file():
                errors.append(f"{rel}: no {path.stem}.html source next to the diagram")
            if f"{IMG_DIR}/{path.name}" not in used:
                errors.append(f"{rel}: not used by any document in docs/")
        elif not path.with_suffix(".png").is_file():
            errors.append(f"{rel}: source of {path.stem}.png, which does not exist")
    for doc, targets in links.items():
        match = DOC_NAME.match(doc.name)
        slug = match.group(3) if match else ""
        if slug in shared and slug.startswith("pipeline-"):
            if f"{IMG_DIR}/{slug}.png" not in targets:
                errors.append(
                    f"{doc.relative_to(root)}: missing the diagram {IMG_DIR}/{slug}.png"
                    " of the pipeline (skill schemas-pipelines)"
                )
    return errors


def read_links(root: Path) -> dict[str, list[str]]:
    """What each shared workflow calls: workflows for a pipeline, actions otherwise."""
    links: dict[str, list[str]] = {}
    for path in sorted((root / ".github" / "workflows").glob("*.y*ml")):
        if is_internal(path.name):
            continue
        called: set[str] = set()
        for job in (
            (yaml.safe_load(path.read_text()) or {}).get("jobs") or {}
        ).values():
            for item in (job, *(job.get("steps") or [])):
                uses = str(item.get("uses", ""))
                if uses.startswith("./.github/workflows/"):
                    called.add(Path(uses).stem)
                elif uses.startswith("catie-aq/workflows/"):
                    called.add(uses.removeprefix("catie-aq/workflows/").split("@")[0])
        links[path.stem] = sorted(called)
    return links


def check_overview(root: Path) -> list[str]:
    """Check that the diagram of the catalogue shows the calls of the code."""
    path = root / "docs" / IMG_DIR / "overview.html"
    if not path.is_file():
        return []
    meta = re.search(
        rf'<meta name="{OVERVIEW_LINKS}" content="([^"]*)">', path.read_text()
    )
    shown = json.loads(html.unescape(meta.group(1))) if meta else {}
    actual = read_links(root)
    stale = sorted(
        name for name in {*shown, *actual} if shown.get(name) != actual.get(name)
    )
    if not stale:
        return []
    return [
        f"{path.relative_to(root)}: out of date for {', '.join(stale)}; run"
        " uv run .claude/skills/schemas-pipelines/overview.py"
    ]


def check_docs(root: Path) -> list[str]:
    """Check the docs/ folder, the README index and relative links."""
    errors: list[str] = []
    readme = root / "README.md"
    readme_links = (
        set(MD_LINK.findall(readme.read_text())) if readme.is_file() else set()
    )
    codes: dict[str, Path] = {}
    shared = {
        p.stem
        for p in (root / ".github" / "workflows").glob("*.y*ml")
        if not is_internal(p.name)
    }
    entries = sorted((root / "docs").glob("*")) if (root / "docs").is_dir() else []
    docs = [p for p in entries if not (p.is_dir() and p.name == IMG_DIR)]
    for path in docs:
        rel = path.relative_to(root)
        match = DOC_NAME.match(path.name)
        if not match:
            errors.append(
                f"{rel}: docs/ only holds <TYPE>-<NNN>_<slug>.md files (TYPE in GU, MO, REF)"
            )
            continue
        code = f"{match.group(1)}-{match.group(2)}"
        if code in codes:
            errors.append(f"{rel}: code {code} already used by {codes[code].name}")
        codes[code] = path
        front = path.read_text().split("---\n", 2)
        meta = yaml.safe_load(front[1]) if len(front) == 3 and not front[0] else None
        if not isinstance(meta, dict):
            errors.append(f"{rel}: missing YAML frontmatter")
        else:
            if meta.get("projet_id") != code:
                errors.append(
                    f"{rel}: projet_id is {meta.get('projet_id')!r}, expected {code!r}"
                )
            if len(str(meta.get("projet_name", ""))) > PROJECT_NAME_MAX:
                errors.append(
                    f"{rel}: projet_name longer than {PROJECT_NAME_MAX} characters"
                )
        if f"docs/{path.name}" not in readme_links:
            errors.append(f"README.md: no link to docs/{path.name} in the index")
        slug = match.group(3)
        if slug.startswith(PREFIXES) and slug not in shared:
            errors.append(f"{rel}: documents {slug}.yml, which does not exist")
    errors.extend(check_images(root, docs, shared))
    errors.extend(check_overview(root))
    pages = [readme, root / "CONTRIBUTING.md", *docs]
    pages += [
        p for p in sorted(root.glob("*/*/README.md")) if not p.parts[-3].startswith(".")
    ]
    for page in pages:
        if page.is_file() and page.suffix == ".md":
            for target in MD_LINK.findall(page.read_text()):
                if ":" not in target and not (page.parent / target).exists():
                    errors.append(f"{page.relative_to(root)}: dead link {target}")
    return errors


def check(root: Path) -> list[str]:
    workflows = root / ".github" / "workflows"
    errors: list[str] = []
    for path in sorted(workflows.glob("*.y*ml")):
        errors.extend(check_file(path, root))
    for path in sorted(root.rglob("action.y*ml")):
        if any(part.startswith(".") for part in path.relative_to(root).parts):
            continue
        errors.extend(check_action(path, root))
    errors.extend(check_docs(root))
    return errors


def main() -> int:
    root = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).resolve().parent.parent
    )
    errors = check(root)
    for error in errors:
        print(f"::error::{error}")
    if not errors:
        print("OK")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
