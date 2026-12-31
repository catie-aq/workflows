---
titre: Workflow zephyr-application-ci
projet_id: REF-012
projet_name: Workflow zephyr-application-ci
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

Workflow de la phase `ci`, thématique Zephyr, variante application : lint (pre-commit), puis `west build` d'une application qui a son propre `west.yml`. Il n'est pas appelé directement par les projets, mais par `pipeline-zephyr-ci` avec `kind: application`, et par [`pipeline-zephyr-artifact-release`](REF-027_pipeline-zephyr-artifact-release.md), qui ne lui passe pas de clé de signature.

Fichier : `.github/workflows/zephyr-application-ci.yml` · Déclencheur : `workflow_call` · Runner : `sonu-github-arc`

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `working-directory` | string | Dossier du projet Zephyr, relatif à la racine | non | `.` |
| `zephyr-image-tag` | string | Tag de l'image `ghcr.io/catie-aq/zephyr_docker` du conteneur de build (SDK Zephyr et west) | non | `v4.5.0-202611-ci` |
| `pre-commit-image-tag` | string | Tag de l'image `ghcr.io/catie-aq/pre-commit_docker` | non | `3.14.1` |
| `application` | string | Dossier de l'application, relatif à `working-directory` | oui | |
| `board` | string | Carte cible ; vide pour la carte fixée par l'application | non | `""` |
| `blobs` | string | Module dont les blobs binaires sont récupérés avant le build ; vide pour aucun | non | `""` |
| `sysbuild` | boolean | `true` pour compiler avec sysbuild (MCUboot, cœur radio) ; `false` laisse le choix au SDK, et le nRF Connect SDK utilise sysbuild sans qu'on le demande | non | `false` |

# Secrets

| Nom | Description | Requis |
| ------------ | ---------------------------------------- | ----- |
| `CI_6TRON_ZEPHYR_RO` | Jeton en lecture seule des dépôts privés `catie-aq` du manifeste west ; secret d'organisation | non |
| `MCUBOOT_SIGNATURE_KEY` | Clé de signature MCUboot (PEM), secret du projet ; à défaut, clé de développement de MCUboot | non |

Les projets transmettent les deux par `secrets: inherit`, sans les nommer.

# Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

# Fonctionnement

1. Job `lint` (conteneur `pre-commit_docker`) : `actions/checkout@v4`, puis l'action [`ci/pre-commit`](../ci/pre-commit/README.md) sur tout le dépôt.
2. Job `build`, après `lint` (conteneur `zephyr_docker`, utilisateur root, sans `--privileged`) :
   1. échec avec un message explicite si `application` est vide ;
   2. `actions/checkout@v4` dans `project/`, sans garder le jeton GitHub : le workspace west est le dossier parent du projet ;
   3. l'action [`zephyr/init`](../zephyr/init/README.md) crée le workspace à partir du `west.yml` du projet, qui fixe la version de Zephyr, avec `CI_6TRON_ZEPHYR_RO` pour les dépôts privés ;
   4. l'action [`zephyr/build`](../zephyr/build/README.md) compile l'application.

# Signature MCUboot

Une application est compilée avec sysbuild (MCUboot compris) si le projet pose `sysbuild: true`, ou si son SDK le fait sans qu'on le demande : c'est le cas du nRF Connect SDK. Sinon, elle est compilée seule, même avec un `sysbuild.conf`, et une notice du run le signale. C'est le comportement de l'ancien `zephyr_workflows`, où le projet passait `--sysbuild`. La clé déclarée dans `<application>/sysbuild.conf` (`SB_CONFIG_BOOT_SIGNATURE_KEY_FILE`) n'est jamais lue dans le dépôt :

- si le projet a un secret `MCUBOOT_SIGNATURE_KEY`, le build signe avec cette clé, écrite dans un fichier temporaire supprimé en fin d'étape ;
- sinon, si `sysbuild.conf` déclare une clé, le build signe avec la clé de développement de MCUboot du type de signature déclaré (`root-ec-p256.pem`, `root-ed25519.pem` ou `root-rsa-2048.pem`).

L'image produite ne sert qu'à vérifier que le firmware se construit et se signe ; elle n'est pas publiée.

# Dépendances

- `$/ci/pre-commit`, `$/zephyr/init`, `$/zephyr/build`.

# Points d'attention

- `MCUBOOT_SIGNATURE_KEY` est lu à chaque run, PR comprises : le code d'une PR (scripts CMake, Kconfig) peut lire la clé pendant le build. La clé de développement suffit en CI ; la clé de production a sa place dans une livraison sur `main` ou sur un tag. Les secrets ne sont jamais transmis aux PR venant de forks.
- `west update` télécharge Zephyr et ses modules à chaque run (sans cache).
- Le job `build` pose `CMAKE_PREFIX_PATH=/opt/toolchains` : l'image enregistre le SDK Zephyr dans le registre CMake de `/root`, que GitHub masque en remplaçant `HOME` par `/github/home` dans un job en conteneur (constaté le 09/12/2026). Une autre image doit fournir le SDK sous `/opt/toolchains`.
