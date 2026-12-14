---
titre: Adopter un pipeline dans un projet
projet_id: GU-001
projet_name: Adopter un pipeline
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
| 0.1 | 09/12/2026 | Création (pilote du monorepo) | Sébastien Delpeuch |
| 0.2 | 09/12/2026 | Fiches des pipelines en REF-003 à REF-006 | Sébastien Delpeuch |
| 0.3 | 09/12/2026 | Pipeline Zephyr ci-only | Sébastien Delpeuch |
| 0.4 | 14/12/2026 | Type `ci-only` renommé `ci` | Sébastien Delpeuch |

## Objet

Ce guide s'adresse au développeur d'un projet `catie-aq` qui veut sa CI, et le cas échéant sa livraison et son déploiement, sans écrire ses propres workflows. À la fin, le projet a un seul fichier, `.github/workflows/pipeline.yml`, qui appelle un pipeline de ce dépôt.

Le guide ne détaille pas toutes les entrées : elles sont dans la fiche de chaque pipeline (REF-003 à REF-006). Pour comprendre comment un pipeline est construit, lire REF-002.

> Pilote : les pipelines sont en statut Pilote (REF-001). Ils s'appellent en `@main`, sans version, et une modification du dépôt s'applique aussitôt aux projets. Ne les adopter qu'en accord avec les mainteneurs du dépôt.

# Choisir son pipeline

| Mon projet est… | Pipeline |
| ---------------------------------------- | -------------------- |
| un projet Python (uv ou poetry), sans livraison | `pipeline-python-ci` |
| un service Python en conteneur, déployé avec Helm à chaque commit de `main` | `pipeline-python-service-trunk` |
| un service en conteneur d'une autre technologie, déployé avec Helm à chaque commit de `main` | `pipeline-service-trunk` |
| une application ou un driver Zephyr, sans livraison | `pipeline-zephyr-ci` (REF-011) |
| autre chose (doc, scripts, configuration, dépôt de recherche) | `pipeline-ci` |

Les shields et cartes Zephyr, ROS, les paquets publiés et les services versionnés n'ont pas encore de pipeline : garder les workflows actuels pour l'instant. REF-001 tient la liste à jour.

# Poser le fichier du projet

Un seul fichier, `.github/workflows/pipeline.yml`. Il déclare les événements, les permissions, et appelle le pipeline avec `secrets: inherit`.

Projet Python sans livraison :

```yaml
name: pipeline
on:
  pull_request:
jobs:
  pipeline:
    uses: catie-aq/workflows/.github/workflows/pipeline-python-ci.yml@main
    with:
      tool: uv
    secrets: inherit
```

Service Python déployé avec Helm :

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
    uses: catie-aq/workflows/.github/workflows/pipeline-python-service-trunk.yml@main
    with:
      tool: uv
      release: mon-service
      namespace: mon-namespace
      environment: production
    secrets: inherit
```

Le pipeline lit l'événement et décide seul de ce qui tourne : le projet n'a ni condition `if:` ni bloc `concurrency` à écrire. Les anciens fichiers de CI du projet (pre-commit, tests, livraison) sont supprimés dans la même pull request.

# Prérequis

| Pour | Le projet doit avoir |
| -------------------- | ---------------------------------------- |
| Tous les pipelines | un `.pre-commit-config.yaml` à la racine, qui passe sur tout le dépôt |
| Pipelines Python | un `pyproject.toml` géré par uv (`uv.lock`) ou poetry (`poetry.lock`), avec pytest dans les dépendances de développement ; `pytest-cov` si l'entrée `coverage` est activée |
| `service-trunk` | un Dockerfile (racine par défaut, entrées `context` et `file` sinon) ; un chart Helm (`helm/` par défaut) qui lit l'image dans `image.repository` et `image.tag` ; l'accès au secret d'organisation `KUBECONFIG` |
| Pipeline Zephyr | application : un `west.yml` qui fixe la version de Zephyr, la clé de signature jamais dans le dépôt (secret `MCUBOOT_SIGNATURE_KEY` facultatif) ; driver : un `zephyr/module.yml` et des samples décrits par `sample.yaml` ; l'accès au secret d'organisation `CI_6TRON_ZEPHYR_RO` si le manifeste a des dépôts privés |
| Images privées | un secret de tirage du registre dans le namespace de déploiement, référencé par `imagePullSecrets` dans le chart |

# Ce qui se passe

| Événement | Pipeline `ci` | Pipeline `service-trunk` |
| -------------------- | -------------------- | ---------------------------------------- |
| Pull request | CI | CI, puis construction de l'image sans poussée |
| Nouveau commit sur la pull request | le run précédent est annulé | le run précédent est annulé |
| Push sur `main` | (non déclenché par l'exemple) | CI, image poussée avec le tag `sha-<commit>`, déploiement de ce tag |
| Lancement manuel sur `main` | | comme un push : redéploie le commit courant |
| Plusieurs push rapprochés sur `main` | | les commits passent dans l'ordre ; un commit encore en attente quand un plus récent arrive est sauté, et c'est le plus récent qui est déployé |

Une CI rouge sur `main` bloque la livraison et le déploiement.

# Quand ça échoue

| Job en échec | Où regarder | Cause fréquente |
| -------------------- | ---------------------------------------- | ---------------------------------------- |
| `ci / lint` ou `ci / pre-commit` | diff affiché par pre-commit | fichier non formaté, fin de ligne, hook mis à jour ; lancer `pre-commit run --all-files` en local |
| `ci / test` | sortie de pytest | test rouge, pytest absent des dépendances de développement, `tool` ne correspond pas au lockfile |
| `delivery / docker` | sortie de la construction | Dockerfile cassé ; `denied` à la poussée : `packages: write` manque dans le fichier du projet |
| `deploy / deploy` | étape Diagnose du job et résumé du run | `ImagePullBackOff` (dépôt d'image, tag, secret de tirage), pod qui plante au démarrage, délai dépassé |

En cas d'échec du déploiement, le workflow relève l'état de la release (pods non prêts, événements, logs si le projet est privé) puis revient tout seul à la dernière révision réussie. Le service reste sur l'ancienne version.

Si le run a été annulé à la main pendant le déploiement, la release peut rester en `pending-upgrade` : les déploiements suivants échouent tant que quelqu'un n'a pas lancé `helm rollback <release> -n <namespace>`.

Message « Empty kubeconfig » : le secret d'organisation `KUBECONFIG` n'est pas accessible au projet ; demander l'accès à un administrateur de l'organisation.
