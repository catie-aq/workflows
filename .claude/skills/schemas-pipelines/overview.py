# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml>=6"]
# ///
"""Generate docs/img/overview.png, the diagram of the whole catalogue, and its HTML source.

One row per pipeline, one column per phase, one card per workflow with the actions
it calls. The calls are read from the YAML files. They are also stored in the page,
where scripts/lint_structure.py compares them with the code. Usage:
  uv run .claude/skills/schemas-pipelines/overview.py
"""

import html
import json
import re
import sys

from generate import OUT, REPO, TEMPLATE, inline, render

sys.path.insert(0, str(REPO / "scripts"))
from lint_structure import OVERVIEW_LINKS, read_links

# Reading order of the pipelines, and who each one is for.
PIPELINES = {
    "pipeline-ci": ("common", "tout dépôt, sans livraison"),
    "pipeline-python-ci": ("python", "projet Python, sans livraison"),
    "pipeline-ros-ci": ("ros", "projet ROS 2, sans livraison"),
    "pipeline-zephyr-ci": ("zephyr", "projet Zephyr, sans livraison"),
    "pipeline-doc-artifact-trunk": ("doc", "documents Markdown en PDF"),
    "pipeline-docker-artifact-trunk": ("docker", "image Docker"),
    "pipeline-python-artifact-release": ("python", "paquet Python versionné"),
    "pipeline-zephyr-artifact-release": ("zephyr", "firmware Zephyr versionné"),
    "pipeline-docker-artifact-release": ("docker", "image Docker versionnée"),
    "pipeline-service-trunk": ("helm", "service déployé"),
    "pipeline-python-service-trunk": ("python", "service Python déployé"),
}
# Reading order of the workflows inside a cell.
WORKFLOWS = {
    "ci-pre-commit": "common",
    "python-ci": "python",
    "ros-ci": "ros",
    "zephyr-application-ci": "zephyr",
    "zephyr-driver-ci": "zephyr",
    "zephyr-board-ci": "zephyr",
    "zephyr-shield-ci": "zephyr",
    "ci-helm-chart": "helm",
    "ci-reject": "common",
    "version-plan": "version",
    "version-publish": "version",
    "delivery-doc": "doc",
    "delivery-docker": "docker",
    "delivery-docker-version": "docker",
    "delivery-python": "python",
    "delivery-zephyr": "zephyr",
    "deploy-helm": "helm",
}
# Theme: color and icon.
THEMES = {
    "common": ("#64748b", "precommit"),
    "python": ("#2563eb", "python"),
    "ros": ("#22314e", "ros"),
    "zephyr": ("#7c3aed", "zephyr"),
    "doc": ("#be185d", "document"),
    "docker": ("#ea580c", "docker"),
    "helm": ("#4d7c0f", "helm"),
    "version": ("#a16207", "tag"),
}
# Icon of an action: its own, else the one of its domain.
ACTION_ICONS = {
    "ci": "precommit",
    "delivery": "docker",
    "deploy": "helm",
    "deploy/helm-rollback": "rollback",
    "doc": "document",
    "python": "python",
    "ros": "ros",
    "version": "tag",
    "zephyr": "zephyr",
}
PHASES = {
    "ci": ("CI", "vérifier"),
    "version": ("Version", "numéroter, publier"),
    "delivery": ("Livraison", "construire l'artefact"),
    "deploy": ("Déploiement", "mettre en service"),
}
WIDTH = 1362
PER_LINE = {"ci": 2}  # cards side by side in a cell, 1 by default
HEAD, LINE, PAD, GAP = 100, 19, 11, 9  # px, shared by the CSS and the heights

CSS = f"""* {{ box-sizing:border-box; }}
body {{ margin:0; width:{WIDTH}px; padding:26px 28px; background:var(--color-paper); color:var(--color-ink); font-family:var(--font-body); }}
header {{ height:{HEAD - 26}px; }}
h1 {{ font:700 26px/1.2 var(--font-display); margin:0; }}
header p {{ margin:6px 0 0; font-size:14px; color:var(--color-ink-2); }}
.grid {{ display:grid; grid-template-columns:270px 410px 206px 214px 206px; }}
.grid > * {{ border-bottom:1px solid var(--color-rule-2); padding:{PAD}px 8px; }}
.th b {{ display:block; font:700 16px var(--font-display); }}
.th span, .pipeline span {{ font-size:12px; color:var(--color-muted); }}
.pipeline {{ display:flex; align-items:center; gap:11px; }}
.pipeline img {{ width:38px; height:38px; padding:7px; object-fit:contain; background:#fff; border:2px solid var(--theme); border-radius:10px; flex:none; }}
.pipeline b {{ display:block; font:700 13.5px var(--font-mono); white-space:nowrap; }}
.cell {{ display:flex; flex-wrap:wrap; gap:{GAP}px; align-items:flex-start; align-content:flex-start; }}
.cell:has(i) {{ place-content:center; }}
.cell i {{ width:16px; height:2px; background:var(--color-rule-2); }}
.card {{ width:192px; background:#fff; border:1px solid var(--color-rule-2); border-top:4px solid var(--theme); border-radius:8px; padding:7px 10px; }}
.card b {{ display:block; font:700 12.5px/{LINE}px var(--font-mono); white-space:nowrap; }}
.card ul {{ list-style:none; margin:4px 0 0; padding:0; }}
.card li {{ display:flex; align-items:center; gap:6px; height:{LINE}px; font:11.5px var(--font-mono); color:var(--color-ink-2); white-space:nowrap; }}
.card li img {{ width:13px; height:13px; object-fit:contain; }}
.card .none {{ color:var(--color-muted); }}
"""


