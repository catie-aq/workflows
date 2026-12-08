---
titre: Action python/test
---

# Action python/test

Lance la suite pytest d'un projet Python à travers son gestionnaire, avec un seuil de couverture optionnel. Utilisée par le workflow `python-ci`.

Fichier : `python/test/action.yml` · Type : action composite

## Utilisation

```yaml
steps:
  - uses: actions/checkout@v4
  - uses: catie-aq/workflows/python/setup@main
    with:
      tool: uv
  - uses: catie-aq/workflows/python/test@main
    with:
      tool: uv
      coverage: "true"
```

L'action `python/setup` doit avoir tourné avant, dans le même job.

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `tool` | string | Gestionnaire du projet : `uv` ou `poetry` | oui | |
| `working-directory` | string | Dossier du projet Python, relatif à la racine | non | `.` |
| `coverage` | string | `true` pour échouer sous 80 % de couverture (`pytest-cov` requis dans le projet) | non | `false` |

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

## Fonctionnement

Dans `working-directory` : `uv run pytest` ou `poetry run pytest`, avec `--cov --cov-fail-under=80` si `coverage` vaut `true`.
