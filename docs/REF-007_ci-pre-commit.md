---
titre: CI pre-commit
projet_id: REF-007
projet_name: CI pre-commit
confidentiel: Public
revision: 0.6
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
| 0.2 | 14/12/2026 | Type `ci-only` renommé `ci` | Sébastien Delpeuch |
| 0.3 | 17/12/2026 | Image pre-commit fixée à 3.14.1 par défaut | Sébastien Delpeuch |
| 0.4 | 17/12/2026 | Pipelines appelants à jour | Sébastien Delpeuch |
| 0.5 | 22/12/2026 | Version de l'image suivie par Renovate | Sébastien Delpeuch |
| 0.6 | 29/12/2026 | Appels des actions au commit du workflow, projets en `@v1` | Sébastien Delpeuch |

## Objet

Workflow de la phase `ci`, sans thématique : lance les hooks pre-commit du dépôt appelant. Il n'est pas appelé directement par les projets, mais par les pipelines `pipeline-ci`, `pipeline-service-trunk` et `pipeline-docker-artifact-trunk`.

Fichier : `.github/workflows/ci-pre-commit.yml` · Déclencheur : `workflow_call` · Runner : `sonu-github-arc`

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

Job `pre-commit` (runner `sonu-github-arc`, conteneur `ghcr.io/catie-aq/pre-commit_docker`) :

1. `actions/checkout@v4` du dépôt appelant.
2. Action [`ci/pre-commit`](../ci/pre-commit/README.md) : échec explicite si `.pre-commit-config.yaml` manque, puis `pre-commit run --all-files --show-diff-on-failure`.

# Dépendances

- `$/ci/pre-commit`.

# Points d'attention

- La version de l'image est fixée à `3.14.1` pour qu'une mauvaise image publiée sous `latest` ne casse pas la CI de tous les projets à la fois.
- Une nouvelle version est proposée par Renovate dans sa pull request mensuelle, à fusionner à la main (MO-001).
