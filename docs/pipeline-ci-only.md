---
titre: Pipeline ci-only
---

# Pipeline ci-only

Pipeline du type `ci-only`, sans thématique : lint seul, pour un dépôt qui n'a pas de CI de thématique (scripts, doc, configuration).

Fichier : `.github/workflows/pipeline-ci-only.yml` · Déclencheur : `workflow_call`

## Utilisation

Fichier `.github/workflows/pipeline.yml` du projet :

```yaml
name: pipeline
on:
  pull_request:
jobs:
  pipeline:
    uses: catie-aq/sonu_workflows/.github/workflows/pipeline-ci-only.yml@main
    secrets: inherit
```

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

Appelle `ci-pre-commit` en chemin local.
