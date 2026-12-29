---
titre: Livraison Python
projet_id: REF-015
projet_name: Livraison Python
confidentiel: Public
revision: 0.3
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
| 0.2 | 16/12/2026 | Premier pipeline appelant : `pipeline-python-artifact-release` | Sébastien Delpeuch |
| 0.3 | 29/12/2026 | Appels des actions au commit du workflow, projets en `@v1` | Sébastien Delpeuch |

## Objet

Workflow de la phase `delivery`, thématique Python : construit la wheel et le sdist d'un projet (uv ou poetry). Deux usages. Sans `version`, il vérifie seulement que le paquet se construit, à chaque pull request et chaque push, pour voir avant la fusion qu'un paquet ne se construit pas ; rien n'est déposé. Avec une `version`, il construit à cette version, vérifie que les artefacts la portent, et les dépose comme artefact `dist-<version>`. Il n'est pas appelé directement par les projets, mais par les pipelines `artifact-release` Python, qui lui passent la version calculée par la phase version et transmettent l'artefact à la publication.

Fichier : `.github/workflows/delivery-python.yml` · Déclencheur : `workflow_call` · Runner : `sonu-github-arc`

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `tool` | string | Gestionnaire du projet : `uv` ou `poetry` | oui | |
| `python-image` | string | Image du conteneur de construction | non | `python:3.12` |
| `working-directory` | string | Dossier du projet Python, relatif à la racine | non | `.` |
| `version` | string | Version attendue des artefacts, `X.Y.Z` ou `X.Y.Z.devN` ; vide pour seulement vérifier que le paquet se construit, sans rien déposer | non | `""` |
| `set-version` | boolean | Écrit la version dans le projet, dans le runner, avant la construction (pré-version) ; `false` quand les fichiers la portent déjà (release) | non | `false` |
| `commit` | string | Commit à construire, extrait par `actions/checkout` | oui | |

# Secrets

| Nom | Description | Requis |
| ------------ | ---------------------------------------- | ----- |

Aucun.

# Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |
| `artifact` | Nom de l'artefact déposé, `dist-<version>` ; vide sans `version` |

# Fonctionnement

Job `build` (runner `sonu-github-arc`, conteneur `python-image`, délai de 30 minutes, permissions `contents: read`) :

1. `actions/checkout@v4` du dépôt appelant au commit `commit`, sans conserver les identifiants (`persist-credentials: false`). Le commit est explicite car, sur une pull request, l'extraction par défaut est le commit de fusion, alors que le tag d'une pré-version se pose sur le commit de la branche.
2. Action [`python/build`](../python/build/README.md) : installe le gestionnaire seul, pose la version si `set-version`, construit dans `<working-directory>/dist`, exige une wheel et un sdist de la version demandée, et rien d'autre.
3. Si `version` est donnée, `actions/upload-artifact@v4` : dépose la wheel et le sdist dans l'artefact `dist-<version>` (le `.gitignore` écrit par uv n'en fait pas partie), avec `overwrite: true` pour qu'un job relancé puisse redéposer. Échec si aucun fichier, conservation de 7 jours.

Pour une release, la version est déjà dans les fichiers (`set-version: false`) : la construction prouve qu'elle y est, et échoue avec `expected version X, built: <fichiers>` sinon. Pour une pré-version, `set-version: true` écrit la version dans le runner seulement : elle n'est jamais commitée.

# Dépendances

- `$/python/build`, `actions/checkout@v4`, `actions/upload-artifact@v4`.

# Points d'attention

- Les noms d'artefact sont uniques par run : deux livraisons de la même version dans un même run se heurteraient, la seconde écrasant la première. Le nom suit la version pour que deux versions différentes cohabitent.
- [`pipeline-python-artifact-release`](REF-018_pipeline-python-artifact-release.md) est le seul pipeline qui l'appelle. `internal.yml` le teste directement, sur les fixtures `package-uv` et `package-poetry` (REF-001).
- Les dépendances du projet ne sont pas installées. Un backend de construction qui les exige, ou une construction qui lance du code du projet, échoue.
- Le projet doit être un paquet (`[tool.uv] package = false` et `package-mode = false` ne produisent rien) et porter une version statique dans `pyproject.toml`.
- La vérification d'un `uv.lock` à jour se fait en CI avec l'entrée `locked` de `python-ci` (REF-008) : cette construction ne lit pas le lock.
