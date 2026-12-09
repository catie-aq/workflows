---
titre: Livraison d'image Docker
projet_id: REF-009
projet_name: Livraison d'image Docker
confidentiel: Public
revision: 0.1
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

## Objet

Workflow de la phase `delivery`, sans thématique : construit l'image Docker du dépôt appelant et, si on le lui demande, la pousse sur GHCR avec le tag immuable `sha-<commit>`. Il n'est pas appelé directement par les projets, mais par les pipelines `service-trunk`.

Fichier : `.github/workflows/delivery-docker.yml` · Déclencheur : `workflow_call` · Runner : `sonu-github-arc`

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `context` | string | Contexte de construction, relatif à la racine | non | `.` |
| `file` | string | Chemin du Dockerfile ; vide pour `<context>/Dockerfile` | non | `""` |
| `target` | string | Étape d'un Dockerfile multi-étapes ; ajoutée en suffixe `-<target>` au tag | non | `""` |
| `push` | boolean | Pousse l'image sur GHCR (l'appelant doit accorder `packages: write`) | non | `false` |

# Secrets

| Nom | Description | Requis |
| ------------ | ---------------------------------------- | ----- |

Aucun.

# Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |
| `image` | Nom de l'image, `ghcr.io/<propriétaire>/<dépôt>` en minuscules |
| `image-tag` | Tag de l'image, `sha-<commit>` ou `sha-<commit>-<target>` |

# Fonctionnement

Job `docker` (runner `sonu-github-arc`, sans conteneur, permissions `contents: read` et `packages: write`) :

1. `actions/checkout@v4` du dépôt appelant.
2. Action [`delivery/docker-build`](../delivery/docker-build/README.md) : nom et tag de l'image, connexion à GHCR si `push`, construction avec buildx, poussée si `push`.

# Dépendances

- `catie-aq/workflows/delivery/docker-build@main`.

# Points d'attention

- Un seul tag, `sha-<commit>` : pas de tag de branche, de PR ni `latest`, contrairement à `docker-ghcr.yml` de `generic_workflows`. Le déploiement désigne toujours un build précis.
- Pas de sous-modules privés ni d'arguments de construction pour l'instant (`PAT`, `build_args`, `build_secrets` de `docker-ghcr.yml`).
