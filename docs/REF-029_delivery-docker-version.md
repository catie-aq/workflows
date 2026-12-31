---
titre: Version d'une image Docker
projet_id: REF-029
projet_name: Version d'une image Docker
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
| 0.1 | 31/12/2026 | Création | Sébastien Delpeuch |

## Objet

Workflow de la phase `delivery`, sans thématique : ajoute le tag de version `X.Y.Z` à une image déjà poussée sur GHCR sous `sha-<commit>`, sans la reconstruire. Une version déjà publiée n'est jamais remplacée.

Il est appelé par le job `number` de [`pipeline-docker-artifact-release`](REF-030_pipeline-docker-artifact-release.md), après la pose du tag git. Un pipeline libre (REF-002) peut l'appeler après sa propre livraison.

Fichier : `.github/workflows/delivery-docker-version.yml` · Déclencheur : `workflow_call` · Runner : `sonu-github-arc`

# Utilisation

```yaml
jobs:
  docker-version:
    permissions:
      contents: read
      packages: write
    uses: catie-aq/workflows/.github/workflows/delivery-docker-version.yml@v1
    with:
      image: ghcr.io/<propriétaire>/<dépôt>
      source-tag: sha-${{ github.sha }}
      version: "1.4.0"
      commit: ${{ github.sha }}
```

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `image` | string | Nom de l'image sans tag, par exemple `ghcr.io/<propriétaire>/<dépôt>` | oui | |
| `source-tag` | string | Tag déjà poussé, `sha-<commit>` | oui | |
| `version` | string | Version à ajouter comme tag, `X.Y.Z` | oui | |
| `commit` | string | Commit dont l'image a été construite, comparé à son label de révision | oui | |

# Secrets

| Nom | Description | Requis |
| ------------ | ---------------------------------------- | ----- |

Aucun.

# Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

# Fonctionnement

Job `docker-version` (runner `sonu-github-arc`, sans conteneur, permissions `contents: read` et `packages: write`, 10 minutes au plus). Le dépôt n'est pas récupéré.

1. connexion à GHCR avec le jeton du job (`docker/login-action@v3`) ;
2. installation de buildx (`docker/setup-buildx-action@v4`) ;
3. [`delivery/docker-tag`](../delivery/docker-tag/README.md) : ajoute `<image>:<version>` à `<image>:<source-tag>`, avec la même empreinte. Si la version existe déjà pour le même commit, le job réussit sans rien changer ; pour un autre commit, il échoue.

# Dépendances

- `$/delivery/docker-tag`.
- `docker/login-action@v3` et `docker/setup-buildx-action@v4`.

# Points d'attention

- L'image `<image>:<source-tag>` doit déjà être sur GHCR : ce workflow ne construit rien.
- Le workflow n'a pas de groupe `concurrency`. `docker-tag` lit la version puis la pose : deux runs qui posent en même temps la même version pour deux commits différents ne sont pas départagés. C'est à l'appelant de les faire passer l'un après l'autre. `pipeline-docker-artifact-release` le fait : sur la branche par défaut, un seul run tourne à la fois.
- Sur GHCR, supprimer un tag supprime l'image avec tous ses tags : supprimer `X.Y.Z` supprime aussi `sha-<commit>`.

# Tests

`internal.yml`, section docker, à tout événement sauf le run hebdomadaire, quand la section docker est concernée (lancement manuel sur une branche compris) : `docker-version` appelle ce workflow avec la version `0.0.<numéro du run>`, puis `docker-version-check` vérifie que la version a l'empreinte du tag `sha-`, qu'un second ajout réussit et qu'un autre commit est refusé avec son message. Les tags d'essai restent sur GHCR, puisque les supprimer supprimerait l'image.

Relancer tous les jobs reconstruit l'image `sha-` alors que la version garde la première. Après la première tentative, si les empreintes diffèrent, le job numérote à nouveau le tag `sha-` sous `0.<tentative>.<numéro du run>` et exige que ce tag ait son empreinte. À la première tentative, une différence fait échouer le job.
