---
titre: Pipeline Zephyr ci
projet_id: REF-011
projet_name: Pipeline Zephyr ci
confidentiel: Public
revision: 0.3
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
| 0.2 | 22/12/2026 | Variantes `board` et `shield` | Sébastien Delpeuch |
| 0.3 | 29/12/2026 | Projets en `@v1` | Sébastien Delpeuch |

## Objet

Pipeline du type `ci`, thématique Zephyr : lint, puis build d'une application, des samples d'un driver, des tests de Zephyr sur une carte ou d'un exemple avec un shield, sans version ni livraison.

Fichier : `.github/workflows/pipeline-zephyr-ci.yml` · Déclencheur : `workflow_call`

# Utilisation

Fichier `.github/workflows/pipeline.yml` d'une application :

```yaml
name: pipeline
on:
  pull_request:
  push:
    branches: [main]
jobs:
  pipeline:
    uses: catie-aq/workflows/.github/workflows/pipeline-zephyr-ci.yml@v1
    with:
      kind: application
      application: app
      board: zest_core_stm32l4a6rg
    secrets: inherit
```

Pour un driver, `kind: driver` suffit si les samples sont dans `samples/` et testés sur `zest_core_stm32l4a6rg`. Pour une carte ou un shield, `kind` suffit toujours : le pipeline trouve les cartes ou les shields dans le dépôt et les teste tous.

```yaml
    with:
      kind: board   # ou shield
    secrets: inherit
```

Un shield dont les composants ont leur pilote dans un autre dépôt peut compiler un exemple qui les utilise :

```yaml
    with:
      kind: shield
      sample: project/samples/demo
      dependencies: zephyr_omron-2smpb-02e
    secrets: inherit
```

`sample` part du workspace west : `zephyr/samples/…` pour un exemple de Zephyr, `project/…` pour un exemple du dépôt du shield (si le projet est à la racine du dépôt), `6tron/dependencies/<dépôt>/…` pour un exemple d'une dépendance.

Un projet qui a plusieurs applications garde sa `matrix` autour de l'appel du pipeline.

Prérequis : un `.pre-commit-config.yaml` à la racine ; pour une application, un `west.yml` qui fixe la version de Zephyr ; pour un driver, un `zephyr/module.yml` et des samples décrits par `sample.yaml` ; pour une carte ou un shield, un `zephyr/module.yml` qui déclare `board_root`.

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `kind` | string | Type de projet : `application`, `driver`, `board` ou `shield` | oui | |
| `working-directory` | string | Dossier du projet Zephyr, relatif à la racine | non | `.` |
| `zephyr-image-tag` | string | Tag de l'image `ghcr.io/catie-aq/zephyr_docker` du conteneur de build (SDK Zephyr et west) ; sauf pour une application, fixe aussi la version de Zephyr | non | `v4.5.0-202611-ci` |
| `application` | string | `application` : dossier de l'application, relatif à `working-directory` ; requis pour ce type | non | `""` |
| `board` | string | `application` : carte cible ; vide pour la carte fixée par l'application | non | `""` |
| `blobs` | string | `application` : module dont les blobs binaires sont récupérés avant le build ; vide pour aucun | non | `""` |
| `sysbuild` | boolean | `application` : `true` pour compiler avec sysbuild (MCUboot, cœur radio) ; `false` laisse le choix au SDK, et le nRF Connect SDK utilise sysbuild sans qu'on le demande | non | `false` |
| `boards` | string | `driver` : cartes, séparées par des virgules | non | `zest_core_stm32l4a6rg` |
| `zephyr-modules` | string | `driver` : modules Zephyr à importer en plus de `cmsis` et `cmsis_6`, séparés par des virgules | non | `hal_stm32` |
| `samples-path` | string | `driver` : dossier des samples, relatif à `working-directory` | non | `samples` |
| `sample` | string | `shield` : exemple à compiler, chemin relatif au workspace west | non | `zephyr/samples/basic/blinky` |
| `dependencies` | string | `shield` : autres dépôts `catie-aq` nécessaires à la compilation, noms séparés par des virgules, pris sur `main` ; vide pour aucun | non | `""` |

# Secrets

| Nom | Description | Requis |
| ------------ | ---------------------------------------- | ----- |
| `CI_6TRON_ZEPHYR_RO` | Jeton en lecture seule des dépôts privés `catie-aq` du manifeste west ; secret d'organisation | non |
| `MCUBOOT_SIGNATURE_KEY` | `application` : clé de signature MCUboot (PEM), secret du projet ; à défaut, clé de développement de MCUboot | non |

Les projets transmettent les deux par `secrets: inherit`, sans les nommer.

# Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

# Fonctionnement

![Schéma du pipeline Zephyr ci](img/pipeline-zephyr-ci.png)

Aiguille sur `kind`, avec un job par variante, appelé en chemin local :

| `kind` | Workflow appelé | Entrées transmises |
| ------------ | -------------------- | ---------------------------------------- |
| `application` | [`zephyr-application-ci`](REF-012_zephyr-application-ci.md) | `working-directory`, `zephyr-image-tag`, `application`, `board`, `blobs`, `sysbuild` |
| `driver` | [`zephyr-driver-ci`](REF-013_zephyr-driver-ci.md) | `working-directory`, `zephyr-image-tag`, `boards`, `zephyr-modules`, `samples-path` |
| `board` | [`zephyr-board-ci`](REF-025_zephyr-board-ci.md) | `working-directory`, `zephyr-image-tag` |
| `shield` | [`zephyr-shield-ci`](REF-026_zephyr-shield-ci.md) | `working-directory`, `zephyr-image-tag`, `sample`, `dependencies` |
| autre valeur | [`ci-reject`](REF-014_ci-reject.md) | message d'erreur : le run échoue |

Les jobs des autres variantes apparaissent « skipped » dans le run. Les secrets passent par `secrets: inherit`. Pas de `concurrency`, comme les autres pipelines `ci`.

Signature MCUboot des applications : voir REF-012.
