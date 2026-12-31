---
titre: Pipeline Zephyr artifact-release
projet_id: REF-027
projet_name: Pipeline Zephyr artifact-release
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
| 0.2 | 29/12/2026 | Labels lus quand le dépôt n'a pas de tag ; projets en `@v1` | Sébastien Delpeuch |

## Objet

Pipeline du type `artifact-release`, thématique Zephyr : publie le firmware d'une application sous un numéro de version. Une version sort quand l'équipe fusionne la PR de release, tenue à jour par [tagpr](https://github.com/Songmu/tagpr). Le numéro vient des labels des PR fusionnées. Il est le même dans le fichier `VERSION` de l'application, dans le tag, dans la release GitHub et dans le firmware.

Fichier : `.github/workflows/pipeline-zephyr-artifact-release.yml` · Déclencheur : `workflow_call`

# Utilisation

Fichier `.github/workflows/pipeline.yml` du projet :

```yaml
name: pipeline
on:
  pull_request:
    types: [opened, synchronize, reopened, labeled, unlabeled]
  push:
    branches: [main]
  workflow_dispatch:
permissions:
  contents: read
  pull-requests: write
jobs:
  pipeline:
    uses: catie-aq/workflows/.github/workflows/pipeline-zephyr-artifact-release.yml@v1
    with:
      application: app
      board: zest_core_stm32h753zi
    secrets: inherit
```

`branches` contient la branche par défaut du dépôt. `pull-requests: write` sert à poser les labels des PR ; sans lui, GitHub refuse de démarrer le run. Les réglages à faire une fois (App, secrets, fichier `VERSION`) et l'usage au quotidien sont dans [GU-001](GU-001_adopter-un-pipeline.md).

Le dossier de l'application doit contenir un fichier `VERSION`, sous la forme exacte de Zephyr :

```
VERSION_MAJOR = 1
VERSION_MINOR = 2
PATCHLEVEL = 3
VERSION_TWEAK = 0
EXTRAVERSION =
```

Les espaces autour du `=` et la ligne `VERSION_TWEAK` sont nécessaires : le CMake de Zephyr refuse `VERSION_MAJOR=1`, et un fichier sans `VERSION_TWEAK`. Sans fichier `VERSION`, le run de la branche par défaut s'arrête ; [`pipeline-zephyr-ci`](REF-011_pipeline-zephyr-ci.md) ne le demande pas.

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ---------------------- | ------- | ------------------------------------ | ----- | ------------ |
| `application` | string | Dossier de l'application, relatif à `working-directory` | oui | |
| `board` | string | Carte cible ; vide pour la carte fixée par l'application | non | `""` |
| `blobs` | string | Module dont les blobs binaires sont récupérés avant le build ; vide pour aucun | non | `""` |
| `sysbuild` | boolean | `true` pour compiler avec sysbuild (MCUboot, cœur radio) ; `false` laisse le choix au SDK, et le nRF Connect SDK utilise sysbuild sans qu'on le demande | non | `false` |
| `zephyr-image-tag` | string | Tag de l'image `ghcr.io/catie-aq/zephyr_docker` du conteneur de build (SDK Zephyr et west) | non | `v4.5.0-202611-ci` |
| `working-directory` | string | Dossier du projet Zephyr, relatif à la racine | non | `.` |
| `pre-commit-image-tag` | string | Tag de l'image `ghcr.io/catie-aq/pre-commit_docker` | non | `3.14.1` |

# Secrets

| Nom | Description | Requis |
| ------------ | ---------------------------------------- | ----- |
| `CI_6TRON_ZEPHYR_RO` | Jeton en lecture seule des dépôts privés `catie-aq` du manifeste west ; secret d'organisation | non |
| `MCUBOOT_SIGNATURE_KEY` | Clé de signature MCUboot (PEM) des releases, secret du projet ; requise si l'application signe avec MCUboot | non |
| `SONU_PR_BOT_PRIVATE_KEY` | Clé privée de l'App SONU PR Bot, secret d'organisation, pour la phase version sur la branche par défaut | non |

Le projet écrit `secrets: inherit`. Le pipeline transmet ensuite à chaque job les seuls secrets qu'il lit, par leur nom.

La clé de signature n'est lue que par le job `delivery`. Le job `ci` reçoit le seul `CI_6TRON_ZEPHYR_RO` : dans ce pipeline, le code d'une PR ne se construit pas avec la clé de production. Cela n'empêche pas une personne qui peut pousser une branche de lire le secret (Points d'attention). Les jobs `version` et `publish` reçoivent le seul `SONU_PR_BOT_PRIVATE_KEY`.

# Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

# Fonctionnement

![Schéma du pipeline Zephyr artifact-release](img/pipeline-zephyr-artifact-release.png)

| Job | Appelle | Quand |
| ------------ | ------------------------------ | ------------------------------ |
| `ci` | [`zephyr-application-ci`](REF-012_zephyr-application-ci.md) | toujours |
| `version` | [`version-plan`](REF-016_version-plan.md), `tool: zephyr` | sur une PR et sur la branche par défaut ; en parallèle de `ci` |
| `delivery` | [`delivery-zephyr`](REF-028_delivery-zephyr.md) | après `ci` et `version`, s'il y a une release |
| `publish` | [`version-publish`](REF-017_version-publish.md), `tool: zephyr` | après `delivery`, s'il y a une release |

| Événement | Ce qui se passe |
| ------------------------------ | ------------------------------------------------------------ |
| PR | lint, build avec la clé de développement, label `patch` posé s'il n'y a pas de niveau |
| Push sur la branche par défaut | lint, build, labels manquants créés, PR de release ouverte ou mise à jour |
| Fusion de la PR de release | lint, build, build de release avec la clé de production, puis tag `vX.Y.Z` et release GitHub |
| Lancement manuel sur la branche par défaut | comme un push du dernier commit |
| Autre branche | lint et build |

## Numéros

La prochaine version est le plus haut tag `vX.Y.Z`, monté selon le label le plus fort des PR fusionnées depuis : `major`, `minor`, sinon `patch`. Sans aucun tag `vX.Y.Z`, la première version est `v0.0.1`, `v0.1.0` avec un label `minor` ou `v1.0.0` avec `major`. Les labels lus sont alors ceux de tout l'historique du dépôt : une ancienne PR `major` suffit pour proposer `v1.0.0`. Le numéro déjà écrit dans `VERSION` n'est pas repris, contrairement à un paquet Python. Il n'y a pas de pré-version, et le label `prerelease` est ignoré.

La PR de release écrit le numéro dans `VERSION`. Un numéro se corrige toujours par un label, jamais en modifiant `VERSION` :

- hors de la PR de release, le script réécrit le fichier, et la modification est perdue ;
- sur la PR de release, tagpr garde la modification, `VERSION` ne correspond plus au tag, et la livraison refuse la release.

## Fichiers publiés

| Fichier | Contenu |
| ---------------------------------------- | ---------------------------------------- |
| `<image>_v1.2.3.hex` et `.bin` | image non signée |
| `<image>_v1.2.3.signed.hex` et `.bin` | image signée, à la place de la version non signée |
| `merged_<carte>_v1.2.3.hex` | toutes les images en un fichier, si le projet le demande (`SB_CONFIG_MERGED_HEX_FILES`) |

Les images sont l'application et, avec sysbuild, MCUboot et le cœur radio. Le nommage est fait par l'action [`zephyr/collect`](../zephyr/collect/README.md). La release est publiée directement, sans brouillon.

## Concurrence

| Runs | Groupe | Comportement |
| ------------------ | -------------------------------------------- | ------------------------------------ |
| Sur une branche | `<dépôt>-artifact-release-<branche>` | un run entier à la fois, tous les autres attendent (`queue: max`) |
| Sur une PR | un groupe par run | les runs ne s'attendent pas |
| Job `ci` sur une PR | par workflow appelant et PR | un nouveau run annule la CI du précédent |

La raison est celle de [REF-018](REF-018_pipeline-python-artifact-release.md) : un run lancé pendant qu'une release se construit ne verrait pas encore son tag.

# Cas limites

