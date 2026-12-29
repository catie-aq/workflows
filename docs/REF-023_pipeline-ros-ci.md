---
titre: Pipeline ROS ci
projet_id: REF-023
projet_name: Pipeline ROS ci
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
| 0.2 | 29/12/2026 | Appels des actions au commit du workflow, projets en `@v1` | Sébastien Delpeuch |

## Objet

Pipeline du type `ci`, thématique ROS : hooks pre-commit, lint des paquets, puis dépendances, compilation, tests et couverture d'un projet ROS 2, sans version ni livraison.

Fichier : `.github/workflows/pipeline-ros-ci.yml` · Déclencheur : `workflow_call`

# Utilisation

Fichier `.github/workflows/pipeline.yml` du projet :

```yaml
name: pipeline
on:
  pull_request:
  push:
    branches: [main]
permissions:
  contents: read
jobs:
  pipeline:
    uses: catie-aq/workflows/.github/workflows/pipeline-ros-ci.yml@v1
    with:
      repos-file: deps.repos
    secrets: inherit
```

Sans dépendance dans un autre dépôt, le bloc `with:` est inutile. Le pas-à-pas est dans [GU-001](GU-001_adopter-un-pipeline.md), « Projets ROS 2 ».

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | -------- | ------------ |
| `distribution` | string | Distribution ROS 2, une seule par run | non | `jazzy` |
| `image` | string | Image des jobs `lint` et `build-test` ; vide pour `ros:<distribution>-ros-base` | non | vide |
| `working-directory` | string | Dossier des paquets ROS, relatif à la racine du dépôt, sans `..` | non | `.` |
| `repos-file` | string | Fichier `.repos` des dépendances à importer avec vcs, relatif à la racine du dépôt, sans `..` | non | vide |
| `pre-commit-image-tag` | string | Tag de l'image `ghcr.io/catie-aq/pre-commit_docker` | non | `3.14.1` |

# Secrets

| Nom | Description | Requis |
| ------------ | ---------------------------------------- | ----- |
| `CI_ROS_RO` | Jeton de lecture des dépôts privés listés dans le fichier `.repos` | non |

# Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

# Fonctionnement

![Schéma du pipeline ROS ci](img/pipeline-ros-ci.png)

| Job | Appelle | Quand |
| ------------ | -------------------- | ---------------------------------------- |
| `ci` | [`ros-ci`](REF-024_ros-ci.md) | toujours |

Le pipeline transmet ses entrées à `ros-ci` et lui passe les secrets avec `secrets: inherit`. Il fait la même chose sur tous les événements.

Concurrence :

- sur une pull request, un nouveau commit annule le run précédent ;
- ailleurs, les runs sont indépendants : aucun commit n'est sauté ;
- le groupe contient le workflow appelant, `distribution` et `working-directory` : un projet qui appelle le pipeline pour deux dossiers ou deux distributions dans un même run ne s'annule pas lui-même.

# Points d'attention

- Une dépendance privée demande le secret d'organisation `CI_ROS_RO`, partagé avec le dépôt, et `secrets: inherit` dans le fichier du projet. Une pull request venant d'un fork ne reçoit pas le secret.
- Le fichier `.repos` ne liste que les dépendances, jamais le projet lui-même : ses paquets seraient présents deux fois dans le workspace.
- Une seule distribution par run.
- Un `.pre-commit-config.yaml` est obligatoire à la racine du dépôt.
- `ccache`, `python3-pytest-cov` et `gcovr` s'installent avec apt à chaque run.
- Les rapports de tests et les logs gardés comme artefacts disparaissent après 7 jours.
- La couverture est affichée, sans seuil.
- Deux appels d'un même run avec la même distribution et le même `working-directory` (qui ne diffèrent que par `image` ou `repos-file`) partagent leurs noms d'artefacts et leur groupe de concurrence : sur une pull request, l'un annule l'autre.
- Les autres limites du workflow sont dans [REF-024](REF-024_ros-ci.md).
