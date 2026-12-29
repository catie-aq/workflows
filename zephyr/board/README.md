---
titre: Action zephyr/board
---

# Action zephyr/board

Compile, avec Twister, les tests et les exemples de Zephyr adaptés à chaque carte d'un dépôt. Utilisée par le workflow `zephyr-board-ci`.

Fichier : `zephyr/board/action.yml` · Type : action composite

## Utilisation

```yaml
steps:
  - uses: catie-aq/workflows/zephyr/manifest@main
    with:
      manifest-dir: project
      zephyr-modules: all
      boards: ""
  - uses: catie-aq/workflows/zephyr/init@main
    with:
      manifest-dir: project
  - uses: catie-aq/workflows/zephyr/board@main
    with:
      manifest-dir: project
```

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `manifest-dir` | string | Dossier du module qui contient les cartes (`boards/`), dans le workspace west | oui | |

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

## Fonctionnement

Le job doit tourner dans un conteneur Zephyr, dans un workspace créé par [`zephyr/init`](../init/README.md).

1. Liste les cartes : les champs `identifier` des fichiers Twister (`boards/**/<carte>.yaml`), cœurs et variantes compris. Échec avec un message explicite s'il n'y en a aucune.
2. `west twister` sur ces cartes, limité à une liste d'étiquettes de périphériques (`gpio`, `i2c`, `spi`, `can`…) écrite dans `board.sh`. Twister garde les tests que la carte peut faire tourner, d'après son champ `supported`. Sorties dans `$RUNNER_TEMP/twister-out`.
3. Échec si Twister n'a rien compilé pour l'une des cartes, qui est alors nommée : Twister, lui, réussit quand ses filtres écartent tout.

## Dépendances

Aucune.

## Points d'attention

- Les tests sont compilés, pas exécutés (pas de matériel ni d'émulateur).
- Une carte sans fichier Twister est ignorée. Si aucune carte du dépôt n'en a, l'action échoue.
