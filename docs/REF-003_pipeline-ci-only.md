---
titre: Pipeline ci-only
projet_id: REF-003
projet_name: Pipeline ci-only
confidentiel: Public
revision: 0.2
authors:
  - nom: Sébastien Delpeuch
    email: s.delpeuch@catie.fr
date: Décembre 2026
---

# Contexte

## Historique des versions

| Version | Date | Motif | Auteur |
| -------- | ---------------- | ------------------------------------------- | -------------------- |
| 0.1 | 09/12/2026 | Création | Sébastien Delpeuch |
| 0.2 | 11/12/2026 | Schéma du pipeline en tête de Fonctionnement | Sébastien Delpeuch |

## Objet

Pipeline du type `ci-only`, sans thématique : lint seul, pour un dépôt qui n'a pas de CI de thématique (scripts, doc, configuration).

Fichier : `.github/workflows/pipeline-ci-only.yml` · Déclencheur : `workflow_call`

# Utilisation

Fichier `.github/workflows/pipeline.yml` du projet :

```yaml
name: pipeline
on:
  pull_request:
jobs:
  pipeline:
    uses: catie-aq/workflows/.github/workflows/pipeline-ci-only.yml@main
    secrets: inherit
```

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `pre-commit-image-tag` | string | Tag de l'image `ghcr.io/catie-aq/pre-commit_docker` | non | `latest` |

# Secrets

| Nom | Description | Requis |
| ------------ | ---------------------------------------- | ----- |

Aucun.

# Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

# Fonctionnement

![Schéma du pipeline ci-only](img/pipeline-ci-only.png)

Appelle `ci-pre-commit` en chemin local.
