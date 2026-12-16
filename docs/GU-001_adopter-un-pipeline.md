---
titre: Adopter un pipeline dans un projet
projet_id: GU-001
projet_name: Adopter un pipeline
confidentiel: Public
revision: 0.5
authors:
  - nom: Sébastien Delpeuch
    email: s.delpeuch@catie.fr
date: Décembre 2026
---

# Contexte

## Historique des versions

| Version | Date | Motif | Auteur |
| -------- | ---------------- | ------------------------------------------- | -------------------- |
| 0.1 | 09/12/2026 | Création (pilote du monorepo) | Sébastien Delpeuch |
| 0.2 | 09/12/2026 | Fiches des pipelines en REF-003 à REF-006 | Sébastien Delpeuch |
| 0.3 | 09/12/2026 | Pipeline Zephyr ci-only | Sébastien Delpeuch |
| 0.4 | 14/12/2026 | Type `ci-only` renommé `ci` | Sébastien Delpeuch |
| 0.5 | 16/12/2026 | Pipeline `pipeline-python-artifact-release` : mise en place, usage au quotidien, dépannage | Sébastien Delpeuch |

## Objet

Ce guide s'adresse au développeur d'un projet `catie-aq` qui veut sa CI, et le cas échéant sa livraison et son déploiement, sans écrire ses propres workflows. À la fin, le projet a un seul fichier, `.github/workflows/pipeline.yml`, qui appelle un pipeline de ce dépôt.

Le guide ne détaille pas toutes les entrées : elles sont dans la fiche de chaque pipeline (REF-003 à REF-006, REF-011, REF-018). Pour comprendre comment un pipeline est construit, lire REF-002.

> Pilote : les pipelines sont en statut Pilote (REF-001). Ils s'appellent en `@main`, sans version, et une modification du dépôt s'applique aussitôt aux projets. Ne les adopter qu'en accord avec les mainteneurs du dépôt.

# Choisir son pipeline

| Mon projet est… | Pipeline |
| ---------------------------------------- | -------------------- |
| un projet Python (uv ou poetry), sans livraison | `pipeline-python-ci` |
| un paquet Python (uv ou poetry) dont d'autres projets utilisent les versions | `pipeline-python-artifact-release` (REF-018) |
| un service Python en conteneur, déployé avec Helm à chaque commit de `main` | `pipeline-python-service-trunk` |
| un service en conteneur d'une autre technologie, déployé avec Helm à chaque commit de `main` | `pipeline-service-trunk` |
| une application ou un driver Zephyr, sans livraison | `pipeline-zephyr-ci` (REF-011) |
| autre chose (doc, scripts, configuration, dépôt de recherche) | `pipeline-ci` |

Les shields et cartes Zephyr, ROS, les paquets publiés sur un index et les services versionnés n'ont pas encore de pipeline : garder les workflows actuels pour l'instant. REF-001 tient la liste à jour.

# Poser le fichier du projet

Un seul fichier, `.github/workflows/pipeline.yml`. Il déclare les événements, les permissions, et appelle le pipeline avec `secrets: inherit`.

Projet Python sans livraison :

```yaml
name: pipeline
on:
  pull_request:
jobs:
  pipeline:
    uses: catie-aq/workflows/.github/workflows/pipeline-python-ci.yml@main
    with:
      tool: uv
    secrets: inherit
```

Service Python déployé avec Helm :

```yaml
name: pipeline
on:
  pull_request:
  push:
    branches: [main]
  workflow_dispatch:
permissions:
  contents: read
  packages: write
jobs:
  pipeline:
    uses: catie-aq/workflows/.github/workflows/pipeline-python-service-trunk.yml@main
    with:
      tool: uv
      release: mon-service
      namespace: mon-namespace
      environment: production
    secrets: inherit
```

Paquet Python versionné : voir « Publier des versions d'un paquet Python ».

Le pipeline lit l'événement et décide seul de ce qui tourne : le projet n'a ni condition `if:` ni bloc `concurrency` à écrire. Les anciens fichiers de CI du projet (pre-commit, tests, livraison) sont supprimés dans la même pull request.

