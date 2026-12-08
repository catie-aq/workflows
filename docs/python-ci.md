---
titre: CI Python
---

# CI Python

Workflow de la phase `ci`, thématique Python : lint (pre-commit), puis tests (pytest) avec uv ou poetry. Il n'est pas appelé directement par les projets, mais par les pipelines Python.

Fichier : `.github/workflows/python-ci.yml` · Déclencheur : `workflow_call` · Runner : `sonu-github-arc`

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `tool` | string | Gestionnaire du projet : `uv` ou `poetry` | oui | |
| `python-image` | string | Image du conteneur des tests | non | `python:3.12` |
| `working-directory` | string | Dossier du projet Python, relatif à la racine | non | `.` |
| `coverage` | boolean | Échoue sous 80 % de couverture (`pytest-cov` requis dans le projet) | non | `false` |
| `pre-commit-image-tag` | string | Tag de l'image `ghcr.io/catie-aq/pre-commit_docker` | non | `latest` |

## Secrets

| Nom | Description | Requis |
| ------------ | ---------------------------------------- | ----- |

Aucun.

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

## Fonctionnement

1. Job `lint` (conteneur `pre-commit_docker`) : mêmes étapes que `ci-pre-commit`, sur tout le dépôt.
2. Job `test`, après `lint` (conteneur `python-image`, dans `working-directory`) : contrôle de `tool`, checkout, `pip install` du gestionnaire, `uv sync` ou `poetry install`, puis `pytest`.

## Points d'attention

- Le job `lint` recopie les étapes de `ci-pre-commit` : une action composite partagée n'est pas utilisable depuis un dépôt appelant tant que ce dépôt est privé (voir le README).
- Les dépendances privées (dépôts git `catie-aq`) ne sont pas encore prises en charge.
