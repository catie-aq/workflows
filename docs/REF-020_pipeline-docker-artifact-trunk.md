---
titre: Pipeline docker-artifact-trunk
projet_id: REF-020
projet_name: Pipeline docker-artifact-trunk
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
| 0.1 | 17/12/2026 | Création | Sébastien Delpeuch |
| 0.2 | 29/12/2026 | Projets en `@v1` | Sébastien Delpeuch |

## Objet

Pipeline du type `artifact-trunk` pour un dépôt dont le produit est une image Docker utilisée par d'autres projets, et qui ne la déploie pas lui-même. Chaque push sur la branche par défaut publie une image `sha-<commit>`. Si le projet fournit un fichier de test, l'image est démarrée avant d'être publiée, et une image qui ne démarre pas n'est pas publiée.

Fichier : `.github/workflows/pipeline-docker-artifact-trunk.yml` · Déclencheur : `workflow_call`

# Utilisation

Fichier `.github/workflows/pipeline.yml` du projet :

```yaml
name: pipeline
on:
  pull_request:
  push:
    branches: [main]
  workflow_dispatch:
permissions:
  contents: read
  packages: write
jobs:
  pipeline:
    uses: catie-aq/workflows/.github/workflows/pipeline-docker-artifact-trunk.yml@v1
    with:
      test-file: compose.test.yml
```

Fichier `compose.test.yml`, à la racine du projet :

```yaml
services:
  app:
    image: ${IMAGE}
    healthcheck:
      test: ["CMD", "wget", "-q", "-O", "/dev/null", "http://127.0.0.1:8080"]
      interval: 1s
      retries: 10
```

Le pipeline remplace `${IMAGE}` par l'image qu'il vient de construire. Le `healthcheck` interroge le produit, ici une page servie sur le port 8080. Sans la ligne `test-file`, l'image est construite et publiée sans être démarrée.

Le pas-à-pas est dans [GU-001](GU-001_adopter-un-pipeline.md), « Publier une image sans la déployer » : écrire le fichier de test, publier deux images, utiliser l'image dans un autre projet.

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `context` | string | Contexte de construction Docker, relatif à la racine | non | `.` |
| `file` | string | Chemin du Dockerfile ; vide pour `<context>/Dockerfile` | non | `""` |
| `target` | string | Étape d'un Dockerfile multi-étapes ; ajoutée en suffixe `-<target>` au tag | non | `""` |
| `test-file` | string | Fichier Compose qui démarre l'image (`${IMAGE}`) avec un `healthcheck`, testée avant d'être publiée ; vide pour ne pas tester | non | `""` |
| `pre-commit-image-tag` | string | Tag de l'image `ghcr.io/catie-aq/pre-commit_docker` | non | `3.14.1` |

# Secrets

| Nom | Description | Requis |
| ------------ | ---------------------------------------- | ----- |

Aucun. L'image est poussée avec le `GITHUB_TOKEN` du run. Le pipeline ne transmet aucun secret à ses workflows, et le projet n'a pas de ligne `secrets:` à écrire.

# Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

# Fonctionnement

![Schéma du pipeline docker-artifact-trunk](img/pipeline-docker-artifact-trunk.png)

| Job | Appelle | Quand |
| ------------ | -------------------- | ---------------------------------------- |
| `ci` | [`ci-pre-commit`](REF-007_ci-pre-commit.md) | toujours |
| `delivery` | [`delivery-docker`](REF-009_delivery-docker.md) | après `ci` ; pousse l'image seulement sur la branche par défaut |

| Événement | Ce qui se passe |
| ------------------------------ | ------------------------------------------------------------ |
| Pull request | pre-commit, puis image construite, et démarrée si `test-file` est renseigné ; rien n'est publié |
| Push ou lancement manuel sur la branche par défaut | la même chose, puis image poussée sur `ghcr.io/<dépôt>` avec le tag `sha-<commit>` |
| Autre branche ou autre événement | comme une pull request |

Concurrence :

- sur une pull request, un nouveau commit annule le run précédent ;
- ailleurs, les runs sont indépendants : deux fusions rapprochées donnent deux images. Les pipelines `service-trunk` sautent un commit en attente quand un plus récent arrive, car seul le dernier est déployé. Ici, un autre projet peut avoir fixé l'image du commit sauté ;
- le groupe contient `target` : un projet qui appelle le pipeline deux fois, avec deux `target`, ne s'annule pas lui-même.

# Points d'attention

- Un push de plusieurs commits lance un seul run : seul le dernier commit a son image. C'est le cas d'une fusion par rebase.
- Un lancement manuel ou un run relancé sur la branche par défaut reconstruit l'image et remplace celle du tag `sha-<commit>`. Le code est le même, mais l'image de base a pu changer entre-temps.
- Deux appels dans le même fichier ont deux `target` différents. Avec le même, ils s'annuleraient sur une pull request et publieraient sous le même tag.
- Le seul tag est `sha-<commit>`, suivi de `-<target>` s'il y en a un. Il n'y a ni `latest`, ni tag de branche, ni version numérotée. Pour publier des versions, utiliser [`pipeline-docker-artifact-release`](REF-030_pipeline-docker-artifact-release.md).
- Le test de démarrage ne vérifie que ce que le `healthcheck` interroge. Ses limites sont dans [`delivery-docker`](REF-009_delivery-docker.md).
