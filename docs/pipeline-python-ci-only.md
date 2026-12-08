---
titre: Pipeline Python ci-only
---

# Pipeline Python ci-only

Pipeline du type `ci-only`, thématique Python : lint et tests d'un projet Python (uv ou poetry), sans version ni livraison.

Fichier : `.github/workflows/pipeline-python-ci-only.yml` · Déclencheur : `workflow_call`

## Utilisation

Fichier `.github/workflows/pipeline.yml` du projet :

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

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `tool` | string | Gestionnaire du projet : `uv` ou `poetry` | oui | |
| `python-image` | string | Image du conteneur des tests | non | `python:3.12` |
| `working-directory` | string | Dossier du projet Python, relatif à la racine | non | `.` |
| `coverage` | boolean | Échoue sous 80 % de couverture (`pytest-cov` requis dans le projet) | non | `false` |

## Secrets

| Nom | Description | Requis |
| ------------ | ---------------------------------------- | ----- |

Aucun.

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

## Fonctionnement

Appelle `python-ci` en chemin local, avec les mêmes entrées.
