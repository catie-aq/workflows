---
titre: Workflow zephyr-shield-ci
projet_id: REF-026
projet_name: Workflow zephyr-shield-ci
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
| 0.1 | 22/12/2026 | Création | Sébastien Delpeuch |
| 0.2 | 29/12/2026 | Variantes `_alt` laissées de côté | Sébastien Delpeuch |

## Objet

Workflow de la phase `ci`, thématique Zephyr, variante shield : lint (pre-commit), puis compilation d'un exemple (`blinky` par défaut) avec chaque shield du dépôt, sauf les variantes `_alt`, dans un `west.yml` de test écrit autour de lui. Il n'est pas appelé directement par les projets, mais par `pipeline-zephyr-ci` avec `kind: shield`.

Fichier : `.github/workflows/zephyr-shield-ci.yml` · Déclencheur : `workflow_call` · Runner : `sonu-github-arc`

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `working-directory` | string | Dossier du projet Zephyr, relatif à la racine | non | `.` |
| `zephyr-image` | string | Image du conteneur de build (SDK Zephyr et west) ; fixe aussi la version du manifeste 6TRON, et celle de Zephyr sans `zephyr-revision` | non | `ghcr.io/catie-aq/zephyr_docker:v4.5.0-202611-ci` |
| `zephyr-revision` | string | Révision de Zephyr (tag ou branche) ; vide pour celle de l'image | non | `""` |
| `pre-commit-image-tag` | string | Tag de l'image `ghcr.io/catie-aq/pre-commit_docker` | non | `3.14.1` |
| `sample` | string | Exemple à compiler, chemin relatif au workspace west | non | `zephyr/samples/basic/blinky` |
| `dependencies` | string | Autres dépôts `catie-aq` nécessaires à la compilation, noms séparés par des virgules, pris sur `main` ; vide pour aucun | non | `""` |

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
   2. l'action [`zephyr/manifest`](../zephyr/manifest/README.md) écrit le `west.yml` de test dans le projet : Zephyr et le manifeste 6TRON aux versions de l'image (ou Zephyr à `zephyr-revision`), avec la carte `zest_core_stm32l4a6rg` et les dépôts de `dependencies` ; le shield testé est celui du dossier extrait, au commit du run ;
   3. l'action [`zephyr/init`](../zephyr/init/README.md) crée le workspace et récupère les projets, avec `CI_6TRON_ZEPHYR_RO` pour les dépôts privés ;
   4. l'action [`zephyr/shield`](../zephyr/shield/README.md) trouve les shields du dépôt, sauf les variantes `_alt`, et compile `sample` avec chacun, sur `zest_core_stm32l4a6rg`.

# Dépendances

- `$/ci/pre-commit`, `$/zephyr/manifest`, `$/zephyr/init`, `$/zephyr/shield`.

# Points d'attention

- Un dépôt de shield qui a déjà son propre `west.yml` n'est pas pris en charge (l'action `zephyr/manifest` échoue).
- Les variantes `_alt` ne sont pas compilées : leurs broches sont choisies par chaque projet (voir la fiche de l'action).
- Avec `blinky`, seul le devicetree du shield est vérifié : cet exemple n'utilise pas ses composants. Un autre `sample` les compile, si les pilotes sont dans Zephyr ou dans un dépôt de `dependencies`. Un exemple qui demande d'autres modules que `cmsis`, `cmsis_6` et `hal_stm32` ne compile pas.
- `sample` et `dependencies` valent pour tous les shields du dépôt.
- `dependencies` suit `main` : un changement dans l'un de ces dépôts peut faire échouer la CI du shield.
- `zephyr-revision` ne change que Zephyr : le SDK et les outils restent ceux de `zephyr-image`, et les cartes 6TRON celles du manifeste de cette image. Pour une autre version mineure de Zephyr, prendre plutôt l'image de cette version si elle existe.
- Sans `zephyr-revision`, les versions de Zephyr et du manifeste 6TRON sont déduites de la variable `WORKSPACE_VERSION` de l'image, par convention de nommage (détail dans la fiche de [`zephyr/manifest`](../zephyr/manifest/README.md)).
- `west update` télécharge Zephyr et ses modules à chaque run (sans cache).
- Le job `build` pose `CMAKE_PREFIX_PATH=/opt/toolchains` : l'image enregistre le SDK Zephyr dans le registre CMake de `/root`, que GitHub masque en remplaçant `HOME` par `/github/home` dans un job en conteneur (constaté le 09/12/2026). Une autre image doit fournir le SDK sous `/opt/toolchains`.
