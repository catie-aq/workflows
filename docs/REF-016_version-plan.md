---
titre: Numéro de version
projet_id: REF-016
projet_name: Numéro de version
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
| 0.1 | 16/12/2026 | Création | Sébastien Delpeuch |
| 0.2 | 22/12/2026 | Renommé `version-plan` ; applications Zephyr (`tool: zephyr`), release refusée si `VERSION` est modifié à la main sur la PR de release | Sébastien Delpeuch |

## Objet

Workflow de la phase `version`, pour un projet Python, une application Zephyr ou une image Docker : dit quelle version le run doit construire. Sur une PR, il pose le label `patch` s'il n'y a pas de label de niveau, et donne une pré-version d'un projet Python si le label `prerelease` est posé. Sur la branche par défaut, il crée les labels qui manquent et tient à jour la PR de release avec [tagpr](https://github.com/Songmu/tagpr), ou donne la version à publier quand le commit est la fusion de cette PR. Il ne pose aucun tag et ne publie rien : [`version-publish`](REF-017_version-publish.md) le fait après la construction.

Il est appelé par [`pipeline-python-artifact-release`](REF-018_pipeline-python-artifact-release.md), par [`pipeline-zephyr-artifact-release`](REF-027_pipeline-zephyr-artifact-release.md) avec `tool: zephyr` et par [`pipeline-docker-artifact-release`](REF-030_pipeline-docker-artifact-release.md) avec `tool: docker`. Un pipeline libre (REF-002) peut l'appeler autour de sa propre livraison.

Fichier : `.github/workflows/version-plan.yml` · Déclencheur : `workflow_call` · Runner : `sonu-github-arc`

# Utilisation

```yaml
permissions:
  contents: read
  pull-requests: write
jobs:
  version:
    uses: catie-aq/workflows/.github/workflows/version-plan.yml@v1
    with:
      mode: ${{ github.event_name == 'pull_request' && 'pull-request' || 'main' }}
      tool: uv
      commit: ${{ github.event.pull_request.head.sha || github.sha }}
      pull-request: ${{ github.event.pull_request.number || 0 }}
      default-branch: ${{ github.event.repository.default_branch }}
    secrets: inherit
```

L'appelant accorde `contents: read` et `pull-requests: write` ; sinon, GitHub refuse de démarrer le run. Les labels d'une PR s'écrivent avec le jeton du workflow. Les autres écritures passent par le jeton de l'App SONU PR Bot, installée sur le dépôt, avec la variable `SONU_PR_BOT_CLIENT_ID` et le secret `SONU_PR_BOT_PRIVATE_KEY` partagés avec lui (GU-001).

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `mode` | string | `pull-request` (labels, pré-version) ou `main` (création des labels, PR de release, release) | oui | |
| `tool` | string | Gestionnaire du projet Python, `uv` ou `poetry`, `zephyr` pour une application Zephyr, ou `docker` pour une image Docker | oui | |
| `working-directory` | string | Dossier du projet Python ou de l'application Zephyr, relatif à la racine ; `.` pour une image Docker | non | `.` |
| `commit` | string | Commit du run ; sur une PR, le commit de tête et pas le commit de fusion | oui | |
| `pull-request` | number | Numéro de la PR, pour le mode `pull-request` | non | `0` |
| `default-branch` | string | Branche par défaut du dépôt | oui | |

# Secrets

| Nom | Description | Requis |
| ------------ | ---------------------------------------- | ----- |
| `SONU_PR_BOT_PRIVATE_KEY` | Clé privée de l'App SONU PR Bot (secret d'organisation, transmis par `secrets: inherit`) ; nécessaire au mode `main`, qui échoue avec un message si elle manque | non |

# Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |
| `kind` | `release`, `prerelease` (Python seul), ou vide s'il n'y a rien à publier |
| `version` | Version à construire et à publier (`X.Y.Z`, ou `vX.Y.Z` avec `zephyr`), vide s'il n'y a rien à publier |
| `plan` | Plan de release de tagpr, à donner à `version-publish` ; vide sans release |

# Fonctionnement

Un seul des deux jobs tourne, selon `mode`. Les deux utilisent le runner `sonu-github-arc`, le conteneur `python:3.12` et la permission `contents: read`.

## Job labels, mode pull-request

Délai de 10 minutes. Le job n'a besoin d'aucun secret.

