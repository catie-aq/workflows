---
titre: Action zephyr/manifest
---

# Action zephyr/manifest

Écrit le `west.yml` qui sert à tester un module Zephyr (driver, carte ou shield) avec Zephyr et les cartes 6TRON. Utilisée par les workflows `zephyr-driver-ci`, `zephyr-board-ci` et `zephyr-shield-ci`.

Fichier : `zephyr/manifest/action.yml` · Type : action composite

## Utilisation

```yaml
steps:
  - uses: actions/checkout@v4
    with:
      path: project
  - uses: catie-aq/workflows/zephyr/manifest@v1
    with:
      manifest-dir: project
      boards: zest_core_stm32l4a6rg
  - uses: catie-aq/workflows/zephyr/init@v1
    with:
      manifest-dir: project
```

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `manifest-dir` | string | Dossier du module (avec `zephyr/module.yml`), où `west.yml` est écrit | oui | |
| `zephyr-modules` | string | Modules Zephyr à importer en plus de `cmsis` et `cmsis_6`, séparés par des virgules ; `all` pour tous les modules, sauf les HAL des fabricants sans carte 6TRON | non | `hal_stm32` |
| `boards` | string | Cartes à importer du manifeste 6TRON, séparées par des virgules (ce qui suit un `/` est ignoré) ; vide pour aucune | non | `zest_core_stm32l4a6rg` |
| `zephyr-revision` | string | Révision de Zephyr (tag ou branche) ; vide pour celle de l'image | non | `""` |
| `dependencies` | string | Autres dépôts `catie-aq` à récupérer sur `main`, noms séparés par des virgules ; vide pour aucun | non | `""` |

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

## Fonctionnement

Le job doit tourner dans une image `ghcr.io/catie-aq/zephyr_docker` : les versions viennent de sa variable `WORKSPACE_VERSION`, de la forme `vX.Y.Z+AAAAMM`.

1. Échec avec un message explicite si `manifest-dir` n'a pas de `zephyr/module.yml`, s'il a déjà un `west.yml`, si l'image n'a pas de `WORKSPACE_VERSION` valide, ou si `zephyr-revision` ou `dependencies` contient autre chose qu'une révision ou des noms de dépôts.
2. Écrit `manifest-dir/west.yml` : Zephyr à `vX.Y.Z` avec `cmsis`, `cmsis_6` et `zephyr-modules` (ou, avec `all`, tous ses modules sauf une liste de HAL écrite dans l'action) ; `catie-aq/zephyr_6tron-manifest` à `vX.Y.Z+AAAAMM`, limité à `6tron_connector` et aux cartes de `boards` ; chaque dépôt de `dependencies` sur `main`, dans `6tron/dependencies/<dépôt>`. `zephyr-revision` remplace `vX.Y.Z`, sans changer le manifeste 6TRON. Les révisions sont affichées dans le log.

Le module testé ne figure pas dans le manifeste : c'est le dossier extrait, qui devient le dépôt de manifeste du workspace (`west init -l`). Zephyr le trouve comme module grâce à son `zephyr/module.yml`, au commit du run.

## Dépendances

Aucune.

## Points d'attention

- Un module qui a déjà son propre `west.yml` n'est pas encore pris en charge.
- Une dépendance qui n'a pas de branche `main`, ou un dépôt privé sans le jeton de `zephyr/init`, fait échouer `west update`.
- `WORKSPACE_VERSION` est le tag de `catie-aq/6tron_zephyr-workspace`, qui épingle Zephyr et le manifeste 6TRON. La déduction repose sur une convention de nommage entre ces dépôts, pas sur la construction de l'image. Constaté le 09/12/2026 : l'image `v4.4.0-202605-ci` porte `v4.4.0+202605`, et le workspace à ce tag épingle Zephyr `v4.4.0` et le manifeste 6TRON `v4.4.0+202605` ; l'image `v4.5.0-202611-ci` porte `v4.5.0+202611`, tag présent dans le manifeste 6TRON mais pas dans le workspace.
