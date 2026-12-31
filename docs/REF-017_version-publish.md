---
titre: Publication d'une version
projet_id: REF-017
projet_name: Publication d'une version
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
| 0.2 | 22/12/2026 | Applications Zephyr (`tool: zephyr`) ; fichiers téléchargés avant la pose du tag | Sébastien Delpeuch |

## Objet

Workflow de la phase `version`, appelé après la livraison : pose le tag sur le commit construit et publie la release GitHub, avec ses fichiers s'il y en a. Une release est taguée par [tagpr](https://github.com/Songmu/tagpr), à partir du plan de [`version-plan`](REF-016_version-plan.md), puis, pour un projet Python, les pré-versions qu'elle remplace sont supprimées. Une pré-version est créée directement. Une image Docker (`tool: docker`) a une release sans fichier joint.

Il est appelé par [`pipeline-python-artifact-release`](REF-018_pipeline-python-artifact-release.md), [`pipeline-zephyr-artifact-release`](REF-027_pipeline-zephyr-artifact-release.md) et [`pipeline-docker-artifact-release`](REF-030_pipeline-docker-artifact-release.md). Dans ce dernier, l'image reçoit son numéro après ce workflow. Un pipeline libre (REF-002) peut l'appeler après sa propre livraison.

Fichier : `.github/workflows/version-publish.yml` · Déclencheur : `workflow_call` · Runner : `sonu-github-arc`

# Utilisation

```yaml
jobs:
  publish:
    needs: [version, delivery]
    if: ${{ needs.version.outputs.kind != '' }}
    uses: catie-aq/workflows/.github/workflows/version-publish.yml@v1
    with:
      kind: ${{ needs.version.outputs.kind }}
      version: ${{ needs.version.outputs.version }}
      plan: ${{ needs.version.outputs.plan }}
      tool: uv
      commit: ${{ github.event.pull_request.head.sha || github.sha }}
      default-branch: ${{ github.event.repository.default_branch }}
      artifact: ${{ needs.delivery.outputs.artifact }}
    secrets: inherit
```

L'appelant accorde `contents: read`. Les écritures passent par le jeton de l'App SONU PR Bot, comme pour `version-plan` (REF-016).

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `kind` | string | `release` ou `prerelease`, sortie de `version-plan` | oui | |
| `version` | string | Version à publier, sortie de `version-plan` ; c'est le nom du tag | oui | |
| `plan` | string | Sortie `plan` de `version-plan`, pour une release | non | `""` |
| `tool` | string | Gestionnaire du projet Python, `uv` ou `poetry`, `zephyr` pour une application Zephyr, ou `docker` pour une image Docker | oui | |
| `working-directory` | string | Dossier du projet Python ou de l'application Zephyr, relatif à la racine ; `.` pour une image Docker | non | `.` |
| `commit` | string | Commit construit, qui reçoit le tag | oui | |
| `default-branch` | string | Branche par défaut du dépôt | oui | |
| `artifact` | string | Artefact du run dont les fichiers sont joints à la release GitHub ; vide seulement pour la release d'une image Docker, qui n'a pas de fichier | non | `""` |

# Secrets

| Nom | Description | Requis |
| ------------ | ---------------------------------------- | ----- |
| `SONU_PR_BOT_PRIVATE_KEY` | Clé privée de l'App SONU PR Bot (secret d'organisation, transmis par `secrets: inherit`) ; le job échoue avec un message si elle manque | non |

# Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

# Fonctionnement

Job `publish` (runner `sonu-github-arc`, conteneur `python:3.12`, délai de 15 minutes, permission `contents: read`) :

1. Échec si la clé de l'App est vide. Le message rappelle qu'une PR de fork ou de Dependabot ne la reçoit jamais.
2. Échec avec un message `::error title=version::` si `artifact` est vide alors que `tool` n'est pas `docker` ou que `kind` vaut `prerelease` : rien n'est téléchargé ni tagué.
3. `actions/create-github-app-token@v3` crée un jeton limité au dépôt appelant : `contents` et `pull-requests` en écriture, `issues` en lecture. S'il échoue, une étape dit de vérifier l'installation de l'App et le partage de la variable.
4. `actions/checkout@v4` au commit `commit`, avec tout l'historique, sans conserver les identifiants.
5. `actions/download-artifact@v4` : fichiers de l'artefact `artifact`, dans `.release-files`. Étape sautée si `artifact` est vide. Si l'artefact manque ou a expiré, le job s'arrête ici, avant le tag.
6. Pour une release, action [`version/tagpr`](../version/tagpr/README.md), mode `apply` : pose le tag sur `commit` et crée la release GitHub, avec des notes générées par GitHub.
7. `softprops/action-gh-release` (v3.1.1, figée par SHA) : joint les fichiers à la release GitHub `version`. Pour une pré-version, crée aussi le tag sur `commit` et la release, marquée pré-release. Échec si aucun fichier ne correspond. Étape sautée si `artifact` est vide : la release est alors celle créée par tagpr.
8. Pour une release, avec `tool: uv` ou `poetry` seulement, action [`version/prerelease`](../version/prerelease/README.md), mode `clean` : supprime les pré-versions de numéro inférieur ou égal à celui de la release.

# Dépendances

- `$/version/tagpr`, `$/version/prerelease`, `actions/create-github-app-token@v3`, `actions/checkout@v4`, `actions/download-artifact@v4`.
- `softprops/action-gh-release`, action tierce figée par SHA (v3.1.1).

# Points d'attention

- Le jeton de l'App, en écriture sur le contenu et les PR du dépôt, est transmis à deux actions tierces : `Songmu/tagpr` (dans `version/tagpr`) et `softprops/action-gh-release`. Les deux sont figées par SHA. Lire leur code avant de changer de version.
- Le tag d'une release est posé après le téléchargement des fichiers et avant leur ajout à la release. Si cet ajout échoue, la release GitHub existe sans tous ses fichiers : relancer les jobs en échec la complète. Un fichier déjà publié n'est jamais remplacé ; s'il est incomplet, le supprimer de la release avant de relancer. Un tag déjà posé sur le même commit est accepté.
- Une release plus récente publiée entre-temps bloque la relance de l'ancienne : tagpr échoue avec `base tag changed from`.
- Un `artifact` vide n'est accepté que pour la release d'une image Docker. Le workflow ne vérifie pas qu'une image Docker n'a pas donné d'artefact : s'il en reçoit un, ses fichiers sont joints à la release.
- L'artefact vient du même run, et `delivery-python` comme `delivery-zephyr` le conservent 7 jours. Au-delà, le téléchargement échoue et il faut relancer tous les jobs. Si la release a déjà une partie de ses fichiers, les supprimer d'abord : ils viennent de l'ancienne construction et ne seraient pas remplacés.

Constaté le 16/12/2026 sur le dépôt d'essai : fichiers joints à une release et à une pré-version ; run complet d'une release déjà publiée relancé, fichiers inchangés ; même relance avec une wheel manquante, wheel ajoutée et sdist inchangé ; tag accepté sur un commit qui modifie `.github/workflows/`, sans la permission `workflows`.

Constaté les 22 et 29/12/2026 sur le dépôt d'essai, avec les fichiers téléchargés avant la pose du tag : cinq releases d'un firmware et une release Python publiées avec tous leurs fichiers ; relance complète d'une release de firmware déjà publiée, fichiers inchangés.
