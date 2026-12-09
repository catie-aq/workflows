---
titre: Action zephyr/build
---

# Action zephyr/build

Compile une application Zephyr avec `west build`, en gérant la clé de signature MCUboot. Utilisée par le workflow `zephyr-application-ci`.

Fichier : `zephyr/build/action.yml` · Type : action composite

## Utilisation

```yaml
steps:
  - uses: catie-aq/workflows/zephyr/build@main
    with:
      application: project/app
      board: zest_core_stm32l4a6rg
      signing-key: ${{ secrets.MCUBOOT_SIGNATURE_KEY }}
```

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `application` | string | Dossier de l'application, dans le workspace west | oui | |
| `board` | string | Carte cible ; vide pour la carte fixée par l'application | non | `""` |
| `blobs` | string | Module dont les blobs binaires sont récupérés avant le build (`west blobs fetch`) ; vide pour aucun | non | `""` |
| `signing-key` | string | Contenu PEM de la clé de signature MCUboot ; vide pour la clé de développement de MCUboot | non | `""` |

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

## Fonctionnement

Le job doit tourner dans un conteneur Zephyr, dans un workspace créé par [`zephyr/init`](../init/README.md).

1. `west blobs fetch` si `blobs` est donné.
2. `west build --pristine always` depuis le dossier de l'application, dans `$RUNNER_TEMP/zephyr-build`, avec `--board` si `board` est donné.
3. Si l'application a un `sysbuild.conf`, le build passe par sysbuild (`--sysbuild`, MCUboot compris) ; sinon, l'application est compilée seule. Avec sysbuild :
   - si `signing-key` est donné, la clé est écrite dans `$RUNNER_TEMP` (droits 600, supprimée à la fin de l'étape) et passée par `-DSB_CONFIG_BOOT_SIGNATURE_KEY_FILE` ;
   - sinon, si `<application>/sysbuild.conf` déclare `SB_CONFIG_BOOT_SIGNATURE_KEY_FILE`, la clé de développement de MCUboot du type déclaré (`SB_CONFIG_BOOT_SIGNATURE_TYPE_ECDSA_P256`, `_ED25519`, RSA par défaut) la remplace ;
   - sinon, la configuration de l'application s'applique telle quelle.

## Dépendances

Aucune.

## Points d'attention

- Seul `<application>/sysbuild.conf` est lu pour détecter la clé déclarée ; une déclaration placée ailleurs (fichier par carte) n'est pas vue.
