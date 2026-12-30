---
titre: Action zephyr/shield
---

# Action zephyr/shield

Compile un exemple, `blinky` de Zephyr par défaut, avec chaque shield d'un dépôt, sauf les variantes `_alt`. Utilisée par le workflow `zephyr-shield-ci`.

Fichier : `zephyr/shield/action.yml` · Type : action composite

## Utilisation

```yaml
steps:
  - uses: catie-aq/workflows/zephyr/manifest@v1
    with:
      manifest-dir: project
  - uses: catie-aq/workflows/zephyr/init@v1
    with:
      manifest-dir: project
  - uses: catie-aq/workflows/zephyr/shield@v1
    with:
      manifest-dir: project
```

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `manifest-dir` | string | Dossier du module qui contient les shields (`boards/shields/`), dans le workspace west | oui | |
| `board` | string | Carte pour laquelle compiler | non | `zest_core_stm32l4a6rg` |
| `sample` | string | Exemple à compiler, chemin relatif à la racine du workspace west | non | `zephyr/samples/basic/blinky` |

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

## Fonctionnement

Le job doit tourner dans un conteneur Zephyr, dans un workspace créé par [`zephyr/init`](../init/README.md), avec la carte `board`.

1. Liste les shields : un fichier `boards/shields/<dossier>/<shield>.overlay` par shield. Les variantes `*_alt` sont laissées de côté, et une notice du run donne leurs noms. Échec avec un message explicite s'il ne reste aucun shield, ou si `sample` n'a pas de `CMakeLists.txt`.
2. Pour chacun, `west build` de `sample` avec `--shield`. Un shield 6TRON définit une macro à son nom, en majuscules : `ZEST_RADIO_WIFI(port)`. L'action l'appelle avec le port 1, pour que ses nœuds soient compilés.
3. Un échec n'arrête pas les suivants. Le message final donne tous les shields en échec.

## Dépendances

Aucune.

## Points d'attention

- Les variantes `_alt` ne sont pas vérifiées : leur macro demande des broches que seul le projet qui utilise le shield peut choisir. Une erreur dans un de ces fichiers n'est donc pas vue par la CI.
- Hors `_alt`, une macro qui demande autre chose que le port n'est pas appelée. Le shield est seulement chargé, et une notice le signale dans le run.
- Un shield décrit par un fichier `shield.yml`, sans overlay à son nom, n'est pas trouvé.
