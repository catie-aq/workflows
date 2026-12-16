---
titre: Action python/setup
---

# Action python/setup

Installe le gestionnaire de projet (uv ou poetry) et les dépendances d'un projet Python. Utilisée par le workflow `python-ci`.

Fichier : `python/setup/action.yml` · Type : action composite

## Utilisation

```yaml
steps:
  - uses: actions/checkout@v4
  - uses: catie-aq/workflows/python/setup@main
    with:
      tool: uv
```

Le job doit tourner dans un conteneur Python où `pip` est disponible (par exemple `python:3.12`).

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `tool` | string | Gestionnaire du projet : `uv` ou `poetry` | oui | |
| `working-directory` | string | Dossier du projet Python, relatif à la racine | non | `.` |
| `locked` | string | `true` pour que `uv sync` échoue si `uv.lock` est périmé au lieu de le réparer ; sans effet avec poetry | non | `false` |

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

## Fonctionnement

1. Échec avec un message explicite si `tool` ne vaut ni `uv` ni `poetry`.
2. `pip install` du gestionnaire.
3. Dans `working-directory` : `uv sync` (`uv sync --locked` si `locked` vaut `true`) ou `poetry install --no-interaction`.

## Points d'attention

- Par défaut, `uv sync` répare en silence un `uv.lock` périmé : `locked: "true"` rend la vérification possible. Poetry refuse déjà un lock périmé.
- La version du gestionnaire n'est pas fixée : `pip` installe la dernière.
- Les dépendances privées (dépôts git `catie-aq`) ne sont pas encore prises en charge.
