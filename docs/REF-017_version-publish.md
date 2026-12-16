---
titre: Publication d'une version
projet_id: REF-017
projet_name: Publication d'une version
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
| 0.1 | 16/12/2026 | Création | Sébastien Delpeuch |

## Objet

Workflow de la phase `version`, appelé après la livraison : pose le tag sur le commit construit et publie la release GitHub avec ses fichiers. Une release est taguée par [tagpr](https://github.com/Songmu/tagpr), à partir du plan de [`version-python`](REF-016_version-python.md), puis les pré-versions qu'elle remplace sont supprimées. Une pré-version est créée directement.

Il est appelé par [`pipeline-python-artifact-release`](REF-018_pipeline-python-artifact-release.md). Un pipeline libre (REF-002) peut l'appeler après sa propre livraison.

Fichier : `.github/workflows/version-publish.yml` · Déclencheur : `workflow_call` · Runner : `sonu-github-arc`

# Utilisation

```yaml
jobs:
  publish:
    needs: [version, delivery]
    if: ${{ needs.version.outputs.kind != '' }}
    uses: catie-aq/workflows/.github/workflows/version-publish.yml@main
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

L'appelant accorde `contents: read`. Les écritures passent par le jeton de l'App SONU PR Bot, comme pour `version-python` (REF-016).

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `kind` | string | `release` ou `prerelease`, sortie de `version-python` | oui | |
| `version` | string | Version à publier, sortie de `version-python` ; c'est le nom du tag | oui | |
| `plan` | string | Sortie `plan` de `version-python`, pour une release | non | `""` |
| `tool` | string | Gestionnaire du projet : `uv` ou `poetry` | oui | |
| `working-directory` | string | Dossier du projet Python, relatif à la racine | non | `.` |
| `commit` | string | Commit construit, qui reçoit le tag | oui | |
| `default-branch` | string | Branche par défaut du dépôt | oui | |
| `artifact` | string | Artefact du run dont les fichiers sont joints à la release GitHub | oui | |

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
2. `actions/create-github-app-token@v3` crée un jeton limité au dépôt appelant : `contents` et `pull-requests` en écriture, `issues` en lecture. S'il échoue, une étape dit de vérifier l'installation de l'App et le partage de la variable.
3. `actions/checkout@v4` au commit `commit`, avec tout l'historique, sans conserver les identifiants.
4. Pour une release, action [`version/tagpr`](../version/tagpr/README.md), mode `apply` : pose le tag sur `commit` et crée la release GitHub, avec des notes générées par GitHub.
5. `actions/download-artifact@v4` : fichiers de l'artefact `artifact`, dans `.release-files`.
6. `softprops/action-gh-release` (v3.0.6, figée par SHA) : joint les fichiers à la release GitHub `version`. Pour une pré-version, crée aussi le tag sur `commit` et la release, marquée pré-release. Échec si aucun fichier ne correspond.
7. Pour une release, action [`version/prerelease`](../version/prerelease/README.md), mode `clean` : supprime les pré-versions de numéro inférieur ou égal à celui de la release.

# Dépendances

- `catie-aq/workflows/version/tagpr@main`, `catie-aq/workflows/version/prerelease@main`, `actions/create-github-app-token@v3`, `actions/checkout@v4`, `actions/download-artifact@v4`.
- `softprops/action-gh-release`, action tierce figée par SHA (v3.0.6).

# Points d'attention

- Le jeton de l'App, en écriture sur le contenu et les PR du dépôt, est transmis à deux actions tierces : `Songmu/tagpr` (dans `version/tagpr`) et `softprops/action-gh-release`. Les deux sont figées par SHA. Lire leur code avant de changer de version.
- Le tag d'une release est posé avant l'ajout des fichiers. Si la suite échoue, la release GitHub existe sans wheel ni sdist : relancer les jobs en échec la complète. Un fichier déjà publié n'est jamais remplacé ; s'il est incomplet, le supprimer de la release avant de relancer. Un tag déjà posé sur le même commit est accepté.
- Une release plus récente publiée entre-temps bloque la relance de l'ancienne : tagpr échoue avec `base tag changed from`.
- L'artefact vient du même run, et `delivery-python` le conserve 7 jours. Au-delà, relancer tous les jobs.

Constaté le 16/12/2026 sur le dépôt d'essai : fichiers joints à une release et à une pré-version ; run complet d'une release déjà publiée relancé, fichiers inchangés ; même relance avec une wheel manquante, wheel ajoutée et sdist inchangé ; tag accepté sur un commit qui modifie `.github/workflows/`, sans la permission `workflows`.