1. `actions/checkout@v4` au commit `commit`, avec tout l'historique et les tags (`fetch-depth: 0`), sans conserver les identifiants.
2. Action [`version/prerelease`](../version/prerelease/README.md), mode `check`, avec le jeton du workflow : lit les labels de la PR par l'API, pose `patch` si aucun niveau n'est là, et ne garde que le plus fort s'il y en a plusieurs. La PR de release n'est pas modifiée. Avec `prerelease`, donne la pré-version `X.Y.Z.devN`. Avec `tool: zephyr` ou `docker`, `prereleases` est à `false` : le label `prerelease` n'est pas pris en compte et la sortie reste vide.

## Job release, mode main

Délai de 15 minutes.

1. Échec si la clé de l'App est vide, avec un message qui dit de partager le secret et de passer `secrets: inherit`.
2. `actions/create-github-app-token@v3` crée un jeton limité au dépôt appelant : `contents` et `pull-requests` en écriture, `issues` en lecture (tagpr lit les labels des PR par l'API des issues ; `pull-requests` suffit pour créer les labels). S'il échoue, une étape dit de vérifier l'installation de l'App et le partage de la variable.
3. `actions/checkout@v4` au commit `commit`, avec tout l'historique, sans conserver les identifiants.
4. Action `version/prerelease`, mode `labels` : crée dans le dépôt les labels qui manquent parmi `major`, `minor`, `patch` et `prerelease` (`prerelease` seulement avec `uv` et `poetry`). Ils apparaissent donc au premier run sur la branche par défaut.
5. Action [`version/tagpr`](../version/tagpr/README.md), mode `plan`. Sur un commit ordinaire, elle ouvre ou met à jour la PR de release, et les sorties restent vides. Sur la fusion de la PR de release, elle donne la version et le plan, sans poser de tag.

## Application Zephyr

Avec `tool: zephyr`, `working-directory` est le dossier de l'application, qui doit contenir un fichier `VERSION`. Le numéro vient des tags `vX.Y.Z` et des labels : sans aucun tag, la première version est `v0.0.1`, `v0.1.0` avec `minor` ou `v1.0.0` avec `major`, quel que soit le contenu de `VERSION`. Les labels lus sont alors ceux de tout l'historique du dépôt : une ancienne PR `major` suffit pour proposer `v1.0.0`. La PR de release porte le nouveau numéro dans `VERSION`. Le détail est dans la fiche de [`version/tagpr`](../version/tagpr/README.md).

Constaté les 22 et 29/12/2026 sur un dépôt d'essai : label `patch` posé, PR de release ouverte puis mise à jour, `VERSION` rempli, version donnée à la fusion. Le détail est dans [REF-027](REF-027_pipeline-zephyr-artifact-release.md) (Tests).

## Image Docker

Avec `tool: docker` et `working-directory: .`, la version vient des tags `X.Y.Z`, sans `v`, et des labels : aucun fichier de version n'est lu ni écrit. `kind` vaut `release` sur la fusion de la PR de release et reste vide sinon, il n'y a pas de pré-version. Les limites de la lecture des tags sont dans la fiche de [`version/tagpr`](../version/tagpr/README.md). Couvert par les tests unitaires, sans release complète à ce jour.

# Dépendances

- `$/version/prerelease`, `$/version/tagpr`, `actions/create-github-app-token@v3`, `actions/checkout@v4`.

# Points d'attention

- L'appelant doit écouter `labeled` et `unlabeled`, sinon changer un label ou poser `prerelease` ne relance pas le job.
- Les labels d'une PR s'écrivent avec le jeton du workflow et non celui de l'App : un label posé par l'App lancerait un second run.
- Sur une PR de fork ou de Dependabot, ce jeton est en lecture seule : le label n'est pas écrit, une notice le dit, et le niveau compte quand même.
- `commit` est le commit de tête de la PR, et non le commit de fusion que GitHub extrait par défaut : il reçoit le tag d'une pré-version.
- Le job `labels` ne regarde pas la branche visée : une PR vers une autre branche que celle par défaut reçoit aussi un label et peut donner une pré-version.
- Avec `tool: zephyr`, hors de la PR de release, une modification de `VERSION` à la main est sans effet : le script le réécrit. Sur la PR de release, tagpr garde la modification (il rejoue ce commit après le script), le numéro ne change pas et la release est refusée.
- Le mode `plan` de tagpr est expérimental. Les limites du calcul des numéros sont dans les fiches des deux actions et dans REF-018.
