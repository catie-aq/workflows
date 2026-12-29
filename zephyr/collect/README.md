---
titre: Action zephyr/collect
---

# Action zephyr/collect

Rassemble les fichiers firmware d'un build Zephyr et les nomme pour une release GitHub. Utilisée par le workflow `delivery-zephyr`.

Fichier : `zephyr/collect/action.yml` · Type : action composite

## Utilisation

```yaml
steps:
  - uses: catie-aq/workflows/zephyr/build@main
    id: build
    with:
      application: project/app
      version: v1.2.3
  - uses: catie-aq/workflows/zephyr/collect@main
    id: collect
    with:
      build-dir: ${{ steps.build.outputs.build-dir }}
      application: project/app
      version: v1.2.3
```

Les fichiers sont ensuite dans `${{ steps.collect.outputs.files }}`.

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `build-dir` | string | Dossier de build, donné par [`zephyr/build`](../build/README.md) | oui | |
| `application` | string | Dossier de l'application ; son nom est celui de l'image d'un build sans sysbuild | oui | |
| `version` | string | Version publiée (`vX.Y.Z`), ajoutée à chaque nom de fichier | oui | |

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |
| `files` | Chemin absolu du dossier des fichiers, tel que le job le voit (dans le conteneur) |

## Fonctionnement

Le job doit tourner dans le conteneur Zephyr du build (Python 3 et PyYAML).

1. Les images sont celles de `<build-dir>/domains.yaml` (sysbuild). Sans ce fichier, le build a une seule image, nommée comme le dossier de l'application.
2. Pour chaque image, dans `<dossier de build de l'image>/zephyr/` : `zephyr.signed.hex` et `zephyr.signed.bin` s'il y en a, sinon `zephyr.hex` et `zephyr.bin`. Le résultat est nommé `<image>_<version>.hex`, ou `<image>_<version>.signed.hex` (de même pour `.bin`).
3. Les fichiers fusionnés `<build-dir>/merged_*.hex` sont copiés sous le nom `merged_<carte>_<version>.hex`.
4. Tout va dans `$RUNNER_TEMP/zephyr-release`, vidé au début ; la liste est affichée dans le journal.

L'action échoue si une image n'a aucun fichier `.hex` ni `.bin`, ou si deux fichiers auraient le même nom.

## Dépendances

Aucune.

## Points d'attention

- Seuls les fichiers `.hex` et `.bin` sont publiés (ni `.elf`, ni `.uf2`).
- Les dossiers des images sont lus tels que `domains.yaml` les écrit (chemins absolus) : l'action doit voir le build au même chemin que celui où il a été fait.
