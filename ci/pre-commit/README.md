---
titre: Action pre-commit
---

# Action pre-commit

Lance les hooks pre-commit du dépôt extrait sur tous ses fichiers. Utilisée par les workflows `ci-pre-commit` et `python-ci`.

Fichier : `ci/pre-commit/action.yml` · Type : action composite

## Utilisation

```yaml
steps:
  - uses: actions/checkout@v4
  - uses: catie-aq/workflows/ci/pre-commit@main
```

Le job doit tourner dans un conteneur où `pre-commit` est installé (`ghcr.io/catie-aq/pre-commit_docker`).

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |

Aucune.

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

## Fonctionnement

1. Échec avec un message explicite si `.pre-commit-config.yaml` manque à la racine.
2. Ajout du workspace aux `safe.directory` de git (le conteneur ne tourne pas sous le propriétaire des fichiers).
3. `pre-commit run --color=always --all-files --show-diff-on-failure`.

Les étapes utilisent `sh` : l'image du conteneur n'est pas garantie d'avoir `bash`.
