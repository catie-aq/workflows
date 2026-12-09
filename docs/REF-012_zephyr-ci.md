---
titre: CI Zephyr
projet_id: REF-012
projet_name: CI Zephyr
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

Workflow de la phase `ci`, thématique Zephyr : lint (pre-commit), puis build. Le type de projet choisit le build : une application passe par `west build`, un driver (module Zephyr) a ses samples compilés par Twister. Il n'est pas appelé directement par les projets, mais par `pipeline-zephyr-ci-only`.

Fichier : `.github/workflows/zephyr-ci.yml` · Déclencheur : `workflow_call` · Runner : `sonu-github-arc`

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `kind` | string | Type de projet : `application` ou `driver` | oui | |
| `working-directory` | string | Dossier du projet Zephyr, relatif à la racine | non | `.` |
| `zephyr-image` | string | Image du conteneur de build (SDK Zephyr et west) | non | `ghcr.io/catie-aq/zephyr_docker:v4.4.0-202605-ci` |
| `pre-commit-image-tag` | string | Tag de l'image `ghcr.io/catie-aq/pre-commit_docker` | non | `latest` |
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

1. Job `lint` (conteneur `pre-commit_docker`) : `actions/checkout@v4`, puis l'action [`ci/pre-commit`](../ci/pre-commit/README.md) sur tout le dépôt.
2. Job `build`, après `lint` (conteneur `zephyr-image`, utilisateur root, sans `--privileged`) :
   1. contrôle des entrées : `kind` vaut `application` ou `driver`, et `application` est donnée pour ce type ; sinon échec avec un message explicite ;
   2. `actions/checkout@v4` dans `project/`, sans garder le jeton GitHub : le workspace west est le dossier parent du projet ;
   3. `driver` : l'action [`zephyr/manifest`](../zephyr/manifest/README.md) écrit le `west.yml` de test dans le projet ;
   4. l'action [`zephyr/init`](../zephyr/init/README.md) crée le workspace et récupère les projets, avec `CI_6TRON_ZEPHYR_RO` pour les dépôts privés ;
   5. `application` : l'action [`zephyr/build`](../zephyr/build/README.md) ; `driver` : l'action [`zephyr/twister`](../zephyr/twister/README.md) sur `samples-path`, pour chaque carte de `boards`.

# Signature MCUboot

Avec `sysbuild: true`, la clé déclarée dans `<application>/sysbuild.conf` (`SB_CONFIG_BOOT_SIGNATURE_KEY_FILE`) n'est jamais lue dans le dépôt :

- si le projet a un secret `MCUBOOT_SIGNATURE_KEY`, le build signe avec cette clé, écrite dans un fichier temporaire supprimé en fin d'étape ;
- sinon, si `sysbuild.conf` déclare une clé, le build signe avec la clé de développement de MCUboot du type de signature déclaré (`root-ec-p256.pem`, `root-ed25519.pem` ou `root-rsa-2048.pem`).

L'image produite ne sert qu'à vérifier que le firmware se construit et se signe ; elle n'est pas publiée.

# Dépendances

- `catie-aq/workflows/ci/pre-commit@main`, `catie-aq/workflows/zephyr/manifest@main`, `catie-aq/workflows/zephyr/init@main`, `catie-aq/workflows/zephyr/build@main`, `catie-aq/workflows/zephyr/twister@main`.

# Points d'attention

- Les actions de ce dépôt sont référencées sur `@main`, pas au commit du workflow : une PR qui modifie une action n'est testée qu'après sa fusion (REF-002, Résolution des appels et versions).
- `MCUBOOT_SIGNATURE_KEY` est lu à chaque run, PR comprises : le code d'une PR (scripts CMake, Kconfig) peut lire la clé pendant le build. La clé de développement suffit en CI ; la clé de production a sa place dans une livraison sur `main` ou sur un tag. Les secrets ne sont jamais transmis aux PR venant de forks.
- Un driver qui a déjà son propre `west.yml` n'est pas encore pris en charge (l'action `zephyr/manifest` échoue).
- `west update` télécharge Zephyr et ses modules à chaque run (sans cache).
