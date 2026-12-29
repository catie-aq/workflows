---
titre: Pipeline ci
projet_id: REF-003
projet_name: Pipeline ci
confidentiel: Public
revision: 0.5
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
| 0.3 | 14/12/2026 | Type `ci-only` renommé `ci` | Sébastien Delpeuch |
| 0.4 | 17/12/2026 | Image pre-commit fixée à 3.14.1 par défaut | Sébastien Delpeuch |
| 0.5 | 29/12/2026 | Appels des actions au commit du workflow, projets en `@v1` | Sébastien Delpeuch |

## Objet

Pipeline du type `ci`, sans thématique : lint seul, pour un dépôt qui n'a pas de CI de thématique (scripts, doc, configuration).

Fichier : `.github/workflows/pipeline-ci.yml` · Déclencheur : `workflow_call`

# Utilisation

Fichier `.github/workflows/pipeline.yml` du projet :

```yaml
name: pipeline
on:
  pull_request:
jobs:
  pipeline:
    uses: catie-aq/workflows/.github/workflows/pipeline-ci.yml@v1
    secrets: inherit
```

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `pre-commit-image-tag` | string | Tag de l'image `ghcr.io/catie-aq/pre-commit_docker` | non | `3.14.1` |

# Secrets

| Nom | Description | Requis |
| ------------ | ---------------------------------------- | ----- |

Aucun.

# Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

# Fonctionnement

![Schéma du pipeline ci](img/pipeline-ci.png)

Appelle `ci-pre-commit` en chemin local.
