---
titre: Pipeline Python ci
projet_id: REF-004
projet_name: Pipeline Python ci
confidentiel: Public
revision: 0.4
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
| 0.4 | 29/12/2026 | Appels des actions au commit du workflow, projets en `@v1` | Sébastien Delpeuch |

## Objet

Pipeline du type `ci`, thématique Python : lint et tests d'un projet Python (uv ou poetry), sans version ni livraison.

Fichier : `.github/workflows/pipeline-python-ci.yml` · Déclencheur : `workflow_call`

# Utilisation

Fichier `.github/workflows/pipeline.yml` du projet :

```yaml
name: pipeline
on:
  pull_request:
jobs:
  pipeline:
    uses: catie-aq/workflows/.github/workflows/pipeline-python-ci.yml@v1
    with:
      tool: uv
    secrets: inherit
```

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `tool` | string | Gestionnaire du projet : `uv` ou `poetry` | oui | |
| `python-image` | string | Image du conteneur des tests | non | `python:3.12` |
| `working-directory` | string | Dossier du projet Python, relatif à la racine | non | `.` |
| `coverage` | boolean | Échoue sous 80 % de couverture (`pytest-cov` requis dans le projet) | non | `false` |

# Secrets

| Nom | Description | Requis |
| ------------ | ---------------------------------------- | ----- |

Aucun.

# Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

# Fonctionnement

![Schéma du pipeline Python ci](img/pipeline-python-ci.png)

Appelle `python-ci` en chemin local, avec les mêmes entrées.