# Prérequis

| Pour | Le projet doit avoir |
| -------------------- | ---------------------------------------- |
| Tous les pipelines | un `.pre-commit-config.yaml` à la racine, qui passe sur tout le dépôt |
| Pipelines Python | un `pyproject.toml` géré par uv (`uv.lock`) ou poetry (`poetry.lock`), avec pytest dans les dépendances de développement ; `pytest-cov` si l'entrée `coverage` est activée |
| `pipeline-python-artifact-release` | en plus, un projet qui se construit en wheel et en sdist, et les réglages de « Publier des versions d'un paquet Python » |
| `service-trunk` | un Dockerfile (racine par défaut, entrées `context` et `file` sinon) ; un chart Helm (`helm/` par défaut) qui lit l'image dans `image.repository` et `image.tag` ; l'accès au secret d'organisation `KUBECONFIG` |
| Pipeline Zephyr | application : un `west.yml` qui fixe la version de Zephyr, la clé de signature jamais dans le dépôt (secret `MCUBOOT_SIGNATURE_KEY` facultatif) ; driver : un `zephyr/module.yml` et des samples décrits par `sample.yaml` ; l'accès au secret d'organisation `CI_6TRON_ZEPHYR_RO` si le manifeste a des dépôts privés |
| Images privées | un secret de tirage du registre dans le namespace de déploiement, référencé par `imagePullSecrets` dans le chart |

# Ce qui se passe

