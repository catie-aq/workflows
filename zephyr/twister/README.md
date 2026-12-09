---
titre: Action zephyr/twister
---

# Action zephyr/twister

Compile les samples (ou tests) d'un module Zephyr avec Twister, sur chaque carte donnée. Utilisée par le workflow `zephyr-ci` pour `kind: driver`.

Fichier : `zephyr/twister/action.yml` · Type : action composite

## Utilisation

```yaml
steps:
  - uses: catie-aq/workflows/zephyr/twister@main
    with:
      path: project/samples
      boards: zest_core_stm32l4a6rg
```

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `path` | string | Dossier des samples ou tests (fichiers `sample.yaml` ou `testcase.yaml`), dans le workspace west | oui | |
| `boards` | string | Cartes, séparées par des virgules | oui | |

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

## Fonctionnement

Le job doit tourner dans un conteneur Zephyr, dans un workspace créé par [`zephyr/init`](../init/README.md).

`west twister` depuis `path`, en mode `--integration` (plateformes `integration_platforms` de chaque sample, restreintes aux cartes de `boards`), avec les logs en ligne. Les samples sont compilés, pas exécutés (pas de matériel ni d'émulateur). Sorties dans `$RUNNER_TEMP/twister-out`.

## Dépendances

Aucune.
