---
titre: CI pre-commit
projet_id: REF-007
projet_name: CI pre-commit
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
| 0.2 | 14/12/2026 | Type `ci-only` renommé `ci` | Sébastien Delpeuch |

## Objet

Workflow de la phase `ci`, sans thématique : lance les hooks pre-commit du dépôt appelant. Il n'est pas appelé directement par les projets, mais par le pipeline `pipeline-ci`.

Fichier : `.github/workflows/ci-pre-commit.yml` · Déclencheur : `workflow_call` · Runner : `sonu-github-arc`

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

Job `pre-commit` (runner `sonu-github-arc`, conteneur `ghcr.io/catie-aq/pre-commit_docker`) :

1. `actions/checkout@v4` du dépôt appelant.
2. Action [`ci/pre-commit`](../ci/pre-commit/README.md) : échec explicite si `.pre-commit-config.yaml` manque, puis `pre-commit run --all-files --show-diff-on-failure`.

# Dépendances

- `catie-aq/workflows/ci/pre-commit@main`.
