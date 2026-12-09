---
titre: Action zephyr/manifest
---

# Action zephyr/manifest

Écrit le `west.yml` qui sert à tester un module Zephyr (driver) avec Zephyr et les cartes 6TRON. Utilisée par le workflow `zephyr-ci` pour `kind: driver`.

Fichier : `zephyr/manifest/action.yml` · Type : action composite

## Utilisation

```yaml
steps:
  - uses: actions/checkout@v4
    with:
      path: project
  - uses: catie-aq/workflows/zephyr/manifest@main
    with:
      manifest-dir: project
      boards: zest_core_stm32l4a6rg
  - uses: catie-aq/workflows/zephyr/init@main
    with:
      manifest-dir: project
```

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `manifest-dir` | string | Dossier du module (avec `zephyr/module.yml`), où `west.yml` est écrit | oui | |
| `zephyr-revision` | string | Version de Zephyr | non | `v4.4.0` |
| `zephyr-modules` | string | Modules Zephyr à importer en plus de `cmsis` et `cmsis_6`, séparés par des virgules | non | `hal_stm32` |
| `sixtron-revision` | string | Révision de `catie-aq/zephyr_6tron-manifest`, qui fixe les cartes et le connecteur 6TRON | non | `v4.4.0+202605` |
| `boards` | string | Cartes à importer du manifeste 6TRON, séparées par des virgules (ce qui suit un `/` est ignoré) | non | `zest_core_stm32l4a6rg` |

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

## Fonctionnement

1. Échec avec un message explicite si `manifest-dir` n'a pas de `zephyr/module.yml`, ou s'il a déjà un `west.yml`.
2. Écrit `manifest-dir/west.yml` : Zephyr à `zephyr-revision` avec `cmsis`, `cmsis_6` et `zephyr-modules` ; le manifeste 6TRON à `sixtron-revision`, limité à `6tron_connector` et aux cartes de `boards`.

Le module testé ne figure pas dans le manifeste : c'est le dossier extrait, qui devient le dépôt de manifeste du workspace (`west init -l`). Zephyr le trouve comme module grâce à son `zephyr/module.yml`, au commit du run.

## Dépendances

Aucune.

## Points d'attention

- Un module qui a déjà son propre `west.yml` n'est pas encore pris en charge.
