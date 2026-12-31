# /// script
# requires-python = ">=3.10"
# ///
"""Generate the pipeline diagrams of docs/img/ (PNG and self-contained HTML source).

One spec per pipeline at the end of this file. Usage, from the repository root:
  uv run .claude/skills/schemas-pipelines/generate.py [pipeline-name ...]
Needs Google Chrome or Chromium (headless) for the PNG; set CHROME to its path
if it is not on PATH. See SKILL.md.
"""

import base64
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent
ASSETS = SKILL / "assets"
REPO = SKILL.parents[2]
OUT = REPO / "docs" / "img"
TEMPLATE = (ASSETS / "template.html").read_text()
MIME = {".svg": "image/svg+xml", ".png": "image/png"}
FONTS = {"DISPLAY": "Geist.woff2", "JBM": "JetBrainsMono.woff2"}


def b64(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode()


def inline(html: str) -> str:
    """Embed fonts and icons as data URIs, so the HTML works offline."""
    for token, name in FONTS.items():
        html = html.replace(f"%%FONT_{token}%%", b64(ASSETS / "fonts" / name))
    for icon in sorted((ASSETS / "icons").iterdir()):
        if icon.suffix in MIME:
            uri = f"data:{MIME[icon.suffix]};base64,{b64(icon)}"
            html = html.replace(f"%%ICON_{icon.stem}%%", uri)
    left = sorted(set(re.findall(r"%%[A-Za-z0-9_-]+%%", html)))
    if left:
        sys.exit(
            f"unresolved tokens: {', '.join(left)} (missing file in assets/icons?)"
        )
    return html


def render(html_path: Path, png_path: Path, width: int, height: int) -> None:
    """Screenshot the page with a headless Chrome, transparent background."""
    chrome = os.environ.get("CHROME") or next(
        (
            c
            for c in ("google-chrome", "chromium", "chromium-browser")
            if shutil.which(c)
        ),
        None,
    )
    if not chrome:
        sys.exit("Chrome or Chromium not found: set CHROME")
    subprocess.run(
        [
            chrome,
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            "--default-background-color=00000000",
            "--force-device-scale-factor=2",
            f"--window-size={width},{height}",
            f"--screenshot={png_path}",
            html_path.as_uri(),
        ],
        check=True,
        capture_output=True,
    )


CSS = """.head { align-items:stretch; border-bottom:none; padding-bottom:0; height:214px; margin-bottom:24px; }
body { background: transparent; padding: 0; }
.page { width: 962px; max-width: none; }
.scroller { overflow: visible; }
.titlebox { border:1px solid var(--color-rule-2); border-radius: var(--radius-card); background: var(--color-paper-2); padding: 18px 22px; }
.sub { margin-top: var(--space-sm); max-width: 500px; font-size: 15px; line-height: 1.6; color: var(--color-ink-2); }
.card { width: 430px; border:1px solid var(--color-rule-2); border-radius: var(--radius-card); background: var(--color-paper-2);
  padding: 14px 16px; display:grid; grid-template-columns: 96px 1fr; gap: 9px 12px; font-size: 12.5px; line-height:1.45; align-content:start; }
.card dt { font-family: var(--font-mono); font-size: 10.5px; letter-spacing:0.04em; color: var(--color-muted); padding-top:2px; }
.card dd { color: var(--color-ink); }
.card code { font-family: var(--font-mono); font-size: 11.5px; }
.card .job { display:flex; align-items:center; gap:8px; margin-bottom:5px; }
.card .job:last-child { margin-bottom:0; }
.card .job img { width:18px; height:18px; object-fit:contain; background:#fff; border:1px solid var(--color-rule-2); border-radius:5px; padding:2px; box-sizing:content-box; }
.card .job code { white-space:nowrap; font-weight:600; color: var(--color-ink); }
.card .job small { white-space:nowrap; margin-left:auto; font-family: var(--font-mono); font-size:10px; letter-spacing:0.04em; color: var(--color-muted); }
.lane-h { position:absolute; top:14px; left:16px; right:16px; }
.lane-h b { display:block; font-family: var(--font-display); font-size:15px; font-weight:700; }
.lane-h span { display:block; margin-top:3px; font-size:11.5px; line-height:1.45; color: var(--color-ink-2); }
.gb .lane-h b { color: var(--color-accent); }
.ga .lane-h b { color: var(--color-g1-ink); }
"""


HEAD = 214  # header height, for up to four workflows in the card


def head_height(spec):
    return HEAD + 28 * max(0, len(spec["workflows"]) - 4)


def node(cx, top, icon, name, role):
    return (
        f'    <div class="node" style="left:{cx - 66}px;top:{top}px">\n'
        f'      <div class="tile{" wide" if icon == "zephyr" else ""}"><img src="%%ICON_{icon}%%" alt=""></div>\n'
        f'      <div class="name"><span>{name}</span></div><div class="role"><span>{role}</span></div>\n'
        f"    </div>\n"
    )


def label(x, y, text, accent=True, anchor=None):
    a = f' text-anchor="{anchor}"' if anchor else ""
    return f'      <text class="el{" a" if accent else ""}" x="{x}" y="{y}"{a}>{text}</text>\n'


def down(cx, top1, top2, text=None, cls="e"):
    s = f'      <path class="{cls}" d="M{cx} {top1 + 106} V{top2 - 6}" marker-end="url(#ar)"/>\n'
    if text:
        s += label(cx + 10, (top1 + 100 + top2) // 2 + 4, text, cls == "e")
    return s


def elbow(cx1, top1, cx2, top2, band, text=None, cls="e"):
    s = f'      <path class="{cls}" d="M{cx1} {top1 + 106} V{band} H{cx2} V{top2 - 6}" marker-end="url(#ar)"/>\n'
    if text:
        s += label(cx2 + 10, (band + top2) // 2 + 4, text, cls == "e")
    return s


def side(cx1, top, cx2, text=None, cls="n dash"):
    y = top + 30
    s = f'      <path class="{cls}" d="M{cx1 + 34} {y} H{cx2 - 34}" marker-end="url(#ar)"/>\n'
    if text:
        s += label((cx1 + cx2) // 2, y - 8, text, cls.startswith("e"), "middle")
    return s


def lane(cls, left, top, width, height, title, text):
    return (
        f'    <div class="group {cls}" style="left:{left}px; top:{top}px; width:{width}px; height:{height}px;">\n'
        f'      <div class="lane-h"><b>{title}</b><span>{text}</span></div>\n    </div>\n'
    )


def build(spec):
    W, H = 960, spec["H"]
    t = TEMPLATE.replace(
        '<html lang="en"><!-- set lang to the label language, e.g. "ja" for Japanese labels -->',
        '<html lang="fr">',
    )
    t = t.replace("<title><!-- TITLE --></title>", f"<title>{spec['title']}</title>")
    t = t.replace(
        "width: 1000px; height: 540px; background",
        f"width: {W}px; height: {H}px; background",
    )
    t = t.replace(
        "svg.edges { position:absolute; inset:0; width:1000px; height:540px;",
        f"svg.edges {{ position:absolute; inset:0; width:{W}px; height:{H}px;",
    )
    css = CSS.replace(f"height:{HEAD}px", f"height:{head_height(spec)}px")
    t = t.replace("</style>", css + "</style>")
    head, end = t.index('  <header class="head">'), t.index("</div>\n</body>")
    jobs = "".join(
        f'        <div class="job"><img src="%%ICON_{i}%%" alt=""><code>{wf}</code><small>job {job}</small></div>\n'
        for i, wf, job in spec["workflows"]
    )
    body = f"""  <header class="head">
    <div class="titlebox">
      <div class="kicker">catie-aq/workflows · {spec["ref"]}</div>
      <h1>{spec.get("h1", spec["title"])}</h1>
      <p class="sub">{spec["sub"]}</p>
    </div>
    <dl class="card">
      <dt>fichier</dt><dd><code>{spec["slug"]}.yml</code></dd>
      <dt>pour</dt><dd>{spec["pour"]}</dd>
      <dt>déclenché par</dt><dd>{spec["declenche"]}</dd>
      <dt>workflows</dt><dd>
{jobs}      </dd>
    </dl>
  </header>

  <div class="scroller">
  <div class="canvas">

{spec["lanes"]}
    <svg class="edges" viewBox="0 0 {W} {H}" aria-hidden="true">
      <defs>
        <marker id="ar" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
          <path d="M0 0 L10 5 L0 10 z" fill="context-stroke"/>
        </marker>
      </defs>
{spec["edges"]}    </svg>

{spec["nodes"]}
  </div>
  </div>

"""
    return t[:head] + body + t[end:]


STEP = 130  # vertical distance between two tiles
T = [100 + STEP * i for i in range(8)]
PR_TEXT = "Vérifier avant la fusion. Un nouveau commit annule le run en cours."
MAIN_TEXT = "Livrer et déployer. Un commit à la fois, dans l'ordre des push."


def column(cx, steps, labels):
    nodes = "".join(node(cx, T[i], *s) for i, s in enumerate(steps))
    edges = "".join(down(cx, T[i], T[i + 1], labels[i]) for i in range(len(steps) - 1))
    return nodes, edges


def trunk(slug, ref, title, sub, pour, ci_steps, ci_labels, ci_wf):
    chart = ("helm", "Helm", "parallèle à la CI")
    P, M = 240, 640
    pr_steps = [
        ("github", "Pull request", "nouveau commit"),
        *ci_steps,
        chart,
        ("docker", "Docker", "build, sans push"),
        ("done", "Prête à fusionner", "rien n'est publié"),
    ]
    mn_steps = [
        ("github", "Push sur main", "ou lancement manuel"),
        *ci_steps,
        chart,
        ("docker", "Docker", "build de l'image"),
        ("github", "GHCR", "push sha-&lt;commit&gt;"),
        ("helm", "Helm", "upgrade --install"),
        ("kubernetes", "Kubernetes", "release à jour"),
    ]
    pr_n, pr_e = column(P, pr_steps, [None, *ci_labels, "chart OK", "build OK"])
    mn_n, mn_e = column(
        M,
        mn_steps,
        [None, *ci_labels, "chart OK", "build OK", "image publiée", "succès"],
    )
    helm = len(mn_steps) - 2
    rb = node(820, T[helm], "rollback", "Rollback", "après diagnostic")
    pr_h, mn_h = T[len(pr_steps) - 1] + 130 - 20, T[len(mn_steps) - 1] + 130 - 20
    return {
        "slug": slug,
        "ref": ref,
        "title": title,
        "sub": sub,
        "pour": pour,
        "H": mn_h + 50,
        "declenche": "pull request, push sur main, lancement manuel",
        "workflows": [
            ci_wf,
            ("helm", "ci-helm-chart", "chart"),
            ("docker", "delivery-docker", "delivery"),
            ("helm", "deploy-helm", "deploy"),
        ],
        "lanes": lane("gb", 30, 20, 420, pr_h, "Pull request", PR_TEXT)
        + lane(
            "ga", 480, 20, 450, mn_h, "Push sur main ou lancement manuel", MAIN_TEXT
        ),
        "edges": pr_e + mn_e + side(M, T[helm], 820, "échec"),
        "nodes": pr_n + mn_n + rb,
    }


def ci_pipeline(slug, ref, title, sub, pour, steps, labels, wf):
    n, e = column(
        480,
        [
            ("github", "Événement", "choisi par le projet"),
            *steps,
            ("done", "Vérifié", "rien n'est publié"),
        ],
        [None, *labels],
    )
    h = T[len(steps) + 1] + 130 - 20
    return {
        "slug": slug,
        "ref": ref,
        "title": title,
        "sub": sub,
        "pour": pour,
        "H": h + 50,
        "declenche": "les événements du <code>pipeline.yml</code> du projet (pull request dans l'exemple)",
        "workflows": [wf],
        "lanes": lane(
            "gb",
            30,
            20,
            900,
            h,
            "Pull request, ou tout autre événement choisi par le projet",
            "Vérifier le dépôt. Le traitement est le même quel que soit l'événement, et rien n'est publié.",
        ),
        "edges": e,
        "nodes": n,
    }


PRECOMMIT = ("precommit", "pre-commit", "run --all-files")
PYTEST = ("pytest", "pytest", "uv run pytest")

specs = [
    ci_pipeline(
        "pipeline-ci",
        "REF-003",
        "Pipeline ci",
        "Pour tout dépôt sans livraison : documentation, scripts, configuration, recherche. Le dépôt passe ses hooks pre-commit, rien de plus.",
        "tout dépôt sans livraison (doc, scripts, configuration, recherche)",
        [PRECOMMIT],
        ["lint OK"],
        ("precommit", "ci-pre-commit", "ci"),
    ),
    ci_pipeline(
        "pipeline-python-ci",
        "REF-004",
        "Pipeline Python ci",
        "Pour un projet Python sans livraison. Le dépôt passe ses hooks pre-commit, puis les tests pytest dans l'environnement du projet.",
        "projet Python (uv ou poetry) sans livraison",
        [PRECOMMIT, PYTEST],
        ["lint OK", "tests OK"],
        ("pytest", "python-ci", "ci"),
    ),
    trunk(
        "pipeline-service-trunk",
        "REF-005",
        "Pipeline service-trunk",
        "Pour un service déployé avec Helm, quelle que soit sa technologie, avec ou sans image construite. Chaque pull request est vérifiée sans rien publier&nbsp;; chaque commit de main est vérifié, publié en image (facultative) puis déployé.",
        "service en conteneur avec un chart Helm, image facultative",
        [PRECOMMIT],
        ["lint OK"],
        ("precommit", "ci-pre-commit", "ci"),
    ),
    trunk(
        "pipeline-python-service-trunk",
        "REF-006",
        "Pipeline Python service-trunk",
        "Pour un service Python livré en image Docker et déployé avec Helm. Chaque pull request est vérifiée sans rien publier&nbsp;; chaque commit de main est vérifié, publié en image puis déployé.",
        "projet Python (uv ou poetry) avec un Dockerfile et un chart Helm",
        [PRECOMMIT, PYTEST],
        ["lint OK", "tests OK"],
        ("pytest", "python-ci", "ci"),
    ),
]

# Zephyr: one lane, routed on the input kind; one column per variant.
C, A, D, K, S, R = 480, 120, 300, 480, 660, 825
B = [410 + STEP * i for i in range(5)]
z_nodes = node(C, 100, "github", "Pull request", "ou push sur main") + node(
    C, 230, "kind", "Entrée kind", "variante du projet"
)
Z_MANIFEST = ("west", "west init", "workspace de test")
Z_COLUMNS = {
    A: [
        PRECOMMIT,
        ("west", "west init", "depuis le west.yml"),
        ("zephyr", "west build", "compile le firmware"),
        ("done", "Firmware compilé", "signé si clé prévue"),
    ],
    D: [
        PRECOMMIT,
        ("manifest", "west.yml de test", "module, cartes"),
        Z_MANIFEST,
        ("zephyr", "twister", "samples par carte"),
        ("done", "Samples compilés", "rien n'est publié"),
    ],
    K: [
        PRECOMMIT,
        ("manifest", "west.yml de test", "tous les modules"),
        Z_MANIFEST,
        ("zephyr", "twister", "tests de Zephyr"),
        ("done", "Cartes vérifiées", "rien n'est publié"),
    ],
    S: [
        PRECOMMIT,
        ("manifest", "west.yml de test", "module, carte"),
        Z_MANIFEST,
        ("zephyr", "west build", "blinky par shield"),
        ("done", "Shields vérifiés", "rien n'est publié"),
    ],
}
for x, steps in Z_COLUMNS.items():
    z_nodes += "".join(node(x, B[i], *step) for i, step in enumerate(steps))
z_nodes += node(R, B[0], "reject", "Échec", "kind inconnu")
z_edges = down(C, 100, 230)
z_edges += (
    elbow(C, 230, A, B[0], 360, "application")
    + elbow(C, 230, D, B[0], 360, "driver")
    + elbow(C, 230, K, B[0], 360, "board")
    + elbow(C, 230, S, B[0], 360, "shield")
    + elbow(C, 230, R, B[0], 360, "autre valeur", "n dash")
)
z_edges += (
    down(A, B[0], B[1], "lint OK")
    + down(A, B[1], B[2], "workspace prêt")
    + down(A, B[2], B[3], "build OK")
)
for x, last in ((D, "samples OK"), (K, "tests OK"), (S, "builds OK")):
    z_edges += (
        down(x, B[0], B[1], "lint OK")
        + down(x, B[1], B[2])
        + down(x, B[2], B[3], "workspace prêt")
        + down(x, B[3], B[4], last)
    )
z_h = B[4] + 130 - 20
specs.append(
    {
        "slug": "pipeline-zephyr-ci",
        "ref": "REF-011",
        "title": "Pipeline Zephyr ci",
        "H": z_h + 50,
        "sub": "Pour une application, un driver, une carte ou un shield Zephyr, sans livraison. Le projet choisit sa variante avec l'entrée kind ; le pipeline vérifie que son code se construit.",
        "pour": "projet Zephyr (6TRON compris), sans livraison",
        "declenche": "pull request, push sur main",
        "workflows": [
            ("zephyr", "zephyr-application-ci", "application"),
            ("zephyr", "zephyr-driver-ci", "driver"),
            ("zephyr", "zephyr-board-ci", "board"),
            ("zephyr", "zephyr-shield-ci", "shield"),
            ("reject", "ci-reject", "unknown-kind"),
        ],
        "lanes": lane(
            "gb",
            30,
            20,
            900,
            z_h,
            "Pull request ou push sur main",
            "Vérifier que le code se construit. Même traitement sur les deux événements, rien n'est publié.",
        ),
        "edges": z_edges,
        "nodes": z_nodes,
    }
)


# Python artifact-release: two lanes, ci (left column) and version (right column)
# start together. tagpr keeps the release pull request, then tags the release.
R0, R1, R2, R3, R4 = 100, 240, 370, 500, 670
PR, PR_CI, PR_V = 240, 130, 335
MN, MN_CI, MN_V = 705, 590, 820
BUILD = ("package", "uv build", "wheel et sdist")
r_nodes = (
    node(PR, R0, "github", "Pull request", "commit ou label")
    + node(PR_CI, R1, *PRECOMMIT)
    + node(PR_V, R1, "tag", "Labels", "le plus fort gagne")
    + node(PR_CI, R2, *PYTEST)
    + node(PR_V, R2, "tag", "Label patch", "ajouté à la PR")
    + node(PR_CI, R3, *BUILD)
    + node(PR_CI, R4, "done", "Prête à fusionner", "rien n'est publié")
    + node(PR_V, R4, "github", "Pré-version", "tag 1.7.0.dev57")
    + node(MN, R0, "github", "Push sur main", "ou lancement manuel")
    + node(MN_CI, R1, *PRECOMMIT)
    + node(MN_V, R1, "pull-request", "tagpr", "lit les labels")
    + node(MN_CI, R2, *PYTEST)
    + node(MN_V, R2, "github", "PR de release", "créée ou à jour")
    + node(MN_CI, R3, *BUILD)
    + node(MN_CI, R4, "pull-request", "tagpr", "pose le tag 1.7.0")
    + node(MN_V, R4, "github", "Release GitHub", "wheel et sdist")
)
r_edges = (
    elbow(PR, R0, PR_CI, R1, R0 + 120)
    + elbow(PR, R0, PR_V, R1, R0 + 120)
    + down(PR_CI, R1, R2, "lint OK")
    + down(PR_V, R1, R2, "sans niveau")
    + down(PR_CI, R2, R3, "tests OK")
    + elbow(PR_CI, R3, PR_V, R4, R3 + 124, "si prerelease")
    + down(PR_CI, R3, R4, "build OK")
    + elbow(MN, R0, MN_CI, R1, R0 + 120)
    + elbow(MN, R0, MN_V, R1, R0 + 120)
    + down(MN_CI, R1, R2, "lint OK")
    + down(MN_V, R1, R2, "commit normal")
    + down(MN_CI, R2, R3, "tests OK")
    + down(MN_CI, R3, R4, "si PR de release fusionnée")
    + side(MN_CI, R4, MN_V, "tag posé", "e")
)
r_h = R4 + 130 - 20
specs.append(
    {
        "slug": "pipeline-python-artifact-release",
        "ref": "REF-018",
        "title": "Pipeline Python artifact-release",
        "h1": 'Pipeline Python <span style="white-space:nowrap">artifact-release</span>',
        "H": r_h + 50,
        "sub": "Pour un paquet Python dont d'autres projets utilisent les versions. Les labels des pull requests donnent le numéro&nbsp;; chaque commit de main met à jour la PR de release, et la fusion de cette PR publie la version.",
        "pour": "paquet Python (uv ou poetry) versionné",
        "declenche": "pull request, push sur main, lancement manuel",
        "workflows": [
            ("pytest", "python-ci", "ci"),
            ("pull-request", "version-plan", "version"),
            ("package", "delivery-python", "delivery"),
            ("github", "version-publish", "publish"),
        ],
        "lanes": lane(
            "gb",
            30,
            20,
            420,
            r_h,
            "Pull request",
            "Tester le code, poser le label. Un nouveau commit annule la CI en cours.",
        )
        + lane(
            "ga",
            480,
            20,
            450,
            r_h,
            "Push sur main ou lancement manuel",
            "Préparer la release, la publier à sa fusion. Un run à la fois.",
        ),
        "edges": r_edges,
        "nodes": r_nodes,
    }
)


# Zephyr artifact-release: two lanes as for Python, ci (left column) and version
# (right column). The release build is a second one, with the production key.
DEV_BUILD = ("zephyr", "west build", "clé de développement")
zr_nodes = (
    node(PR, R0, "github", "Pull request", "commit ou label")
    + node(PR_CI, R1, *PRECOMMIT)
    + node(PR_V, R1, "tag", "Labels", "le plus fort gagne")
    + node(PR_CI, R2, *DEV_BUILD)
    + node(PR_V, R2, "tag", "Label patch", "ajouté à la PR")
    + node(PR_CI, R4, "done", "Prête à fusionner", "rien n'est publié")
    + node(MN, R0, "github", "Push sur main", "ou lancement manuel")
    + node(MN_CI, R1, *PRECOMMIT)
    + node(MN_V, R1, "pull-request", "tagpr", "lit les labels")
    + node(MN_CI, R2, *DEV_BUILD)
    + node(MN_V, R2, "github", "PR de release", "écrit VERSION")
    + node(MN_CI, R3, "zephyr", "west build", "clé de production")
    + node(MN_CI, R4, "pull-request", "tagpr", "pose le tag v1.3.0")
    + node(MN_V, R4, "github", "Release GitHub", "fichiers .hex, .bin")
)
zr_edges = (
    elbow(PR, R0, PR_CI, R1, R0 + 120)
    + elbow(PR, R0, PR_V, R1, R0 + 120)
    + down(PR_CI, R1, R2, "lint OK")
    + down(PR_V, R1, R2, "sans niveau")
    + down(PR_CI, R2, R4, "build OK")
    + elbow(MN, R0, MN_CI, R1, R0 + 120)
    + elbow(MN, R0, MN_V, R1, R0 + 120)
    + down(MN_CI, R1, R2, "lint OK")
    + down(MN_V, R1, R2, "commit normal")
    + down(MN_CI, R2, R3, "si PR de release fusionnée")
    + down(MN_CI, R3, R4, "build OK")
    + side(MN_CI, R4, MN_V, "tag posé", "e")
)
specs.append(
    {
        "slug": "pipeline-zephyr-artifact-release",
        "ref": "REF-027",
        "title": "Pipeline Zephyr artifact-release",
        "h1": 'Pipeline Zephyr <span style="white-space:nowrap">artifact-release</span>',
        "H": r_h + 50,
        "sub": "Pour le firmware d'une application Zephyr publié avec un numéro de version. Les labels des pull requests donnent le numéro&nbsp;; chaque commit de main met à jour la PR de release, et la fusion de cette PR publie le firmware.",
        "pour": "application Zephyr versionnée",
        "declenche": "pull request, push sur main, lancement manuel",
        "workflows": [
            ("zephyr", "zephyr-application-ci", "ci"),
            ("pull-request", "version-plan", "version"),
            ("zephyr", "delivery-zephyr", "delivery"),
            ("github", "version-publish", "publish"),
        ],
        "lanes": lane(
            "gb",
            30,
            20,
            420,
            r_h,
            "Pull request",
            "Construire le firmware, poser le label. Un nouveau commit annule la CI en cours.",
        )
        + lane(
            "ga",
            480,
            20,
            450,
            r_h,
            "Push sur main ou lancement manuel",
            "Préparer la release, la publier à sa fusion. Un run à la fois.",
        ),
        "edges": zr_edges,
        "nodes": zr_nodes,
    }
)


# Docker artifact-trunk: the same steps on both lanes, only main publishes.
D_PR, D_MN = 240, 705
d_steps = [
    PRECOMMIT,
    ("docker", "Docker", "build de l'image"),
    ("docker", "Docker Compose", "si test-file"),
]
d_labels = [None, "lint OK", "build OK", "image saine"]
d_pr_n, d_pr_e = column(
    D_PR,
    [
        ("github", "Pull request", "nouveau commit"),
        *d_steps,
        ("done", "Prête à fusionner", "rien n'est publié"),
    ],
    d_labels,
)
d_mn_n, d_mn_e = column(
    D_MN,
    [
        ("github", "Push sur main", "ou lancement manuel"),
        *d_steps,
        ("github", "GHCR", "push sha-&lt;commit&gt;"),
    ],
    d_labels,
)
d_h = T[4] + 130 - 20
specs.append(
    {
        "slug": "pipeline-docker-artifact-trunk",
        "ref": "REF-020",
        "title": "Pipeline docker-artifact-trunk",
        "h1": 'Pipeline <span style="white-space:nowrap">docker-artifact-trunk</span>',
        "H": d_h + 50,
        "sub": "Pour une image Docker utilisée par d'autres projets, que son dépôt ne déploie pas. Chaque pull request construit l'image sans la publier&nbsp;; chaque push sur main publie la sienne, après un test de démarrage si le projet en fournit un.",
        "pour": "image Docker utilisée par d'autres projets",
        "declenche": "pull request, push sur main, lancement manuel",
        "workflows": [
            ("precommit", "ci-pre-commit", "ci"),
            ("docker", "delivery-docker", "delivery"),
        ],
        "lanes": lane("gb", 30, 20, 420, d_h, "Pull request", PR_TEXT)
        + lane(
            "ga",
            480,
            20,
            450,
            d_h,
            "Push sur main ou lancement manuel",
            "Publier une image par push. Aucun run n'est sauté.",
        ),
        "edges": d_pr_e + d_mn_e,
        "nodes": d_pr_n + d_mn_n,
    }
)

# Docker artifact-release: two lanes as for Python, delivery (left column) and
# version (right column). The image is built once; its number comes last.
DR = [100, 240, 370, 500, 630, 760, 890]
DR_BUILD = ("docker", "Docker", "build de l'image")
DR_TEST = ("docker", "Docker Compose", "si test-file")
dr_nodes = (
    node(PR, DR[0], "github", "Pull request", "commit ou label")
    + node(PR_CI, DR[1], *PRECOMMIT)
    + node(PR_V, DR[1], "tag", "Labels", "le plus fort gagne")
    + node(PR_CI, DR[2], *DR_BUILD)
    + node(PR_V, DR[2], "tag", "Label patch", "ajouté à la PR")
    + node(PR_CI, DR[3], *DR_TEST)
    + node(PR_CI, DR[4], "done", "Prête à fusionner", "rien n'est publié")
    + node(MN, DR[0], "github", "Push sur main", "ou lancement manuel")
    + node(MN_CI, DR[1], *PRECOMMIT)
    + node(MN_V, DR[1], "pull-request", "tagpr", "lit les labels")
    + node(MN_CI, DR[2], *DR_BUILD)
    + node(MN_V, DR[2], "github", "PR de release", "créée ou à jour")
    + node(MN_CI, DR[3], *DR_TEST)
    + node(MN_CI, DR[4], "github", "GHCR", "push sha-&lt;commit&gt;")
    + node(MN_CI, DR[5], "pull-request", "tagpr", "pose le tag 1.7.0")
    + node(MN_V, DR[5], "github", "Release GitHub", "notes de version")
    + node(MN_V, DR[6], "github", "GHCR", "ajoute le tag 1.7.0")
)
dr_edges = (
    elbow(PR, DR[0], PR_CI, DR[1], DR[0] + 120)
    + elbow(PR, DR[0], PR_V, DR[1], DR[0] + 120)
    + down(PR_CI, DR[1], DR[2], "lint OK")
    + down(PR_V, DR[1], DR[2], "sans niveau")
    + down(PR_CI, DR[2], DR[3], "build OK")
    + down(PR_CI, DR[3], DR[4], "image saine")
    + elbow(MN, DR[0], MN_CI, DR[1], DR[0] + 120)
    + elbow(MN, DR[0], MN_V, DR[1], DR[0] + 120)
    + down(MN_CI, DR[1], DR[2], "lint OK")
    + down(MN_V, DR[1], DR[2], "commit normal")
    + down(MN_CI, DR[2], DR[3], "build OK")
    + down(MN_CI, DR[3], DR[4], "image saine")
    + down(MN_CI, DR[4], DR[5], "si PR de release fusionnée")
    + side(MN_CI, DR[5], MN_V, "tag posé", "e")
    + down(MN_V, DR[5], DR[6], "release créée")
)
dr_pr_h, dr_mn_h = DR[4] + 130 - 20, DR[6] + 130 - 20
specs.append(
    {
        "slug": "pipeline-docker-artifact-release",
        "ref": "REF-030",
        "title": "Pipeline docker-artifact-release",
        "h1": 'Pipeline <span style="white-space:nowrap">docker-artifact-release</span>',
        "H": dr_mn_h + 50,
        "sub": "Pour une image Docker dont d'autres projets utilisent les versions. Les labels des pull requests donnent le numéro&nbsp;; chaque push sur main publie une image et met à jour la PR de release, et la fusion de cette PR donne son numéro à l'image.",
        "pour": "image Docker versionnée",
        "declenche": "pull request, push sur main, lancement manuel",
        "workflows": [
            ("precommit", "ci-pre-commit", "ci"),
            ("pull-request", "version-plan", "version"),
            ("docker", "delivery-docker", "delivery"),
            ("github", "version-publish", "publish"),
            ("docker", "delivery-docker-version", "number"),
        ],
        "lanes": lane(
            "gb",
            30,
            20,
            420,
            dr_pr_h,
            "Pull request",
            "Tester l'image, poser le label. Un nouveau commit annule la CI et la construction en cours.",
        )
        + lane(
            "ga",
            480,
            20,
            450,
            dr_mn_h,
            "Push sur main ou lancement manuel",
            "Publier l'image, la numéroter à la release. Un run à la fois.",
        ),
        "edges": dr_edges,
        "nodes": dr_nodes,
    }
)

# Doc artifact-trunk: one lane, the same steps on every event, nothing published.
doc_n, doc_e = column(
    480,
    [
        ("github", "Événement", "choisi par le projet"),
        PRECOMMIT,
        ("docker", "Moteur CATIE", "pandoc et xelatex"),
        ("package", "Artefact du run", "upload-artifact"),
        ("done", "PDF gardés", "rien n'est publié"),
    ],
    [None, "lint OK", "PDF compilés", "upload OK"],
)
doc_h = T[4] + 130 - 20
specs.append(
    {
        "slug": "pipeline-doc-artifact-trunk",
        "ref": "REF-021",
        "title": "Pipeline doc-artifact-trunk",
        "h1": 'Pipeline <span style="white-space:nowrap">doc-artifact-trunk</span>',
        "H": doc_h + 50,
        "sub": "Pour un dépôt dont les documents Markdown sortent en PDF. Chaque événement lance les hooks pre-commit, compile les documents avec le moteur CATIE, puis garde les PDF comme artefact du run.",
        "pour": "dépôt de documents Markdown compilés en PDF",
        "declenche": "les événements du <code>pipeline.yml</code> du projet (pull request, push sur main)",
        "workflows": [
            ("precommit", "ci-pre-commit", "ci"),
            ("package", "delivery-doc", "documents"),
        ],
        "lanes": lane(
            "gb",
            30,
            20,
            900,
            doc_h,
            "Pull request, push sur main ou lancement manuel",
            "Compiler les documents et garder les PDF, rien n'est publié. Un nouveau commit annule le run d'une pull request ; ailleurs, aucun run n'est sauté.",
        ),
        "edges": doc_e,
        "nodes": doc_n,
    }
)


# ROS ci: one lane, two chains side by side. pre-commit does not gate the build.
P, B = 240, 640
ros_nodes = node(480, T[0], "github", "Événement", "choisi par le projet") + node(
    P, T[1], *PRECOMMIT
)
ros_nodes += "".join(
    node(B, T[i], *s)
    for i, s in enumerate(
        [
            ("ros", "Lint ROS 2", "package.xml, CMake"),
            ("ros", "rosdep", ".repos et système"),
            ("ros", "colcon build", "ccache, couverture"),
            ("ros", "colcon test", "tests et couverture"),
        ],
        start=1,
    )
)
ros_nodes += node(480, T[5], "done", "Vérifié", "rien n'est publié")
ros_edges = elbow(480, T[0], P, T[1], T[0] + 120) + elbow(
    480, T[0], B, T[1], T[0] + 120
)
ros_edges += "".join(
    down(B, T[i], T[i + 1], text)
    for i, text in ((1, "lint OK"), (2, "workspace prêt"), (3, "build OK"))
)
ros_edges += (
    f'      <path class="e" d="M{P} {T[1] + 106} V{T[5] + 30} H{480 - 40}" marker-end="url(#ar)"/>\n'
    + label(P + 10, (T[1] + T[5]) // 2 + 60, "hooks OK")
    + f'      <path class="e" d="M{B} {T[4] + 106} V{T[5] + 30} H{480 + 40}" marker-end="url(#ar)"/>\n'
    + label(B + 10, T[4] + 126, "tests OK")
)
ros_h = T[5] + 130 - 20
specs.append(
    {
        "slug": "pipeline-ros-ci",
        "ref": "REF-023",
        "title": "Pipeline ROS ci",
        "H": ros_h + 50,
        "sub": "Pour un projet ROS 2, sans livraison. Chaque événement lance les hooks pre-commit et le lint des paquets, puis compile et teste le workspace avec ses dépendances.",
        "pour": "projet ROS 2 (une distribution), sans livraison",
        "declenche": "les événements du <code>pipeline.yml</code> du projet (pull request, push sur main)",
        "workflows": [("ros", "ros-ci", "ci")],
        "lanes": lane(
            "gb",
            30,
            20,
            900,
            ros_h,
            "Pull request, ou tout autre événement choisi par le projet",
            "Vérifier que les paquets se construisent et passent leurs tests. Un nouveau commit annule le run d'une pull request ; ailleurs, aucun run n'est sauté.",
        ),
        "edges": ros_edges,
        "nodes": ros_nodes,
    }
)


def main() -> None:
    wanted = set(sys.argv[1:])
    unknown = wanted - {s["slug"] for s in specs}
    if unknown:
        sys.exit(f"unknown pipeline: {', '.join(sorted(unknown))}")
    OUT.mkdir(parents=True, exist_ok=True)
    for spec in specs:
        if wanted and spec["slug"] not in wanted:
            continue
        html_path = OUT / f"{spec['slug']}.html"
        html_path.write_text(inline(build(spec)))
        # 26: gap 24 + borders
        height = spec["H"] + head_height(spec) + 26
        render(html_path, OUT / f"{spec['slug']}.png", 962, height)
        print(f"docs/img/{spec['slug']}.png")


if __name__ == "__main__":
    main()