def phase(workflow: str) -> str:
    prefix = workflow.split("-")[0]
    return prefix if prefix in PHASES else "ci"


def img(icon: str) -> str:
    return f'<img src="%%ICON_{icon}%%" alt="">'


def card(workflow: str, actions: list[str]) -> str:
    items = "".join(
        f"<li>{img(ACTION_ICONS.get(a) or ACTION_ICONS[a.split('/')[0]])}{a}</li>"
        for a in actions
    )
    items = items or '<li class="none">aucune action</li>'
    color = THEMES[WORKFLOWS[workflow]][0]
    return f'<div class="card" style="--theme:{color}"><b>{workflow}</b><ul>{items}</ul></div>'


def cell_height(name: str, workflows: list[str], links: dict[str, list[str]]) -> int:
    """Height of a cell: its cards wrap by lines, each as high as its tallest card."""
    size = PER_LINE.get(name, 1)
    heights = [5 + 14 + LINE + 4 + LINE * max(1, len(links[w])) for w in workflows]
    lines = [max(heights[i : i + size]) for i in range(0, len(heights), size)]
    return sum(lines) + GAP * (len(lines) - 1) + 2 * PAD + 1 if lines else 0


def main() -> None:
    links = read_links(REPO)
    listed = {*PIPELINES, *WORKFLOWS}
    if listed != set(links):
        names = ", ".join(sorted(listed ^ set(links)))
        sys.exit(f"overview.py: PIPELINES or WORKFLOWS to update for: {names}")

    unused = set(WORKFLOWS) - {w for p in PIPELINES for w in links[p]}
    if unused:
        sys.exit(f"overview.py: no pipeline calls {', '.join(sorted(unused))}")

    cells = '<div class="th"><b>Pipeline</b><span>ce que le projet appelle</span></div>'
    for title, text in PHASES.values():
        cells += f'<div class="th"><b>{title}</b><span>{text}</span></div>'
    rows = [62]
    for pipeline, (theme, text) in PIPELINES.items():
        color, icon = THEMES[theme]
        name = pipeline.removeprefix("pipeline-")
        cells += (
            f'\n<div class="pipeline" style="--theme:{color}">{img(icon)}'
            f"<div><b>{name}</b><span>{text}</span></div></div>"
        )
        height = 0
        for key in PHASES:
            called = [w for w in WORKFLOWS if w in links[pipeline] and phase(w) == key]
            cards = "".join(card(w, links[w]) for w in called)
            cells += f'<div class="cell">{cards or "<i></i>"}</div>'
            height = max(height, cell_height(key, called, links))
        rows.append(height)

    fonts = "\n".join(re.findall(r"@font-face\s*\{.*?\}", TEMPLATE, re.DOTALL))
    tokens = re.search(r":root \{.*?\n\}", TEMPLATE, re.DOTALL)[0]
    page = f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="{OVERVIEW_LINKS}" content="{html.escape(json.dumps(links))}">
<title>Vue d'ensemble du catalogue</title>
<style>
{fonts}
{tokens}
{CSS}.grid {{ grid-template-rows:{" ".join(f"{r}px" for r in rows)}; }}
</style>
</head>
<body>
<header>
<h1>catie-aq/workflows, vue d'ensemble</h1>
<p>Une ligne par pipeline. Chaque carte est un workflow, avec les actions qu'il appelle. Un même workflow peut servir à plusieurs pipelines.</p>
</header>
<div class="grid">
{cells}
</div>
</body>
</html>
"""
    path = OUT / "overview.html"
    path.write_text(inline(page))
    render(path, path.with_suffix(".png"), WIDTH, HEAD + sum(rows) + 26)
    print("docs/img/overview.png")


if __name__ == "__main__":
    main()
