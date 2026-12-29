---
titre: Action zephyr/shield
---

# Action zephyr/shield

Compile l'exemple `blinky` de Zephyr avec chaque shield d'un dépôt, sauf les variantes `_alt`. Utilisée par le workflow `zephyr-shield-ci`.

Fichier : `zephyr/shield/action.yml` · Type : action composite

## Utilisation

```yaml
steps:
  - uses: catie-aq/workflows/zephyr/manifest@main
    with:
      manifest-dir: project
  - uses: catie-aq/workflows/zephyr/init@main
    with:
      manifest-dir: project
  - uses: catie-aq/workflows/zephyr/shield@main
    with:
      manifest-dir: project
```

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `manifest-dir` | string | Dossier du module qui contient les shields (`boards/shields/`), dans le workspace west | oui | |
| `board` | string | Carte pour laquelle compiler | non | `zest_core_stm32l4a6rg` |

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

## Fonctionnement

Le job doit tourner dans un conteneur Zephyr, dans un workspace créé par [`zephyr/init`](../init/README.md), avec la carte `board`.

1. Liste les shields : un fichier `boards/shields/<dossier>/<shield>.overlay` par shield. Les variantes `*_alt` sont laissées de côté, et une notice du run donne leurs noms. Échec avec un message explicite s'il ne reste aucun shield.
2. Pour chacun, `west build` de `blinky` avec `--shield`. Un shield 6TRON définit une macro à son nom, en majuscules : `ZEST_RADIO_WIFI(port)`. L'action l'appelle avec le port 1, pour que ses nœuds soient compilés.
3. Un échec n'arrête pas les suivants. Le message final donne tous les shields en échec.

## Dépendances

Aucune.

## Points d'attention

- Les variantes `_alt` ne sont pas vérifiées : leur macro demande des broches que seul le projet qui utilise le shield peut choisir. Une erreur dans un de ces fichiers n'est donc pas vue par la CI.
- Hors `_alt`, une macro qui demande autre chose que le port n'est pas appelée. Le shield est seulement chargé, et une notice le signale dans le run.
- Un shield décrit par un fichier `shield.yml`, sans overlay à son nom, n'est pas trouvé.
