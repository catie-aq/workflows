---
titre: Workflow zephyr-board-ci
projet_id: REF-025
projet_name: Workflow zephyr-board-ci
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
| 0.1 | 22/12/2026 | Création | Sébastien Delpeuch |

## Objet

Workflow de la phase `ci`, thématique Zephyr, variante carte : lint (pre-commit), puis Twister sur les tests et les exemples de Zephyr adaptés à chaque carte du dépôt, dans un `west.yml` de test écrit autour d'elle. Il n'est pas appelé directement par les projets, mais par `pipeline-zephyr-ci` avec `kind: board`.

Fichier : `.github/workflows/zephyr-board-ci.yml` · Déclencheur : `workflow_call` · Runner : `sonu-github-arc`

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `working-directory` | string | Dossier du projet Zephyr, relatif à la racine | non | `.` |
| `zephyr-image` | string | Image du conteneur de build (SDK Zephyr et west) ; fixe aussi les versions de Zephyr et du manifeste 6TRON | non | `ghcr.io/catie-aq/zephyr_docker:v4.4.0-202605-ci` |
| `pre-commit-image-tag` | string | Tag de l'image `ghcr.io/catie-aq/pre-commit_docker` | non | `3.14.1` |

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
2. Job `build`, après `lint` (conteneur `zephyr-image`, utilisateur root, sans `--privileged`) :
   1. `actions/checkout@v4` dans `project/`, sans garder le jeton GitHub : le workspace west est le dossier parent du projet ;
   2. l'action [`zephyr/manifest`](../zephyr/manifest/README.md) écrit le `west.yml` de test dans le projet : Zephyr et le manifeste 6TRON aux versions de l'image, avec tous les modules que les tests peuvent demander ; la carte testée est celle du dossier extrait, au commit du run ;
   3. l'action [`zephyr/init`](../zephyr/init/README.md) crée le workspace et récupère les projets, avec `CI_6TRON_ZEPHYR_RO` pour les dépôts privés ;
   4. l'action [`zephyr/board`](../zephyr/board/README.md) trouve les cartes du dépôt et compile les tests de Zephyr adaptés à chacune.

# Dépendances

- `catie-aq/workflows/ci/pre-commit@main`, `catie-aq/workflows/zephyr/manifest@main`, `catie-aq/workflows/zephyr/init@main`, `catie-aq/workflows/zephyr/board@main`.

# Points d'attention

- Les actions de ce dépôt sont référencées sur `@main`, pas au commit du workflow : une PR qui modifie une action n'est testée qu'après sa fusion (REF-002, Résolution des appels et versions).
- Un dépôt de carte qui a déjà son propre `west.yml` n'est pas pris en charge (l'action `zephyr/manifest` échoue).
- Les tests sont compilés, pas exécutés : aucune carte n'est branchée.
- Toutes les cartes du dépôt passent dans un seul job, limité à 180 minutes. La durée dépend des périphériques déclarés : de 6 à 72 minutes par carte avec l'ancien workflow (constaté le 22/12/2026).
- Une carte dont le devicetree utilise une nouveauté d'une version de Zephyr plus récente que celle de l'image par défaut échoue sur toutes ses configurations : passer une image plus récente dans `zephyr-image`. Constaté le 22/12/2026 sur une carte STM32L0 qui demande Zephyr 4.5.0.
- Les versions de Zephyr et du manifeste 6TRON sont déduites de la variable `WORKSPACE_VERSION` de l'image, par convention de nommage (détail dans la fiche de [`zephyr/manifest`](../zephyr/manifest/README.md)).
- `west update` télécharge Zephyr et ses modules à chaque run (sans cache).
- Le job `build` pose `CMAKE_PREFIX_PATH=/opt/toolchains` : l'image enregistre le SDK Zephyr dans le registre CMake de `/root`, que GitHub masque en remplaçant `HOME` par `/github/home` dans un job en conteneur (constaté le 09/12/2026). Une autre image doit fournir le SDK sous `/opt/toolchains`.
