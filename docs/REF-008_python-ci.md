---
titre: CI Python
projet_id: REF-008
projet_name: CI Python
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
| 0.2 | 09/12/2026 | Renvoi vers REF-002 au lieu d'une section disparue du README | Sébastien Delpeuch |
| 0.3 | 16/12/2026 | Entrée `locked` | Sébastien Delpeuch |
| 0.4 | 17/12/2026 | Image pre-commit fixée à 3.14.1 par défaut | Sébastien Delpeuch |
| 0.5 | 29/12/2026 | Appels des actions au commit du workflow, projets en `@v1` | Sébastien Delpeuch |

## Objet

Workflow de la phase `ci`, thématique Python : lint (pre-commit), puis tests (pytest) avec uv ou poetry. Il n'est pas appelé directement par les projets, mais par les pipelines Python.

Fichier : `.github/workflows/python-ci.yml` · Déclencheur : `workflow_call` · Runner : `sonu-github-arc`

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `tool` | string | Gestionnaire du projet : `uv` ou `poetry` | oui | |
| `python-image` | string | Image du conteneur des tests | non | `python:3.12` |
| `working-directory` | string | Dossier du projet Python, relatif à la racine | non | `.` |
| `coverage` | boolean | Échoue sous 80 % de couverture (`pytest-cov` requis dans le projet) | non | `false` |
| `locked` | boolean | Avec uv, échoue si `uv.lock` est périmé au lieu de le mettre à jour ; sans effet avec poetry | non | `false` |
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

1. Job `lint` (conteneur `pre-commit_docker`) : `actions/checkout@v4`, puis l'action [`ci/pre-commit`](../ci/pre-commit/README.md) sur tout le dépôt.
2. Job `test`, après `lint` (conteneur `python-image`) : `actions/checkout@v4`, puis les actions [`python/setup`](../python/setup/README.md) (avec `locked`) et [`python/test`](../python/test/README.md) dans `working-directory`.

# Dépendances

- `$/ci/pre-commit`, `$/python/setup`, `$/python/test`.

# Points d'attention

- Les dépendances privées (dépôts git `catie-aq`) ne sont pas encore prises en charge.
