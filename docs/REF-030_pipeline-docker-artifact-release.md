---
titre: Pipeline docker-artifact-release
projet_id: REF-030
projet_name: Pipeline docker-artifact-release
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
| 0.1 | 31/12/2026 | Création | Sébastien Delpeuch |

## Objet

Pipeline du type `artifact-release` pour un dépôt dont le produit est une image Docker, que d'autres projets utilisent par son numéro de version. Une version sort quand l'équipe fusionne la PR de release, tenue à jour par [tagpr](https://github.com/Songmu/tagpr). Le numéro vient des labels des PR fusionnées. Il est le même pour le tag git, la release GitHub et l'image.

L'image est construite et testée une seule fois, puis publiée sous `sha-<commit>`. À la release, cette même image reçoit le tag `X.Y.Z`, sans être reconstruite.

Pour une image que ses utilisateurs peuvent désigner par un commit, [`pipeline-docker-artifact-trunk`](REF-020_pipeline-docker-artifact-trunk.md) suffit. GU-001 aide à choisir entre les deux.

Fichier : `.github/workflows/pipeline-docker-artifact-release.yml` · Déclencheur : `workflow_call`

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
  packages: write
  pull-requests: write
jobs:
  pipeline:
    uses: catie-aq/workflows/.github/workflows/pipeline-docker-artifact-release.yml@v1
    with:
      test-file: compose.test.yml
    secrets: inherit
```

`branches` contient la branche par défaut du dépôt. `packages: write` sert à pousser l'image, et `pull-requests: write` à poser les labels des PR. Si l'une de ces lignes manque, GitHub refuse de démarrer le run.

Le fichier `compose.test.yml` est le même que pour `pipeline-docker-artifact-trunk` (REF-020). Sans la ligne `test-file`, l'image est publiée sans avoir été démarrée.

Les réglages à faire une fois et l'usage au quotidien sont dans [GU-001](GU-001_adopter-un-pipeline.md), « Publier des versions d'une image Docker ».

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `context` | string | Contexte de construction Docker, relatif à la racine | non | `.` |
| `file` | string | Chemin du Dockerfile ; vide pour `<context>/Dockerfile` | non | `""` |
| `test-file` | string | Fichier Compose qui démarre l'image (`${IMAGE}`) avec un `healthcheck`, testée avant d'être publiée ; vide pour ne pas tester | non | `""` |
| `pre-commit-image-tag` | string | Tag de l'image `ghcr.io/catie-aq/pre-commit_docker` | non | `3.14.1` |

Il n'y a pas d'entrée `target`, car une version correspond à une seule image.

# Secrets

| Nom | Description | Requis |
| ------------ | ---------------------------------------- | ----- |
| `SONU_PR_BOT_PRIVATE_KEY` | Clé privée de l'App SONU PR Bot, secret d'organisation, pour la phase version sur la branche par défaut | non |

Le projet écrit `secrets: inherit`. Le pipeline transmet ensuite la clé aux seuls jobs `version` et `publish`, par son nom. Le job `delivery`, qui démarre l'image du projet, ne la reçoit pas. Sans cette clé, le job `version` échoue sur la branche par défaut.

# Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

# Fonctionnement

![Schéma du pipeline docker-artifact-release](img/pipeline-docker-artifact-release.png)

| Job | Appelle | Quand |
| ------------ | ------------------------------ | ------------------------------ |
| `ci` | [`ci-pre-commit`](REF-007_ci-pre-commit.md) | toujours |
| `version` | [`version-plan`](REF-016_version-plan.md), `tool: docker` | sur une PR et sur la branche par défaut ; en parallèle de `ci` |
| `delivery` | [`delivery-docker`](REF-009_delivery-docker.md) | après `ci` ; pousse l'image seulement sur la branche par défaut |
| `publish` | [`version-publish`](REF-017_version-publish.md), `tool: docker` | après `version` et `delivery`, s'il y a une release, sur un push ou un lancement manuel |
| `number` | [`delivery-docker-version`](REF-029_delivery-docker-version.md) | après `publish`, s'il a réussi |

| Événement | Ce qui se passe |
| ------------------------------ | ------------------------------------------------------------ |
| PR | pre-commit, image construite, et démarrée si `test-file` est renseigné, label `patch` posé s'il n'y a pas de niveau (sauf sur une PR de fork ou de Dependabot, voir REF-018) ; rien n'est publié |
| Push ou lancement manuel sur la branche par défaut | pre-commit, image construite et testée, puis poussée sous `sha-<commit>` ; labels manquants créés, PR de release ouverte ou mise à jour |
| Fusion de la PR de release | pre-commit, image construite, testée et poussée sous `sha-<commit>`, puis tag git `X.Y.Z`, release GitHub, et tag `X.Y.Z` ajouté à l'image |
| Autre branche | pre-commit, image construite et testée |

Un échec de `ci`, `version` ou `delivery` empêche `publish`, et un échec de `publish` empêche `number`.

## Numéros

La prochaine version est le plus haut tag `X.Y.Z`, sans `v`, monté selon le label le plus fort des PR fusionnées depuis : `major`, `minor`, sinon `patch`. Aucun fichier du projet ne contient le numéro. Il n'y a pas de pré-version, et le label `prerelease` est ignoré. Pour essayer une image avant sa version, utiliser son tag `sha-<commit>`.

Seul `X.Y.Z` est publié. Il n'y a ni `latest`, ni tag court comme `3.14`, car un tel tag changerait d'image d'une version à l'autre.

## Ordre des jobs à la release

Le tag git est posé avant celui de l'image. À ce moment, l'image est déjà construite, testée et poussée sous `sha-<commit>`. Deux échecs restent possibles après la pose du tag git :

- `publish` s'arrête avant de créer la release GitHub ;
- `number` n'ajoute pas le numéro à l'image.

Dans les deux cas, relancer les jobs en échec (« Re-run failed jobs ») complète la release.

Dans l'ordre inverse, un échec de `publish` laisserait une image numérotée sans tag git. La PR de release suivante proposerait le même numéro, déjà pris, et la publication serait refusée.

## Concurrence

| Runs | Groupe | Comportement |
| ------------------ | -------------------------------------------- | ------------------------------------ |
| Sur une branche | `<dépôt>-artifact-release-<branche>` | un run entier à la fois, tous les autres attendent (`queue: max`) |
| Sur une PR | un groupe par run | les runs ne s'attendent pas |
| Jobs `ci` et `delivery` sur une PR | par workflow appelant, PR et job | un nouveau run annule la CI et la construction du précédent |

La raison est celle de [REF-018](REF-018_pipeline-python-artifact-release.md) : un run lancé pendant qu'une release se construit ne verrait pas encore son tag. Les runs passent l'un après l'autre, donc deux runs ne posent jamais la même version en même temps.

# Cas limites

- Job `number` en échec : le tag git et la release existent, mais l'image n'a pas son numéro. Relancer les jobs en échec (« Re-run failed jobs »). L'image `sha-<commit>` est déjà sur GHCR, et rien n'est reconstruit. Cela marche aussi quand une version plus récente est sortie entre-temps.
- Job `publish` en échec après la pose du tag git : la release GitHub manque et `number` n'a pas tourné. Relancer les jobs en échec, avant de sortir une autre version : le tag déjà posé est accepté, la release est créée et l'image reçoit son numéro.
- CI, construction ou test en échec sur la release : ni tag, ni release, ni image numérotée. Après une panne passagère, relancer les jobs en échec. Pour un défaut du code, fusionner un correctif : une nouvelle PR de release s'ouvre.
- Tous les jobs d'une release relancés (« Re-run all jobs ») : l'image `sha-<commit>` est reconstruite et remplacée. L'image numérotée reste celle de la première publication.
  - Pour la dernière release, le run réussit et le job `number` ne change rien.
  - Pour une release plus ancienne, tagpr refuse (`base tag changed from`) : `publish` échoue et `number` est sauté. Si l'image d'une ancienne release n'a pas son numéro, seul « Re-run failed jobs » peut la compléter.
- Version déjà publiée sur GHCR depuis un autre commit : le job `number` échoue et l'image publiée n'est pas touchée. Le tag git et la release existent déjà : fusionner une PR pour sortir le numéro suivant.
- Registre injoignable : le job `number` échoue. Il ne prend jamais ce cas pour une version absente.
- Mauvais label : rien ne vérifie que le niveau correspond au changement. Le numéro se lit dans le titre de la PR de release, avant de la fusionner.
- Label `tagpr:minor` ou `tagpr:major` ajouté ou retiré sur la PR de release : tagpr calcule le numéro à la fusion, à partir des labels. Avant de fusionner, lancer Run workflow sur la branche par défaut et vérifier le titre. Sinon, le numéro publié peut différer de celui du titre et de `CHANGELOG.md`.
- Tags git incomplets, comme `3.14` : tagpr les lit comme `3.14.0`. Un tel tag plus haut que la dernière version `X.Y.Z` sert de base au numéro suivant (fiche de [`version/tagpr`](../version/tagpr/README.md)).

# Tests

`internal.yml` n'appelle pas ce pipeline : il poserait des tags et ouvrirait des PR dans ce dépôt. Il teste `delivery-docker` et `delivery-docker-version` sur une image d'essai. Les scripts de `version/` et de `delivery/docker-tag` ont des tests unitaires. La chaîne complète se teste sur un dépôt d'essai séparé (MO-001).

Aucune release complète n'a été faite avec ce pipeline à ce jour.

# Dépendances

- Workflows de ce dépôt : `ci-pre-commit`, `version-plan`, `delivery-docker`, `version-publish`, `delivery-docker-version`.
- Action tierce qui reçoit le jeton de l'App : `Songmu/tagpr`, figée par SHA (REF-017).

# Points d'attention

- Chaque push sur la branche par défaut laisse une image `sha-<commit>` sur GHCR. Le pipeline n'en supprime aucune.
- Sur GHCR, supprimer un tag supprime l'image avec tous ses tags. Supprimer `sha-<commit>` peut donc supprimer aussi une version.
- Le pipeline est prévu pour les trois événements de l'exemple. Avec un autre événement, comme `schedule`, l'image est construite et testée, et la PR de release est mise à jour si le run porte sur la branche par défaut. Rien n'est publié : ni image, ni tag git, ni release.
- Un dépôt n'appelle qu'un seul pipeline `artifact-release`, une seule fois : avec deux, tagpr prendrait la PR de release de l'un pour celle de l'autre.
- Le test de démarrage ne vérifie que ce que le `healthcheck` interroge. Ses limites sont dans la fiche de [`delivery-docker`](REF-009_delivery-docker.md).
- Une personne qui peut pousser une branche dans le dépôt peut lire la clé de l'App depuis un workflow (REF-018, Points d'attention).
- Après une release qui n'a pas pu être construite, la PR de release suivante a une section en double dans `CHANGELOG.md`. La retirer à la main, juste avant de fusionner.
- Les modes `plan` et `apply` de tagpr sont expérimentaux, et les limites du calcul des numéros sont les mêmes que pour Python (REF-018, Points d'attention).