- Tests ou build en échec sur la release : ni tag ni release. Après une panne passagère, relancer les jobs en échec. Pour un défaut du code, fusionner un correctif : la PR de release se rouvre.
- Label `tagpr:minor` ou `tagpr:major` ajouté ou retiré sur la PR de release, puis fusion avant qu'elle soit mise à jour : le tag prévu ne correspond plus à `VERSION`, et la livraison s'arrête. Seuls ces deux labels provoquent cet arrêt.
  - Pour garder l'ancien numéro : remettre ces labels comme avant sur la PR de release, puis relancer tous les jobs (« Re-run all jobs »). « Re-run failed jobs » réutilise la version déjà calculée, et la livraison échoue de nouveau.
  - Pour un autre numéro : corriger au besoin les labels `minor` et `major` des PR fusionnées depuis la dernière version, puis fusionner une PR. La nouvelle PR de release suit le plus fort de ces labels ; les labels `tagpr:` de l'ancienne ne sont pas repris.
- Label d'une PR ordinaire changé juste avant sa fusion : la mise à jour suivante de la PR de release le prend en compte. Changé pendant la fusion de la PR de release, il ne modifie pas le numéro de cette release.
- Application à la racine du dépôt (`application: .`, `working-directory` par défaut) construite sans sysbuild : les fichiers prennent le nom du dossier de checkout, par exemple `project_v1.2.3.hex`.
- Secret `MCUBOOT_SIGNATURE_KEY` absent d'une application qui signe avec MCUboot : la livraison s'arrête, sans rien publier de signé avec la clé de développement, qui est publique.
- MCUboot activé ailleurs que dans `<application>/sysbuild.conf` (`prj.conf`, carte) : si une image n'est pas signée avec la clé du projet, la livraison s'arrête après la compilation et nomme l'image.
- Run de release relancé : les fichiers manquants sont ajoutés, ceux déjà publiés ne sont pas remplacés. Utiliser « Re-run failed jobs », dans les 7 jours où l'artefact est gardé. Tout relancer reconstruit le firmware : si une partie des fichiers est déjà publiée, la release mélange ceux de deux constructions. Deux cas demandent quand même de relancer tous les jobs : le label `tagpr:`, plus haut, et l'artefact expiré, ci-dessous.
- Artefact expiré ou absent : le job `publish` s'arrête avant de poser le tag. Relancer tous les jobs, après avoir supprimé de la release les fichiers qu'un run précédent y aurait déjà mis.
- Aucun fichier `.hex` ni `.bin` pour une image : la livraison échoue.

# Tests

`internal.yml` n'appelle pas ce pipeline : il poserait des tags et ouvrirait des PR dans ce dépôt. La chaîne complète se teste sur un dépôt d'essai séparé (MO-001). `internal.yml` teste `delivery-zephyr` sur l'application simple de `zephyr/fixtures/application`, et les actions de la branche sur l'application signée, avec une clé créée pendant le run.

Constaté le 22/12/2026, hors GitHub Actions, avec les scripts des actions et des jobs de `internal.yml` lancés dans l'image `zephyr_docker:v4.4.0-202605-ci`, sur les projets de test :

| Essai | Résultat |
| -------------------------------------------------- | ---------------------------------------- |
| Application signée, clé créée pour l'essai, `VERSION` à 1.2.3 | quatre fichiers, `imgtool verify` réussi, image en `1.2.3+0` |
| Application sans MCUboot | un `.hex` et un `.bin` |
| Même application signée sans clé | refusée |
| Version `v1.3.0` avec `VERSION` en 1.2.3 | refusée |

Constaté les 22 et 29/12/2026, sur un dépôt d'essai privé qui appelle ce pipeline, avec une application signée par MCUboot et une clé créée pour l'essai :

