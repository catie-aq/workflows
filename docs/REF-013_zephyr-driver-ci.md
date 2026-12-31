---
titre: Workflow zephyr-driver-ci
projet_id: REF-013
projet_name: Workflow zephyr-driver-ci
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

Workflow de la phase `ci`, thématique Zephyr, variante driver : lint (pre-commit), puis Twister sur les samples d'un module Zephyr, dans un `west.yml` de test écrit autour de lui. Il n'est pas appelé directement par les projets, mais par `pipeline-zephyr-ci` avec `kind: driver`.

Fichier : `.github/workflows/zephyr-driver-ci.yml` · Déclencheur : `workflow_call` · Runner : `sonu-github-arc`

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `working-directory` | string | Dossier du projet Zephyr, relatif à la racine | non | `.` |
| `zephyr-image-tag` | string | Tag de l'image `ghcr.io/catie-aq/zephyr_docker` du conteneur de build (SDK Zephyr et west) ; fixe aussi la version de Zephyr | non | `v4.5.0-202611-ci` |
| `pre-commit-image-tag` | string | Tag de l'image `ghcr.io/catie-aq/pre-commit_docker` | non | `3.14.1` |
| `boards` | string | Cartes, séparées par des virgules | non | `zest_core_stm32l4a6rg` |
| `zephyr-modules` | string | Modules Zephyr à importer en plus de `cmsis` et `cmsis_6`, séparés par des virgules | non | `hal_stm32` |
| `samples-path` | string | Dossier des samples, relatif à `working-directory` | non | `samples` |

# Secrets

| Nom | Description | Requis |
| ------------ | ---------------------------------------- | ----- |
| `CI_6TRON_ZEPHYR_RO` | Jeton en lecture seule des dépôts privés `catie-aq` du manifeste west ; secret d'organisation | non |

Les projets le transmettent par `secrets: inherit`, sans le nommer.

# Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

# Fonctionnement

1. Job `lint` (conteneur `pre-commit_docker`) : `actions/checkout@v4`, puis l'action [`ci/pre-commit`](../ci/pre-commit/README.md) sur tout le dépôt.
2. Job `build`, après `lint` (conteneur `zephyr_docker`, utilisateur root, sans `--privileged`) :
   1. `actions/checkout@v4` dans `project/`, sans garder le jeton GitHub : le workspace west est le dossier parent du projet ;
   2. l'action [`zephyr/manifest`](../zephyr/manifest/README.md) écrit le `west.yml` de test dans le projet : Zephyr à la version de l'image avec les modules demandés, les cartes de `boards` et le connecteur 6TRON sur `main` ; le module testé est le dossier extrait, au commit du run ;
   3. l'action [`zephyr/init`](../zephyr/init/README.md) crée le workspace et récupère les projets, avec `CI_6TRON_ZEPHYR_RO` pour les dépôts privés ;
   4. l'action [`zephyr/twister`](../zephyr/twister/README.md) compile les samples de `samples-path` pour chaque carte de `boards`.

# Dépendances

- `$/ci/pre-commit`, `$/zephyr/manifest`, `$/zephyr/init`, `$/zephyr/twister`.

# Points d'attention

- Un driver qui a déjà son propre `west.yml` n'est pas encore pris en charge (l'action `zephyr/manifest` échoue).
- `zephyr-image-tag` fixe aussi la version de Zephyr : le workflow la déduit de la variable `WORKSPACE_VERSION` de l'image, par convention de nommage (détail dans la fiche de [`zephyr/manifest`](../zephyr/manifest/README.md)). Pour tester avec une autre version, passer le tag de son image.
- Les cartes et le connecteur 6TRON sont pris sur le `main` de leur dépôt : un commit qui les casse fait échouer la CI du driver, même sans changement dans son dépôt.
- Avec une image plus ancienne, le `main` de la carte peut ne plus compiler. Constaté le 31/12/2026 : `zest_core_stm32l4a6rg` utilise un nœud du devicetree ajouté dans Zephyr 4.5.0, absent de la 4.4.0.
- `west update` télécharge Zephyr et ses modules à chaque run (sans cache).
- Le job `build` pose `CMAKE_PREFIX_PATH=/opt/toolchains` : l'image enregistre le SDK Zephyr dans le registre CMake de `/root`, que GitHub masque en remplaçant `HOME` par `/github/home` dans un job en conteneur (constaté le 09/12/2026). Une autre image doit fournir le SDK sous `/opt/toolchains`.
- Les mainteneurs de `zephyr_docker` n'ont pas confirmé la convention de nommage de `WORKSPACE_VERSION`. Constaté le 30/12/2026 : les tags `v4.4.0+202605` et `v4.5.0+202611` existent dans `6tron_zephyr-workspace`.
