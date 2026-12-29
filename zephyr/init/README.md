---
titre: Action zephyr/init
---

# Action zephyr/init

Crée un workspace west à partir d'un manifeste local (`west init -l`) et récupère ses projets (`west update`). Utilisée par les workflows `zephyr-application-ci`, `zephyr-driver-ci` et `delivery-zephyr`.

Fichier : `zephyr/init/action.yml` · Type : action composite

## Utilisation

```yaml
steps:
  - uses: actions/checkout@v4
    with:
      path: project
  - uses: catie-aq/workflows/zephyr/init@main
    with:
      manifest-dir: project
      token: ${{ secrets.CI_6TRON_ZEPHYR_RO }}
```

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `manifest-dir` | string | Dossier qui contient `west.yml` ; le workspace west est son dossier parent | oui | |
| `token` | string | Jeton en lecture des dépôts privés `catie-aq` du manifeste ; vide si tous les projets sont publics | non | `""` |

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

## Fonctionnement

Le job doit tourner dans un conteneur Zephyr où `west` est disponible.

1. Échec avec un message explicite si `manifest-dir` ne contient pas de `west.yml`.
2. `west init -l manifest-dir`, après suppression d'un éventuel `.west` laissé par un run précédent.
3. `west update --narrow --fetch-opt=--depth=1` dans `manifest-dir` : seules les révisions du manifeste sont téléchargées, sans historique. Le jeton passe à git par les variables `GIT_CONFIG_COUNT`, `GIT_CONFIG_KEY_0` et `GIT_CONFIG_VALUE_0` (en-tête d'authentification pour `https://github.com/`), le temps de cette seule étape : il n'est jamais écrit sur le disque.

## Dépendances

Aucune.

## Points d'attention

- Le workspace est le dossier parent de `manifest-dir` : extraire le dépôt dans un sous-dossier (`path: project`) pour que Zephyr et ses modules restent dans le workspace du job.
