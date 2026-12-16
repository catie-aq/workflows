---
titre: Action python/build
---

# Action python/build

Construit la wheel et le sdist d'un projet Python (uv ou poetry). Deux usages : vérifier seulement que le paquet se construit (`version` vide), ou livrer une version (les artefacts doivent la porter). Utilisée par le workflow `delivery-python`.

Fichier : `python/build/action.yml` · Type : action composite

## Utilisation

```yaml
steps:
  - uses: actions/checkout@v4
  - uses: catie-aq/workflows/python/build@main
    with:
      tool: uv
      version: 1.7.0
```

Le job doit tourner dans un conteneur Python où `pip` est disponible (par exemple `python:3.12`).

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `tool` | string | Gestionnaire du projet : `uv` ou `poetry` | oui | |
| `working-directory` | string | Dossier du projet Python, relatif à la racine | non | `.` |
| `version` | string | Version attendue des artefacts, `X.Y.Z` ou `X.Y.Z.devN` ; vide pour seulement vérifier que le paquet se construit | non | `""` |
| `set-version` | string | `true` pour écrire la version dans le projet avant la construction (jamais commitée), `false` si les fichiers la portent déjà ; `true` exige une `version` | non | `false` |

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |
| `dist` | Dossier des artefacts, relatif à la racine : `<working-directory>/dist` |

## Fonctionnement

1. Échec avec un message `::error title=python-build::` si `tool` ne vaut ni `uv` ni `poetry`, si `version` est non vide et n'est ni `X.Y.Z` ni `X.Y.Z.devN`, si `set-version` ne vaut ni `true` ni `false`, ou si `set-version` vaut `true` avec une `version` vide.
2. `pip install` du gestionnaire. Les dépendances du projet ne sont pas installées : la construction n'en a pas besoin.
3. Si `set-version` vaut `true`, dans `working-directory` : `uv version "$VERSION" --frozen` ou `poetry version "$VERSION"`. Le fichier `pyproject.toml` change dans le runner seulement.
4. Vide `dist`, puis construit dans `<working-directory>/dist` : `uv build --out-dir dist` ou `poetry build --output dist`.
5. Exige exactement une `*-<version>-*.whl` et un `*-<version>.tar.gz`, et rien d'autre dans `dist` (le `.gitignore` que uv y écrit est ignoré). Sinon échec avec `expected version <version>, built: <fichiers>`. Avec une `version` vide, la version n'est pas comparée : exactement une wheel et un sdist, sinon `expected one wheel and one sdist, built: <fichiers>`. Les fichiers construits sont affichés.

## Dépendances

- `uv` ou `poetry`, installé par `pip`.

## Points d'attention

- Version vide : contrôle de construction seulement, pour voir avant la fusion qu'un paquet ne se construit pas.
- Sans `set-version`, la version vient des fichiers du projet : un écart avec `version` fait échouer l'étape, ce qui prouve que la version d'une release a bien été écrite avant le tag.
- Le projet doit être un paquet : `[tool.uv] package = false` (uv) ou `package-mode = false` (poetry) ne produit ni wheel ni sdist.
- La version doit être statique dans `pyproject.toml` (pas de `dynamic = ["version"]`), sinon `set-version` ne peut pas l'écrire.
- La version du gestionnaire n'est pas fixée : `pip` installe la dernière.
