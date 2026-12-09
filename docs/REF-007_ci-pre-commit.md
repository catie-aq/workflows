---
titre: CI pre-commit
---

# CI pre-commit

Workflow de la phase `ci`, sans thématique : lance les hooks pre-commit du dépôt appelant. Il n'est pas appelé directement par les projets, mais par le pipeline `pipeline-ci-only`.

Fichier : `.github/workflows/ci-pre-commit.yml` · Déclencheur : `workflow_call` · Runner : `sonu-github-arc`

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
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

Job `pre-commit` (runner `sonu-github-arc`, conteneur `ghcr.io/catie-aq/pre-commit_docker`) :

1. `actions/checkout@v4` du dépôt appelant.
2. Action [`ci/pre-commit`](../ci/pre-commit/README.md) : échec explicite si `.pre-commit-config.yaml` manque, puis `pre-commit run --all-files --show-diff-on-failure`.

## Dépendances

- `catie-aq/workflows/ci/pre-commit@main`.
