---
titre: Pipeline Zephyr ci-only
projet_id: REF-011
projet_name: Pipeline Zephyr ci-only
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
| 0.1 | 09/12/2026 | Création (pilote Zephyr ci-only) | Sébastien Delpeuch |

## Objet

Pipeline du type `ci-only`, thématique Zephyr : lint et build d'une application (`west build`) ou des samples d'un driver (Twister), sans version ni livraison.

Fichier : `.github/workflows/pipeline-zephyr-ci-only.yml` · Déclencheur : `workflow_call`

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
    uses: catie-aq/workflows/.github/workflows/pipeline-zephyr-ci-only.yml@main
    with:
      kind: application
      application: app
      board: zest_core_stm32l4a6rg
      sysbuild: true
    secrets: inherit
```

Pour un driver, `kind: driver` suffit si les samples sont dans `samples/` et testés sur `zest_core_stm32l4a6rg`. Un projet qui a plusieurs applications garde sa `matrix` autour de l'appel du pipeline.

Prérequis : un `.pre-commit-config.yaml` à la racine ; pour une application, un `west.yml` qui fixe la version de Zephyr ; pour un driver, un `zephyr/module.yml` et des samples décrits par `sample.yaml`.

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `kind` | string | Type de projet : `application` ou `driver` | oui | |
| `working-directory` | string | Dossier du projet Zephyr, relatif à la racine | non | `.` |
| `zephyr-image` | string | Image du conteneur de build (SDK Zephyr et west) | non | `ghcr.io/catie-aq/zephyr_docker:v4.4.0-202605-ci` |
| `application` | string | `application` : dossier de l'application, relatif à `working-directory` ; requis pour ce type | non | `""` |
| `board` | string | `application` : carte cible ; vide pour la carte fixée par l'application | non | `""` |
| `sysbuild` | boolean | `application` : compile avec sysbuild (MCUboot) | non | `false` |
| `blobs` | string | `application` : module dont les blobs binaires sont récupérés avant le build ; vide pour aucun | non | `""` |
| `boards` | string | `driver` : cartes, séparées par des virgules | non | `zest_core_stm32l4a6rg` |
| `zephyr-modules` | string | `driver` : modules Zephyr à importer en plus de `cmsis` et `cmsis_6`, séparés par des virgules | non | `hal_stm32` |
| `zephyr-revision` | string | `driver` : version de Zephyr, à changer avec `zephyr-image` | non | `v4.4.0` |
| `sixtron-revision` | string | `driver` : révision de `catie-aq/zephyr_6tron-manifest`, qui fixe les cartes et le connecteur 6TRON | non | `v4.4.0+202605` |
| `samples-path` | string | `driver` : dossier des samples, relatif à `working-directory` | non | `samples` |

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

Appelle `zephyr-ci` en chemin local, avec les mêmes entrées, et lui transmet les secrets par `secrets: inherit`. Pas de `concurrency`, comme les autres pipelines `ci-only`.

# Signature MCUboot

Avec `sysbuild: true`, la clé déclarée dans `<application>/sysbuild.conf` (`SB_CONFIG_BOOT_SIGNATURE_KEY_FILE`) n'est jamais lue dans le dépôt :

- si le projet a un secret `MCUBOOT_SIGNATURE_KEY`, le build signe avec cette clé, écrite dans un fichier temporaire supprimé en fin d'étape ;
- sinon, si `sysbuild.conf` déclare une clé, le build signe avec la clé de développement de MCUboot du type de signature déclaré (`root-ec-p256.pem`, `root-ed25519.pem` ou `root-rsa-2048.pem`).

L'image produite ne sert qu'à vérifier que le firmware se construit et se signe ; elle n'est pas publiée.