| Essai | Résultat |
| -------------------------------------------------- | ---------------------------------------- |
| PR sans label ni fichier `VERSION` | CI verte, `patch` posé, rien de publié |
| Cette PR fusionnée | run de la branche par défaut en échec, le message montre le fichier `VERSION` à créer ; pas de tag |
| PR `minor` qui ajoute `VERSION`, dans un dépôt sans tag `vX.Y.Z` | `v1.0.0` proposée, à cause d'une ancienne PR `major` du dépôt |
| PR de release fusionnée | tag et release `v1.0.0` publiés avec quatre fichiers, image signée en `1.0.0+0` |
| Run de cette release relancé en entier | run vert, fichiers publiés inchangés |
| `VERSION` modifié à la main dans une PR ordinaire | numéro réécrit par la PR de release |
| `tagpr:minor` ajouté au moment de fusionner la PR de release | livraison refusée, pas de tag ; label retiré et tous les jobs relancés, `v1.0.1` publiée |
| MCUboot activé dans `prj.conf`, sans `sysbuild.conf` | livraison refusée après la compilation, l'image est nommée ; pas de tag |
| Secret `MCUBOOT_SIGNATURE_KEY` absent | livraison refusée, pas de tag ; secret créé et jobs en échec relancés, `v1.0.2` publiée |
| `VERSION` passé à 1.0.9 sur la PR de release `v1.0.4` | livraison refusée, pas de tag ; correctif fusionné, nouvelle PR de release avec le bon numéro, `v1.0.4` publiée |

Les essais s'arrêtent aux fichiers publiés : aucun n'a été installé sur une carte. Les fichiers d'un cœur radio et les fichiers fusionnés sont couverts par les tests unitaires de `zephyr/collect`.

# À faire à la migration d'un projet

- Installer l'App SONU PR Bot sur le dépôt et partager avec lui sa variable et son secret.
- Créer le secret `MCUBOOT_SIGNATURE_KEY`, au moment du passage à ce pipeline et pas avant, avec la clé que le projet utilise aujourd'hui pour signer.
- Ajouter le fichier `VERSION` s'il manque. S'il est en retard sur le dernier tag, la première PR de release le remet à jour.
- Si le projet passait `--sysbuild` à l'ancien workflow, ou s'il a un cœur radio, poser `sysbuild: true` : sans cette entrée, MCUboot et le cœur radio ne sont pas construits. Le nRF Connect SDK n'en a pas besoin.
- Installer le premier firmware publié sur une carte qui a déjà le MCUboot du projet, avant de le livrer : l'image doit être acceptée et démarrer.
- Publier ou supprimer les brouillons de release restants : tagpr part du dernier tag, même si sa release est un brouillon.

# Dépendances

- Workflows de ce dépôt : `zephyr-application-ci`, `version-plan`, `delivery-zephyr`, `version-publish`.
- Actions tierces qui reçoivent le jeton de l'App : `Songmu/tagpr` et `softprops/action-gh-release`, figées par SHA (REF-017).

# Points d'attention

- `sysbuild` vaut pour la CI et pour la livraison : les deux compilent les mêmes images.
- Une application qui n'active MCUboot que dans `sysbuild.conf` est publiée sans MCUboot si `sysbuild: true` manque, sauf avec le nRF Connect SDK. Le run le signale par une notice.
- La clé du projet n'est transmise qu'à une application qui a un `sysbuild.conf` : c'est là que MCUboot s'active. Le contrôle porte sur la configuration de chaque image construite (action [`zephyr/build`](../zephyr/build/README.md)).
- Une personne qui peut pousser une branche dans le dépôt peut y modifier le fichier de workflow et lire les secrets du dépôt, clé de production comprise. Ne créer `MCUBOOT_SIGNATURE_KEY` qu'au moment de passer à ce pipeline.
- La CI construit avec la clé de développement. Une clé de production qui ne convient pas au type de signature déclaré ne se voit qu'à la release.
- Le code fusionné sur la branche par défaut (CMake, Kconfig) tourne à côté de la clé de production pendant la livraison. Il se relit avant la fusion.
- Une application par dépôt : le tag, le numéro et le nom de l'artefact ne permettent pas d'en publier plusieurs. Un dépôt n'appelle qu'un seul pipeline `artifact-release`, Python, Zephyr ou Docker : avec deux, tagpr prendrait la PR de release de l'un pour celle de l'autre.
- Seuls les fichiers `.hex` et `.bin` sont publiés (ni `.elf`, ni `.uf2`).
- Après une release qui n'a pas pu être construite, la PR de release suivante a une section en double dans `CHANGELOG.md`. La retirer à la main, juste avant de fusionner.
- Les modes `plan` et `apply` de tagpr sont expérimentaux, et les limites du calcul des numéros sont les mêmes que pour Python (REF-018, Points d'attention).
