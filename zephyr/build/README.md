---
titre: Action zephyr/build
---

# Action zephyr/build

Compile une application Zephyr avec `west build`, en gérant la clé de signature MCUboot. Utilisée par les workflows `zephyr-application-ci` et `delivery-zephyr`.

Fichier : `zephyr/build/action.yml` · Type : action composite

## Utilisation

```yaml
steps:
  - uses: catie-aq/workflows/zephyr/build@v1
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
| `sysbuild` | string | `true` pour compiler avec sysbuild (MCUboot, cœur radio) ; `false` laisse le choix au SDK du workspace, et le nRF Connect SDK utilise sysbuild sans qu'on le demande ; toute autre valeur est refusée | non | `false` |
| `signing-key` | string | Contenu PEM de la clé de signature MCUboot ; vide pour la clé de développement de MCUboot | non | `""` |
| `version` | string | Version publiée (`vX.Y.Z`, le `v` est facultatif), refusée si `<application>/VERSION` ne la porte pas ; vide pour aucun contrôle | non | `""` |
| `require-signing-key` | string | `true` pour refuser un build dont les images MCUboot ne sont pas signées avec `signing-key`, `false` pour aucun contrôle ; toute autre valeur est refusée | non | `false` |

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |
| `build-dir` | Chemin absolu du dossier de build, tel que le job le voit (dans le conteneur) |

## Fonctionnement

Le job doit tourner dans un conteneur Zephyr, dans un workspace créé par [`zephyr/init`](../init/README.md).

1. Échec si `require-signing-key` ou `sysbuild` ne vaut ni `true` ni `false`. Puis les contrôles d'une release, avant tout appel à `west` :
   - `version` : `<application>/VERSION` doit porter la même version dans `VERSION_MAJOR`, `VERSION_MINOR` et `PATCHLEVEL` (chiffres comparés comme du texte). `EXTRAVERSION` n'est pas comparée. Un fichier absent ou incomplet est refusé ;
   - `require-signing-key` à `true` : sans `signing-key`, le build est refusé quand `<application>/sysbuild.conf` active MCUboot (`SB_CONFIG_BOOTLOADER_MCUBOOT=y`) sans `SB_CONFIG_BOOT_SIGNATURE_TYPE_NONE=y`.
2. `west blobs fetch` si `blobs` est donné.
3. `west build --pristine always` depuis le dossier de l'application, dans `$RUNNER_TEMP/zephyr-build`, avec `--board` si `board` est donné.
4. `--sysbuild` est ajouté si `sysbuild` vaut `true`. Sinon, rien n'est passé et le SDK décide : Zephyr compile l'application seule, le nRF Connect SDK passe par sysbuild. Si l'application a un `sysbuild.conf`, la clé est réglée dans tous les cas (un build sans sysbuild ignore ce réglage) :
   - si `signing-key` est donné, la clé est écrite dans `$RUNNER_TEMP` (droits 600, supprimée à la fin de l'étape) et passée par `-DSB_CONFIG_BOOT_SIGNATURE_KEY_FILE` ;
   - sinon, si `<application>/sysbuild.conf` déclare `SB_CONFIG_BOOT_SIGNATURE_KEY_FILE`, la clé de développement de MCUboot du type déclaré (`SB_CONFIG_BOOT_SIGNATURE_TYPE_ECDSA_P256`, `_ED25519`, RSA par défaut) la remplace ;
   - sinon, la configuration de l'application s'applique telle quelle.
5. Une notice signale un `sysbuild.conf` que le build n'a pas utilisé.
6. Si `require-signing-key` vaut `true`, contrôle de chaque image construite, dans son `zephyr/.config`. Le fichier de clé doit être celui de `signing-key` :
   - pour une image lancée par MCUboot (`CONFIG_BOOTLOADER_MCUBOOT=y`), sauf avec `CONFIG_MCUBOOT_GENERATE_UNSIGNED_IMAGE=y` ;
   - pour MCUboot lui-même (`CONFIG_MCUBOOT=y`), sauf avec `CONFIG_BOOT_SIGNATURE_TYPE_NONE=y`.

   Sinon, l'action échoue en nommant l'image et ne donne pas `build-dir`. Elle échoue aussi si elle ne trouve aucun `.config`.

## Dépendances

Aucune.

## Points d'attention

- Seul `<application>/sysbuild.conf` est lu pour détecter la clé déclarée ; une déclaration placée ailleurs (fichier par carte) n'est pas vue.
- `signing-key` ne sert qu'à un build avec sysbuild. Si MCUboot est activé par `prj.conf` ou par la carte, sans `sysbuild.conf` ou sans sysbuild, une release est refusée après la compilation, même avec une clé : activer MCUboot dans `<application>/sysbuild.conf` et poser `sysbuild: true`.
- Le contrôle de `version` accepte `VERSION_MAJOR=1`, mais le CMake de Zephyr demande `VERSION_MAJOR = 1`, avec les espaces, et une ligne `VERSION_TWEAK`.
