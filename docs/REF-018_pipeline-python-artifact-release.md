---
titre: Pipeline Python artifact-release
projet_id: REF-018
projet_name: Pipeline Python artifact-release
confidentiel: Public
revision: 0.5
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
| 0.2 | 17/12/2026 | Image pre-commit fixée à 3.14.1 par défaut | Sébastien Delpeuch |
| 0.3 | 22/12/2026 | Phase version appelée par `version-plan` ; fichier `.tagpr` du projet ignoré | Sébastien Delpeuch |
| 0.4 | 29/12/2026 | Essai refait après le passage à `version-plan` | Sébastien Delpeuch |
| 0.5 | 29/12/2026 | Appels des actions au commit du workflow, projets en `@v1` | Sébastien Delpeuch |

## Objet

Pipeline du type `artifact-release`, thématique Python : pour un paquet (uv ou poetry) dont d'autres projets utilisent les versions. Une version sort quand l'équipe fusionne la PR de release, tenue à jour par [tagpr](https://github.com/Songmu/tagpr). Le numéro vient des labels des PR fusionnées. La wheel et le sdist sont joints à une release GitHub.

Fichier : `.github/workflows/pipeline-python-artifact-release.yml` · Déclencheur : `workflow_call`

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
    uses: catie-aq/workflows/.github/workflows/pipeline-python-artifact-release.yml@v1
    with:
      tool: uv
    secrets: inherit
```

`branches` contient la branche par défaut du dépôt. `pull-requests: write` sert à poser les labels des PR ; sans lui, GitHub refuse de démarrer le run. Les réglages à faire une fois (App, tag de départ, protection de branche) et l'usage au quotidien sont dans [GU-001](GU-001_adopter-un-pipeline.md).

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `tool` | string | Gestionnaire du projet : `uv` ou `poetry` | oui | |
| `python-image` | string | Image du conteneur des tests et de la construction | non | `python:3.12` |
| `working-directory` | string | Dossier du projet Python, relatif à la racine | non | `.` |
| `coverage` | boolean | Échoue sous 80 % de couverture (`pytest-cov` requis dans le projet) | non | `false` |
| `pre-commit-image-tag` | string | Tag de l'image `ghcr.io/catie-aq/pre-commit_docker` | non | `3.14.1` |

# Secrets

| Nom | Description | Requis |
| ------------ | ---------------------------------------- | ----- |

Aucun. Le pipeline transmet les secrets du projet par `secrets: inherit` ; `version-plan` et `version-publish` y lisent le secret d'organisation `SONU_PR_BOT_PRIVATE_KEY`.

# Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

# Fonctionnement

![Schéma du pipeline Python artifact-release](img/pipeline-python-artifact-release.png)

| Job | Appelle | Quand |
| ------------ | -------------------- | ---------------------------------------- |
| `ci` | [`python-ci`](REF-008_python-ci.md), avec `locked: true` | toujours |
| `version` | [`version-plan`](REF-016_version-plan.md) | sur une PR, et sur la branche par défaut ; en parallèle de `ci` |
| `delivery` | [`delivery-python`](REF-015_delivery-python.md) | après `ci` et `version` ; sans version à publier, vérifie seulement que le paquet se construit |
| `publish` | [`version-publish`](REF-017_version-publish.md) | après `delivery`, si `version` donne une release ou une pré-version |

| Événement | Ce qui se passe |
| ------------------------------ | ------------------------------------------------------------ |
| PR | CI, label `patch` posé s'il n'y a pas de niveau, construction de la wheel et du sdist ; rien n'est publié |
| PR avec le label `prerelease` | en plus, pré-version `X.Y.Z.devN` sur le commit de tête : tag et release GitHub marquée pré-release |
| Push sur la branche par défaut | CI, création des labels manquants, PR de release ouverte ou mise à jour, construction ; rien n'est publié |
| Fusion de la PR de release | CI, construction, puis tag `X.Y.Z`, release GitHub avec la wheel et le sdist, suppression des pré-versions remplacées |
| Lancement manuel sur la branche par défaut | comme un push du dernier commit |
| Autre branche | CI seule |

- `version` tourne en parallèle de `ci` : le label `patch` apparaît sans attendre les tests.
- Le paquet est construit sur chaque PR : un paquet qui ne se construit pas se voit avant la fusion. Une release n'est taguée qu'une fois testée et construite.
- Avec uv, `locked: true` fait échouer la CI si `uv.lock` est périmé. La CI de la PR de release contrôle ainsi le `uv.lock` écrit par tagpr.

## Numéros

La prochaine version est le plus haut tag `X.Y.Z`, monté selon le label le plus fort des PR fusionnées depuis : `major`, `minor`, sinon `patch`. Le pipeline pose `patch` sur une PR sans niveau. S'il y en a plusieurs, il garde le plus fort et retire les autres : ajouter `minor` ou `major` suffit pour monter, mais pour baisser il faut d'abord retirer le plus haut. Il ne touche pas aux labels de la PR de release. Un dépôt sans tag `X.Y.Z` publie d'abord la version écrite dans `pyproject.toml`, quels que soient les labels.

Une pré-version est le plus haut tag `X.Y.Z`, monté selon le niveau de la PR, suivi de `.dev` et du numéro du run. Après la release `1.6.0`, le run 57 d'une PR `minor` donne `1.7.0.dev57`. Un commit garde la sienne tant que le numéro `X.Y.Z` ne change pas : un run relancé ou un label sans effet sur le niveau n'en crée pas d'autre.

## Concurrence

| Runs | Groupe | Comportement |
| ------------ | ------------------------------ | ---------------------------------------- |
| Sur une branche | `<dépôt>-artifact-release-<branche>` | un run entier à la fois, tous les autres attendent (`queue: max`) |
| Sur une PR | un groupe par run | les runs ne s'attendent pas |
| Job `ci` sur une PR | par workflow appelant et PR | un nouveau run annule la CI du précédent |

Un run lancé pendant qu'une release se construit ne verrait pas encore son tag, et ouvrirait une seconde PR pour la même release : c'est pourquoi les runs de la branche par défaut passent en entier, l'un après l'autre. Sans `queue: max`, GitHub ne garde qu'un run en attente et l'annule quand un autre arrive ; une release fusionnée pourrait alors ne jamais sortir.

# Tests

`internal.yml` n'appelle pas ce pipeline : il poserait des tags et ouvrirait des PR dans ce dépôt. La chaîne se teste sur un dépôt d'essai séparé (MO-001). Les scripts de `version/` ont des tests unitaires, lancés par la section lint de `internal.yml`, et `delivery-python` y est testé sur les projets de `python/fixtures/`.

Constaté le 16/12/2026, sur un dépôt d'essai privé qui appelle ce pipeline, avec un projet uv :

| Essai | Résultat |
| ---------------------------------------- | ---------------------------------------- |
| Premier run de la branche par défaut | labels manquants créés, première PR de release ouverte |
| PR sans label de niveau, puis ajout de `minor` | `patch` posé, puis retiré |
| Label `prerelease` sur une PR `minor`, après `0.1.6` | `0.2.0.dev25` publiée avec la wheel et le sdist |
| PR `minor` fusionnée en squash | PR de release passée de `0.1.7` à `0.2.0` |
| PR de release fusionnée par rebase (`0.1.6`), puis par commit de fusion (`0.2.0`) | tag sur le bon commit, wheel et sdist joints, pré-version remplacée supprimée |
| PR de release fusionnée alors que les tests échouent | ni tag ni release |
| Correctif `major` fusionné après cette release non sortie | `1.0.0` proposée, section en double dans `CHANGELOG.md` |
| Run d'une release déjà publiée, relancé en entier | run vert, fichiers publiés inchangés |
| Release à laquelle il manque la wheel, run relancé en entier | wheel ajoutée, sdist inchangé |
| Pré-version d'une PR qui modifie un workflow | publiée |
| Projet passé à Poetry | pré-version `1.1.0.dev49`, puis `1.1.0` publiées ; seuls `pyproject.toml` et `CHANGELOG.md` changent dans la PR de release |
| Retour à uv par une PR sans label | `1.1.1` publiée ; une seule ligne change dans `uv.lock` |
| Hooks pre-commit du projet sur la PR de release | passés |

Avec tagpr appelé directement, le 16/12/2026 : une PR de release fusionnée en squash et une PR `major` fusionnée juste derrière ont donné `0.2.0` sur le bon commit, puis `1.0.0` proposée.

Constaté le 29/12/2026, sur le même dépôt, après le passage à `version-plan` et le téléchargement des fichiers avant la pose du tag :

| Essai | Résultat |
| ---------------------------------------- | ---------------------------------------- |
| Label `prerelease` sur une PR `patch`, après `1.1.1` | `1.1.2.dev110` publiée avec la wheel et le sdist |
| PR de release fusionnée, avec une PR `minor` parmi les changements | `1.2.0` publiée avec la wheel et le sdist, `1.1.2.dev110` supprimée |

> À vérifier : la notice sur une PR de fork ou de Dependabot.

# Points d'attention

- Les modes `plan` et `apply` de tagpr sont expérimentaux. Sa version est figée par SHA dans `version/tagpr` ; toute montée de version se teste d'abord sur le dépôt d'essai.
- Un fichier `.tagpr` dans le projet n'a aucun effet : les réglages de tagpr sont les mêmes pour tous les projets (fiche de [`version/tagpr`](../version/tagpr/README.md)).
- Numéro trop bas : si la PR de release est fusionnée avant que le run d'une autre fusion l'ait mise à jour, la release contient ce changement sans en tenir compte dans le numéro. La règle de branche « Require branches to be up to date before merging » l'empêche, à condition de laisser tagpr mettre la PR à jour : le bouton « Update branch » la met à jour sans recalculer le numéro.
- Après une release qui n'a pas pu être construite, la PR de release suivante a une section en double dans `CHANGELOG.md`. La retirer à la main, juste avant de fusionner.
- Un `minor` ou un `major` oublié ne bloque rien : le numéro est trop bas. Il se voit dans le titre de la PR de release. Corriger le label de la PR fusionnée, lancer Run workflow sur la branche par défaut, et vérifier le numéro avant de fusionner.
- Une PR de Dependabot compte comme `patch` dans une release, quels que soient ses labels. Sur une PR de Dependabot ou de fork, le pipeline n'a qu'un jeton en lecture : le label n'est pas écrit et une notice le dit. Pour qu'une de ces mises à jour compte davantage, poser `tagpr:minor` ou `tagpr:major` sur la PR de release.
- Une pré-version est calculée avec le label de sa seule PR, sans les PR déjà fusionnées et pas encore publiées. Son numéro peut être plus bas que celui de la release suivante.
- Dans un dépôt sans tag `X.Y.Z`, les pré-versions partent de `0.0.0` et non de la version de `pyproject.toml`.
- Le N de `.devN` est le numéro du run. Il repart de 1 si le fichier appelant est renommé : une nouvelle pré-version peut alors se classer avant les anciennes, ou tomber sur un tag déjà pris, et le contrôle demande dans ce cas un nouveau commit.
- Une PR de fork ou de Dependabot ne peut pas publier de pré-version, car GitHub ne lui donne pas la clé de l'App. Avec le label `prerelease`, son job `publish` échoue et le dit.
- La clé privée de l'App est un secret d'organisation. Une personne qui peut pousser une branche dans un dépôt où ce secret est partagé peut la lire depuis un workflow, puis créer un jeton pour tous les dépôts où l'App est installée. Ne partager le secret et n'installer l'App que sur les dépôts qui publient.
- Deux actions tierces reçoivent le jeton de l'App, en écriture sur le contenu et les PR du dépôt : `Songmu/tagpr` et `softprops/action-gh-release`, figées par SHA (REF-017).
- Le dépôt a un seul numéro de version et des tags sans préfixe : le pipeline ne convient pas à un dépôt qui publie plusieurs paquets.
- Rien n'est publié sur un index de paquets (PyPI ou autre) : les fichiers sont dans la release GitHub.