| Événement | Pipeline `ci` | Pipeline `service-trunk` |
| -------------------- | -------------------- | ---------------------------------------- |
| Pull request | CI | CI, puis construction de l'image sans poussée |
| Nouveau commit sur la pull request | le run précédent est annulé | le run précédent est annulé |
| Push sur `main` | (non déclenché par l'exemple) | CI, image poussée avec le tag `sha-<commit>`, déploiement de ce tag |
| Lancement manuel sur `main` | | comme un push : redéploie le commit courant |
| Plusieurs push rapprochés sur `main` | | les commits passent dans l'ordre ; un commit encore en attente quand un plus récent arrive est sauté, et c'est le plus récent qui est déployé |

Une CI rouge sur `main` bloque la livraison et le déploiement.

# Publier des versions d'un paquet Python

Avec `pipeline-python-artifact-release`, personne n'édite le numéro de version. Un label sur une PR dit si elle ajoute une fonctionnalité ou casse l'usage actuel ; sans label, le pipeline lui donne `patch`, une correction. Un outil, tagpr, en déduit le prochain numéro et tient à jour une PR de release. La version sort quand l'équipe fusionne cette PR.

## Mettre en place

À faire une fois par dépôt.

1. Demander à un propriétaire de l'organisation :
   - d'installer l'App SONU PR Bot sur le dépôt, avec `contents` et `pull requests` en écriture et `issues` en lecture ;
   - de partager avec le dépôt la variable `SONU_PR_BOT_CLIENT_ID` et le secret `SONU_PR_BOT_PRIVATE_KEY`.

2. Si le projet a déjà publié des versions, vérifier que la version actuelle a un tag `X.Y.Z`, sans `v`. Sinon, le poser sur le commit de cette version :

   ```bash
   git tag 1.6.0 <commit>
   git push origin 1.6.0
   ```

   Les numéros partent de ce tag. Un tag `v1.6.0` n'est pas reconnu. Sans aucun tag `X.Y.Z`, la première release porte la version écrite dans `pyproject.toml`.

3. Vérifier `pyproject.toml` : `version = "X.Y.Z"`, sans `dynamic = ["version"]`, et placée avant les dépendances et `[build-system]`. tagpr remplace la première occurrence du numéro dans le fichier. Avec uv, lancer `uv lock` et commiter `uv.lock`.

4. Sur une branche, poser ce fichier dans `.github/workflows/pipeline.yml`, avec la branche par défaut du dépôt dans `branches`, et supprimer les anciens workflows de CI, de tag et de publication :

   ```yaml
   name: pipeline
   on:
     pull_request:
       types: [opened, synchronize, reopened, labeled, unlabeled]
     push:
       branches: [main]
     workflow_dispatch:
   permissions:
     contents: read
     pull-requests: write
   jobs:
     pipeline:
       uses: catie-aq/workflows/.github/workflows/pipeline-python-artifact-release.yml@main
       with:
         tool: uv
       secrets: inherit
   ```

   `pull-requests: write` sert à poser les labels des PR. Sans cette ligne, GitHub refuse de démarrer le run.

5. Ouvrir la PR. Le pipeline lui donne le label `patch`.

6. Protéger la branche par défaut : activer « Require status checks to pass before merging » et « Require branches to be up to date before merging », en exigeant les checks des jobs `labels`, `test` et `build`. Sans cette règle, une PR fusionnée juste avant la release peut y entrer avec un numéro trop bas.

7. Fusionner. Le premier run de la branche par défaut crée dans le dépôt les labels `major`, `minor`, `patch` et `prerelease` qui manquent, puis tagpr ouvre la première PR de release. Elle ajoute au dépôt `CHANGELOG.md` et `.github/release.yml` s'ils n'existent pas.

## Donner un label à une PR

Le pipeline pose `patch` sur une PR sans label de niveau. Changer ce label seulement si la PR mérite un autre niveau :

- pour monter le niveau, ajouter `minor` ou `major` ; le pipeline retire `patch` ;
- pour le baisser, retirer d'abord le label le plus haut. S'il reste, il l'emporte, et le pipeline retire l'autre.

| Label | Quand | Après `1.6.0` |
| -------------- | ---------------------------------------- | ------------ |
| `major` | le changement casse l'usage actuel | `2.0.0` |
| `minor` | une fonctionnalité s'ajoute | `1.7.0` |
| `patch`, par défaut | un défaut est corrigé, ou rien ne change pour l'utilisateur (doc, CI, refactor) | `1.6.1` |

Le label le plus fort des PR fusionnées depuis la dernière release l'emporte. Une PR de Dependabot compte comme `patch`, quels que soient ses labels. Le pipeline ne peut pas écrire sur une PR de Dependabot ou de fork : le label n'y apparaît pas, et un message du run le dit.

Le titre de la PR devient une ligne du changelog et des notes de la release : l'écrire pour ceux qui utilisent le paquet.

## Sortir une version

1. Attendre la fin du dernier run de la branche par défaut, qui met la PR de release à jour. Ne pas utiliser le bouton « Update branch » de cette PR : il ajoute les derniers commits sans recalculer le numéro.
2. Ouvrir la PR de release (`Release X.Y.Z`, label `tagpr`) et vérifier le numéro dans son titre : c'est là que se voit un `minor` ou un `major` oublié. S'il est faux, suivre « Corriger un mauvais label ». La description de la PR liste les changements par niveau et rappelle les points à vérifier. Relire aussi la section du `CHANGELOG.md`.
3. Corriger le changelog si besoin, par un commit sur la branche de la PR, juste avant de fusionner : la mise à jour suivante efface cette correction. Les notes de la release GitHub ne reprennent pas ce fichier ; elles viennent des titres des PR.
4. Fusionner. Le run teste et construit le paquet, pose le tag, crée la release GitHub avec la wheel et le sdist, et supprime les pré-versions de numéro inférieur ou égal.

Rien n'oblige à fusionner la PR de release tout de suite : elle suit les fusions suivantes.

## Demander une pré-version

Pour essayer un changement avant de le fusionner, ajouter le label `prerelease` à sa PR. Le run publie une pré-release GitHub, par exemple `1.7.0.dev57` pour une PR `minor`, où 57 est le numéro du run. Pour une PR `patch`, ce serait `1.6.1.dev57`. Chaque nouveau commit en publie une autre, et un changement de niveau aussi. Retirer `prerelease` pour arrêter.

Le numéro ne tient compte que du label de cette PR, pas des PR déjà fusionnées. Une PR de fork ou de Dependabot ne peut pas publier de pré-version.

## Corriger un mauvais label

Un label oublié se corrige de la même façon. Avant la fusion, changer le label suffit (« Donner un label à une PR »). Après la fusion, tant que la version n'est pas sortie :

1. Changer le label sur la PR fusionnée, de la même façon.
2. Si le niveau baisse, retirer aussi `tagpr:major` ou `tagpr:minor` de la PR de release. tagpr ajoute ces labels mais ne les retire pas.
3. Dans l'onglet Actions, lancer Run workflow sur la branche par défaut. La PR de release est recalculée : vérifier le numéro de son titre avant de la fusionner.

Une fois la version publiée, corriger le label ne change plus rien.

## Quand une release ne sort pas

Si la CI ou la construction échoue après la fusion de la PR de release, aucun tag n'est posé et rien n'est publié.

- Panne passagère : relancer les jobs en échec.
- Défaut du code : fusionner une PR qui le corrige. La PR de release se rouvre toute seule. `CHANGELOG.md` y contient une section en double, celle de la release qui n'est pas sortie : la retirer juste avant de fusionner.

Constaté le 16/12/2026 : après une construction en échec, la PR de release s'est rouverte à la fusion du correctif, avec la section en double.

Si le tag est posé mais que les fichiers manquent dans la release GitHub, relancer les jobs en échec. Constaté le 16/12/2026 : le run relancé ajoute le fichier manquant et ne touche pas aux autres.

| Message ou job en échec | Que faire |
| ---------------------------------------- | ------------------------------------------------------------ |
| Le run ne démarre pas, erreur de permissions | ajouter `pull-requests: write` aux `permissions` du fichier du projet |
| Un label ajouté ou retiré ne lance aucun run | vérifier la ligne `types:` du fichier du projet |
| « the labels cannot be changed » (simple notice) | rien : PR de fork ou de Dependabot, le niveau compte quand même |
| `version / labels` : « already exists on another commit » | pousser un nouveau commit |
| « The secret SONU_PR_BOT_PRIVATE_KEY is empty » | étape 1 de la mise en place, et `secrets: inherit` dans le fichier du projet. Sur une PR de fork ou de Dependabot, retirer `prerelease` |
| « No token for the App SONU PR Bot » | étape 1 : App installée sur le dépôt, variable partagée |
| `ci / lint` échoue sur la PR de release | un hook pre-commit corrige `CHANGELOG.md` ou `.github/release.yml` : les exclure de ce hook |
| `ci / test` échoue sur `uv sync --locked` | lancer `uv lock` et commiter `uv.lock` |
| `delivery / build` échoue sur une PR | lancer `uv build` ou `poetry build` en local, corriger avant la fusion |

# Quand ça échoue

| Job en échec | Où regarder | Cause fréquente |
| -------------------- | ---------------------------------------- | ---------------------------------------- |
| `ci / lint` ou `ci / pre-commit` | diff affiché par pre-commit | fichier non formaté, fin de ligne, hook mis à jour ; lancer `pre-commit run --all-files` en local |
| `ci / test` | sortie de pytest | test rouge, pytest absent des dépendances de développement, `tool` ne correspond pas au lockfile |
| `version / …`, `delivery / build`, `publish / publish` | message d'erreur du job | voir « Quand une release ne sort pas » |
| `delivery / docker` | sortie de la construction | Dockerfile cassé ; `denied` à la poussée : `packages: write` manque dans le fichier du projet |
| `deploy / deploy` | étape Diagnose du job et résumé du run | `ImagePullBackOff` (dépôt d'image, tag, secret de tirage), pod qui plante au démarrage, délai dépassé |

En cas d'échec du déploiement, le workflow relève l'état de la release (pods non prêts, événements, logs si le projet est privé) puis revient tout seul à la dernière révision réussie. Le service reste sur l'ancienne version.

Si le run a été annulé à la main pendant le déploiement, la release peut rester en `pending-upgrade` : les déploiements suivants échouent tant que quelqu'un n'a pas lancé `helm rollback <release> -n <namespace>`.

Message « Empty kubeconfig » : le secret d'organisation `KUBECONFIG` n'est pas accessible au projet ; demander l'accès à un administrateur de l'organisation.
