# workflows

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

## Actions

| Action | Rôle | Utilisée par |
| -------------------- | ---------------------------------------- | -------------------- |
| [`ci/pre-commit`](ci/pre-commit/README.md) | hooks pre-commit sur tout le dépôt | `ci-pre-commit`, `python-ci` |
| [`python/setup`](python/setup/README.md) | installe uv ou poetry et les dépendances | `python-ci` |
| [`python/test`](python/test/README.md) | lance pytest, seuil de couverture optionnel | `python-ci` |

## Utiliser un pipeline

Un seul fichier dans le projet, `.github/workflows/pipeline.yml` : il déclare les déclencheurs du type et appelle le pipeline. Exemple pour un projet Python géré avec uv :

```yaml
name: pipeline
on:
  pull_request:
jobs:
  pipeline:
    uses: catie-aq/workflows/.github/workflows/pipeline-python-ci-only.yml@main
    with:
      tool: uv
    secrets: inherit
```

## Règles de structure

Vérifiées par `scripts/lint_structure.py` (workflow `internal-lint`) :

- tout fichier de `.github/workflows/` porte un préfixe connu (`ci-`, `version-`, `delivery-`, `deploy-`, `python-`, `ros-`, `zephyr-`, `pipeline-`, `internal-`) ;
- un fichier partagé (tout sauf `internal-*`) ne se déclenche que par `workflow_call` et a sa doc dans `docs/<nom>.md` ;
- un pipeline n'a pas de `steps:` et n'appelle que des workflows de ce dépôt, en chemin local (`./.github/workflows/…`), qui existent ;
- un workflow ne lit jamais l'événement déclencheur (`github.event_name`, `github.ref`…) et n'appelle que des actions ;
- une action vit dans `<domaine>/<action>/`, avec un domaine connu, est composite, a son `README.md`, ne lit jamais l'événement et donne un `shell` à chaque étape `run` ;
- une action de ce dépôt est appelée en `catie-aq/workflows/<domaine>/<action>@main` et existe ; jamais en `./<domaine>/<action>`, qui se résoudrait dans le dépôt appelant.

Les appels internes en chemin local se résolvent dans ce dépôt, au même commit que le pipeline appelé (vérifié le 07/12/2026) : ce qu'un projet exécute est exactement ce qui a été testé ensemble.

## Tests

- `internal-test-ci` : lance `pipeline-ci-only` sur ce dépôt (lint du monorepo).
- `internal-test-python` : lance `pipeline-python-ci-only` sur les projets de test `python/fixtures/fixture-uv` et `python/fixtures/fixture-poetry`.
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
- Dépôt privé : le `GITHUB_TOKEN` d'un appelant ne peut pas extraire ce dépôt, donc un workflow ne peut pas utiliser ses actions au même commit que lui (`./<domaine>/<action>`). En attendant le passage en public, les actions sont appelées en `catie-aq/workflows/<domaine>/<action>@main`. Conséquence : une PR qui modifie une action est testée avec la version de `main`, pas la sienne ; la modification n'est vérifiée qu'après fusion.
- `main` n'est pas encore protégée.

## Licence

Usage interne au CATIE.
