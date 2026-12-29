---
titre: Workflow delivery-zephyr
projet_id: REF-028
projet_name: Workflow delivery-zephyr
confidentiel: Public
revision: 0.2
authors:
  - nom: Sébastien Delpeuch
    email: s.delpeuch@catie.fr
date: Décembre 2026
---

# Contexte

## Historique des versions

| Version | Date | Motif | Auteur |
| -------- | ---------------- | ------------------------------------------- | -------------------- |
| 0.1 | 22/12/2026 | Création | Sébastien Delpeuch |
| 0.2 | 29/12/2026 | Workflow essayé dans GitHub Actions | Sébastien Delpeuch |

## Objet

Workflow de la phase `delivery`, thématique Zephyr : construit le firmware d'une release avec la clé de signature du projet, nomme les fichiers et les garde comme artefact du run. Il ne pose aucun tag et ne publie rien : [`version-publish`](REF-017_version-publish.md) le fait ensuite. Il est appelé par [`pipeline-zephyr-artifact-release`](REF-027_pipeline-zephyr-artifact-release.md).

Fichier : `.github/workflows/delivery-zephyr.yml` · Déclencheur : `workflow_call` · Runner : `sonu-github-arc`

# Utilisation

```yaml
jobs:
  delivery:
    uses: catie-aq/workflows/.github/workflows/delivery-zephyr.yml@main
    with:
      application: app
      version: v1.2.3
      commit: ${{ github.sha }}
    secrets:
      CI_6TRON_ZEPHYR_RO: ${{ secrets.CI_6TRON_ZEPHYR_RO }}
      MCUBOOT_SIGNATURE_KEY: ${{ secrets.MCUBOOT_SIGNATURE_KEY }}
```

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `working-directory` | string | Dossier du projet Zephyr, relatif à la racine | non | `.` |
| `zephyr-image` | string | Image du conteneur de build (SDK Zephyr et west) | non | `ghcr.io/catie-aq/zephyr_docker:v4.4.0-202605-ci` |
| `application` | string | Dossier de l'application, relatif à `working-directory` | oui | |
| `board` | string | Carte cible ; vide pour la carte fixée par l'application | non | `""` |
| `blobs` | string | Module dont les blobs binaires sont récupérés avant le build ; vide pour aucun | non | `""` |
| `version` | string | Version publiée (`vX.Y.Z`), que porte le fichier `VERSION` de l'application | oui | |
| `commit` | string | Commit à construire | oui | |

# Secrets

| Nom | Description | Requis |
| ------------ | ---------------------------------------- | ----- |
| `CI_6TRON_ZEPHYR_RO` | Jeton en lecture seule des dépôts privés `catie-aq` du manifeste west ; secret d'organisation | non |
| `MCUBOOT_SIGNATURE_KEY` | Clé de signature MCUboot (PEM) de la release ; requise si l'application signe avec MCUboot | non |

# Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |
| `artifact` | Nom de l'artefact du run, `firmware-<version>` |

# Fonctionnement

Job `build` (runner `sonu-github-arc`, conteneur `zephyr-image`, utilisateur root sans `--privileged`, délai de 60 minutes, permission `contents: read`) :

1. `actions/checkout@v4` au commit `commit`, dans `project/`, sans garder le jeton GitHub.
2. L'action [`zephyr/init`](../zephyr/init/README.md) crée le workspace west.
3. L'action [`zephyr/build`](../zephyr/build/README.md) compile l'application avec la clé du projet, `version` et `require-signing-key`. Elle s'arrête avant de compiler si `VERSION` ne porte pas la version demandée, ou si `sysbuild.conf` active MCUboot sans que la clé soit donnée. Après la compilation, elle vérifie dans la configuration de chaque image que MCUboot utilise la clé du projet, et s'arrête sinon.
4. L'action [`zephyr/collect`](../zephyr/collect/README.md) rassemble les fichiers et les nomme.
5. `actions/upload-artifact@v4` : artefact `firmware-<version>`, gardé 7 jours, remplacé à la relance. Le job échoue sans fichier.

# Dépendances

- `catie-aq/workflows/zephyr/init@main`
- `catie-aq/workflows/zephyr/build@main`
- `catie-aq/workflows/zephyr/collect@main`
- `actions/checkout@v4`, `actions/upload-artifact@v4`

# Tests

`internal.yml` appelle ce workflow sur l'application simple de `zephyr/fixtures/application` en version `v1.2.3`, puis vérifie que l'artefact contient les deux fichiers attendus. Une clé créée pendant un run ne peut pas être passée à un workflow comme secret : la signature est testée par le job `zephyr-release-actions`, sur les actions de la branche.

Constaté les 22 et 29/12/2026, dans GitHub Actions : l'application simple dans `internal.yml`, et une application signée depuis un dépôt d'essai, avec les refus attendus (REF-027, Tests).

# Points d'attention

- La clé de production est lue pendant le build : le code du commit construit (CMake, Kconfig) peut y accéder. N'appeler ce workflow que sur un commit relu.
- Une image laissée sans signature exprès (`SB_CONFIG_BOOT_SIGNATURE_TYPE_NONE=y`) est acceptée et publiée telle quelle.
- Les actions de ce dépôt sont référencées sur `@main`, pas au commit du workflow (REF-002, Résolution des appels et versions).
