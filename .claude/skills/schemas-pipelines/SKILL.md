---
name: schemas-pipelines
description: Generate or update the diagram of a pipeline of catie-aq/workflows (docs/img/<pipeline>.png and its HTML source). Use when a pipeline is added, when its jobs, triggers or the workflows it calls change, or when the lint reports a missing diagram or an overview out of date.
---

# Pipeline diagrams

Every pipeline documentation (`docs/REF-<NNN>_pipeline-*.md`) embeds a diagram at the top of its « Fonctionnement » section:

```markdown
![Schéma du pipeline <name>](img/<pipeline>.png)
```

`docs/img/` holds, for each pipeline, the PNG embedded in the documentation and its self-contained HTML source (fonts and logos inlined). The lint refuses a pipeline documentation without its diagram, a PNG without its HTML, an unused image and any other file in `docs/img/`.

Everything needed is in this repository: the scripts, the fonts, the icons and their sources. Only `uv` and Google Chrome or Chromium have to be installed.

## When to regenerate

| Change | Command |
| ---------------------------------------- | ---------------------------------------- |
| the jobs, triggers or called workflows of a pipeline | update its spec in `generate.py`, then `generate.py <pipeline>` |
| a workflow calls another action | `overview.py` |
| a pipeline or a workflow is added or removed | update the lists of `overview.py`, then `overview.py`; for a pipeline, `generate.py <pipeline>` too |

The lint detects an overview out of date and a missing diagram. It cannot detect a pipeline diagram that no longer matches its jobs: read it again whenever the pipeline changes.

Never edit a PNG or an HTML of `docs/img/` by hand: the next run overwrites it.

## Generate

From the repository root:

```bash
uv run .claude/skills/schemas-pipelines/generate.py                  # all pipelines
uv run .claude/skills/schemas-pipelines/generate.py pipeline-ci # one pipeline
```

It writes `docs/img/<pipeline>.html` and `.png`. The PNG needs Google Chrome or Chromium (headless, transparent background); set `CHROME` to its path if it is not on the `PATH`. Open the PNG and read it before committing: no wrapped role line, no label on a line or a box.

## Overview of the catalogue

`docs/img/overview.png`, embedded in `docs/REF-001_catalogue.md`, shows every pipeline with its workflows by phase and their actions:

```bash
uv run .claude/skills/schemas-pipelines/overview.py
```

The calls come from the YAML files; the order, the themes and the texts are in the lists at the top of `overview.py`, which stops when a pipeline or a workflow is missing from them. The lint fails when the calls stored in `overview.html` differ from the code.

## Layout rules

One diagram, read from top to bottom:

- **Header, two boxes.** Left: kicker `catie-aq/workflows · REF-<NNN>`, title, then a two-sentence subtitle: who the pipeline is for, then what it does on each trigger. Right: a card with `fichier`, `pour`, `déclenché par` and `workflows`: one line per called workflow, the workflow name in bold (the documentation to open) and the job name in small (what GitHub shows in the Actions tab).
- **One lane per trigger behaviour.** Blue lane for the pull request (verify, publish nothing), orange lane for push on main or manual run (deliver and deploy). A pipeline that does the same on every event has a single blue lane. Each lane title says the purpose of the trigger and how runs behave when commits pile up (cancelled, or one at a time).
- **One node per tool**, with its official logo and, below, the command or the effect in at most 19 characters.
- **Edge labels say why the next step starts** (`lint OK`, `tests OK`, `build OK`, `image publiée`, `succès`). Failure branches are grey dashed lines (`échec`, `autre valeur`).
- **End node** of a verify lane: a check mark with « rien n'est publié ».
- No legend: the labels carry the meaning.

## Add or change a pipeline

The specs are at the end of `generate.py`:

- `ci_pipeline(...)`: pipelines that only verify (one lane);
- `trunk(...)`: CI, image, Helm deployment (two lanes, rollback on failure);
- a free spec (see the Zephyr, Python artifact-release and Docker artifact-trunk ones) for a pipeline that routes on an input, runs jobs in parallel or publishes without deploying: `node`, `down`, `elbow` and `side` place the nodes and edges on a 150 px grid.

A new tool needs its logo in `assets/icons/<name>.svg` (or `.png`): the official mark from the project's repository or site, never recoloured. A concept without a brand (decision, failure, rollback) uses a Lucide line icon. Add its address to `assets/SOURCES.md`, which also says how the Lucide icons are tinted. Then regenerate, embed the PNG in the documentation, and commit the PNG, the HTML and the change of `generate.py` with the code of the pipeline.

## Assets and licences

- `assets/template.html`: page template from the stack-diagram skill, MIT licence (`assets/LICENSE-template`).
- `assets/fonts/`: Geist and JetBrains Mono, SIL Open Font License (`OFL-*.txt`).
- `assets/icons/`: official logos of the tools (GitHub, pre-commit, pytest, Python, ROS, Docker, Helm, Kubernetes, Zephyr) and Lucide icons (ISC licence); the address of each one is in `assets/SOURCES.md`.

The diagrams of this public repository never show internal information: no cluster, host, namespace or internal URL.
