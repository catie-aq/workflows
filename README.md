# sonu_workflows

Monorepo des workflows GitHub Actions de `catie-aq`, en pilote. Il met en œuvre la refonte décrite dans le dépôt `catie-aq/sonu_workflow` (notes de refonte et page de présentation) : les projets appellent un pipeline, le pipeline enchaîne des workflows, un workflow assemble des actions.

## Vocabulaire

| Terme | Ce que c'est | Nommage |
| ------------ | ---------------------------------------- | -------------------- |
| action | action composite, rangée dans le dossier de son domaine | `<domaine>/<action>/` |
| workflow | workflow réutilisable qui fait une phase pour un domaine | `.github/workflows/<domaine>-<phase>.yml` |
| pipeline | workflow réutilisable qui enchaîne des workflows ; ce que les projets appellent | `.github/workflows/pipeline-<thématique>-<type>.yml` |
| interne | CI de ce dépôt | `.github/workflows/internal-*.yml` |

GitHub impose que les workflows réutilisables soient à plat dans `.github/workflows/` : le domaine est donc le premier mot du nom de fichier.

## Catalogue

| Pipeline | Type | Thématique | Appelle |
| -------------------- | ------------ | ------------ | -------------------- |
| [`pipeline-ci-only`](docs/pipeline-ci-only.md) | `ci-only` | aucune | [`ci-pre-commit`](docs/ci-pre-commit.md) |
| [`pipeline-python-ci-only`](docs/pipeline-python-ci-only.md) | `ci-only` | Python | [`python-ci`](docs/python-ci.md) |

## Utiliser un pipeline

Un seul fichier dans le projet, `.github/workflows/pipeline.yml` : il déclare les déclencheurs du type et appelle le pipeline. Exemple pour un projet Python géré avec uv :

```yaml
name: pipeline
on:
  pull_request:
jobs:
  pipeline:
    uses: catie-aq/sonu_workflows/.github/workflows/pipeline-python-ci-only.yml@main
    with:
      tool: uv
    secrets: inherit
```

## Règles de structure

Vérifiées par `scripts/lint_structure.py` (workflow `internal-lint`) :

- tout fichier de `.github/workflows/` porte un préfixe connu (`ci-`, `version-`, `delivery-`, `deploy-`, `python-`, `ros-`, `zephyr-`, `pipeline-`, `internal-`) ;
- un fichier partagé (tout sauf `internal-*`) ne se déclenche que par `workflow_call` et a sa doc dans `docs/<nom>.md` ;
- un pipeline n'a pas de `steps:` et n'appelle que des workflows de ce dépôt, en chemin local (`./.github/workflows/…`), qui existent ;
- un workflow ne lit jamais l'événement déclencheur (`github.event_name`, `github.ref`…) et n'appelle que des actions.

Les appels internes en chemin local se résolvent dans ce dépôt, au même commit que le pipeline appelé (vérifié le 07/12/2026) : ce qu'un projet exécute est exactement ce qui a été testé ensemble.

## Tests

- `internal-test-ci` : lance `pipeline-ci-only` sur ce dépôt (lint du monorepo).
- `internal-test-python` : lance `pipeline-python-ci-only` sur `python/tests/fixture-uv` et `python/tests/fixture-poetry`.
- `internal-lint` : tests et exécution de `scripts/lint_structure.py`, puis `actionlint`.

En local :

```bash
uv run --with pytest --with 'pyyaml>=6' pytest scripts/ -q
uv run scripts/lint_structure.py
uvx --from actionlint-py actionlint
```

## Limites du pilote

- Périmètre : type `ci-only`, sans thématique et Python. Les autres types et thématiques (Zephyr, ROS, livraison, déploiement) viendront ensuite.
- Pas encore de version : les appelants utilisent `@main`. La version unique (`v1`), release-please, l'environnement `release` et le ruleset de tags viendront avant tout usage hors pilote.
- Dépôt privé : une action composite de ce dépôt n'est utilisable depuis un appelant qu'en la référençant par un tag fixe, ou après un checkout de ce dépôt, que le `GITHUB_TOKEN` de l'appelant n'autorise pas. En attendant le passage en public, la logique commune est recopiée dans les workflows (le lint de `python-ci`).
- `main` n'est pas encore protégée.

## Licence

Usage interne au CATIE.
