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
| 0.2 | 17/12/2026 | Pipelines `pipeline-zephyr-ci` et `pipeline-python-artifact-release` ; `service-trunk` : chart tiers sans image, secrets applicatifs, dépôt qui ne contient qu'un chart | Sébastien Delpeuch |
| 0.3 | 22/12/2026 | Pipelines `pipeline-docker-artifact-trunk`, `pipeline-doc-artifact-trunk`, `pipeline-ros-ci` et `pipeline-zephyr-artifact-release` ; cartes et shields Zephyr | Sébastien Delpeuch |
| 0.4 | 29/12/2026 | Préparation de la `v1` : appels des actions au commit du workflow, projets en `@v1` | Sébastien Delpeuch |
| 0.5 | 31/12/2026 | Pipeline `pipeline-docker-artifact-release` : publier des versions d'une image Docker | Sébastien Delpeuch |

## Objet

Ce guide s'adresse au développeur d'un projet `catie-aq` qui veut sa CI, et le cas échéant sa livraison et son déploiement, sans écrire ses propres workflows. À la fin, le projet a un seul fichier, `.github/workflows/pipeline.yml`, qui appelle un pipeline de ce dépôt.

Le guide ne détaille pas toutes les entrées : elles sont dans la fiche de chaque pipeline (REF-003 à REF-006, REF-011, REF-018, REF-020, REF-021, REF-023, REF-027, REF-030). Pour comprendre comment un pipeline est construit, lire REF-002.

> Les pipelines s'appellent en `@v1` : les corrections et les ajouts compatibles arrivent sans rien changer au projet, un changement incompatible sort en `v2`. REF-001 donne le statut de chaque pipeline. Prévenir les mainteneurs du dépôt avant d'en adopter un.

# Choisir son pipeline

| Mon projet est… | Pipeline |
| ---------------------------------------- | -------------------- |
| un projet Python (uv ou poetry), sans livraison | `pipeline-python-ci` |
| un paquet Python (uv ou poetry) dont d'autres projets utilisent les versions | `pipeline-python-artifact-release` (REF-018) |
| un service Python en conteneur, déployé avec Helm à chaque commit de `main` | `pipeline-python-service-trunk` |
| un service en conteneur d'une autre technologie, déployé avec Helm à chaque commit de `main` | `pipeline-service-trunk` |
| un logiciel tiers installé par un chart Helm, sans image à construire | `pipeline-service-trunk` avec `build-image: false` (REF-005) |
| une image Docker utilisée par d'autres projets, que ce dépôt ne déploie pas, publiée à chaque push sur `main` | `pipeline-docker-artifact-trunk` (REF-020) |
| une image Docker publiée avec un numéro de version | `pipeline-docker-artifact-release` (REF-030) |
| une application, un driver, une carte ou un shield Zephyr, sans livraison | `pipeline-zephyr-ci` (REF-011) |
| une application Zephyr dont le firmware est publié avec un numéro de version | `pipeline-zephyr-artifact-release` (REF-027) |
| un dépôt de documents Markdown à compiler en PDF | `pipeline-doc-artifact-trunk` (REF-021) |
| un projet ROS 2, sans livraison | `pipeline-ros-ci` (REF-023) |
| autre chose (doc sans PDF, scripts, configuration, dépôt de recherche) | `pipeline-ci` |

ROS 1, les paquets ROS versionnés, les paquets publiés sur un index et les services versionnés n'ont pas encore de pipeline : garder les workflows actuels pour l'instant. REF-001 tient la liste à jour.

# Poser le fichier du projet

Un seul fichier, `.github/workflows/pipeline.yml`. Il déclare les événements, les permissions, et appelle le pipeline avec `secrets: inherit` (inutile pour `pipeline-docker-artifact-trunk`, qui ne lit aucun secret).

Projet Python sans livraison :

```yaml
name: pipeline
on:
  pull_request:
jobs:
  pipeline:
    uses: catie-aq/workflows/.github/workflows/pipeline-python-ci.yml@v1
    with:
      tool: uv
    secrets: inherit
```

Service Python déployé avec Helm, sans secret applicatif :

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
    uses: catie-aq/workflows/.github/workflows/pipeline-python-service-trunk.yml@v1
    with:
      tool: uv
      release: mon-service
      namespace: mon-namespace
      environment: production
    secrets: inherit
```

Logiciel tiers installé par un chart Helm distant, sans image :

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
    uses: catie-aq/workflows/.github/workflows/pipeline-service-trunk.yml@v1
    with:
      build-image: false
      release: mon-service
      namespace: mon-namespace
      chart: mon-chart
      chart-repository: https://charts.example.org
      chart-version: 1.2.3
      values-file: values.yaml
    secrets: inherit
```

Dépôt qui ne contient que son propre chart, à la racine : même fichier, avec ces entrées.

```yaml
    with:
      build-image: false
      release: mon-service
      namespace: mon-namespace
      chart: .
```

Les values du chart (`values.yaml`) sont lues sans `values-file`. Un tel dépôt n'a souvent pas de configuration pre-commit, que le pipeline exige : voir « Prérequis ».

`packages: write` reste demandé sans image, car GitHub contrôle les permissions de la livraison même quand elle est sautée. `chart` peut aussi être une adresse `oci://` : `chart-repository` est alors vide. Un chart distant exige toujours `chart-version`. Un projet qui a des secrets applicatifs ne peut pas écrire `secrets: inherit` : voir « Passer des secrets à l'application ».

Paquet Python versionné : voir « Publier des versions d'un paquet Python ». Firmware Zephyr versionné : voir « Publier un firmware Zephyr ». Image Docker utilisée par d'autres projets : voir « Publier une image sans la déployer ». Image Docker versionnée : voir « Publier des versions d'une image Docker ».

Le pipeline lit l'événement et décide seul de ce qui tourne : le projet n'a ni condition `if:` ni bloc `concurrency` à écrire. Les anciens fichiers de CI du projet (pre-commit, tests, livraison) sont supprimés dans la même pull request.

# Prérequis

| Pour | Le projet doit avoir |
| -------------------- | ---------------------------------------- |
| Tous les pipelines | un `.pre-commit-config.yaml` à la racine, qui passe sur tout le dépôt |
| Pipelines Python | un `pyproject.toml` géré par uv (`uv.lock`) ou poetry (`poetry.lock`), avec pytest dans les dépendances de développement ; `pytest-cov` si l'entrée `coverage` est activée |
| `pipeline-python-artifact-release` | en plus, un projet qui se construit en wheel et en sdist, et les réglages de « Publier des versions d'un paquet Python » |
| `service-trunk` avec image | un Dockerfile (racine par défaut, entrées `context` et `file` sinon) ; un chart Helm (`helm/` par défaut) qui lit l'image dans `image.repository` et `image.tag` ; l'accès au secret d'organisation `KUBECONFIG` |
| `service-trunk` sans image (`build-image: false`) | un chart du dépôt, ou un chart distant (`chart-repository` et `chart-version`, ou `oci://` et `chart-version`) ; l'accès au secret d'organisation `KUBECONFIG` ; `packages: write` dans les permissions |
| `service-trunk` avec secrets applicatifs | un `templates/secret.yaml` dans le chart, un secret GitHub du dépôt par valeur, et la liste explicite `KUBECONFIG` et `values` dans le fichier du projet |
| `pipeline-docker-artifact-trunk` | un Dockerfile (racine par défaut, entrées `context` et `file` sinon) ; `packages: write` dans les permissions ; pour tester l'image, un fichier Compose avec un `healthcheck` |
| `pipeline-docker-artifact-release` | en plus, `pull-requests: write` dans les permissions, et les réglages de « Publier des versions d'une image Docker » |
| `pipeline-doc-artifact-trunk` | des fichiers `.md` placés directement dans un dossier (`src` par défaut, entrée `source-directory` sinon), chacun avec le frontmatter du modèle de documents CATIE ; le `.pre-commit-config.yaml` commun à tous les pipelines |
| Pipeline Zephyr | application : un `west.yml` qui fixe la version de Zephyr, la clé de signature jamais dans le dépôt (secret `MCUBOOT_SIGNATURE_KEY` facultatif) ; driver : un `zephyr/module.yml` et des samples décrits par `sample.yaml` ; carte ou shield : un `zephyr/module.yml` qui déclare `board_root`, et les fichiers habituels dans `boards/` ; l'accès au secret d'organisation `CI_6TRON_ZEPHYR_RO` si le manifeste a des dépôts privés |
| `pipeline-zephyr-artifact-release` | en plus d'une application Zephyr, un fichier `VERSION` dans son dossier, le secret `MCUBOOT_SIGNATURE_KEY` si elle signe avec MCUboot, et les réglages de « Publier un firmware Zephyr » |
| `pipeline-ros-ci` | des paquets ROS 2 avec leur `package.xml` ; le `.pre-commit-config.yaml` commun à tous les pipelines ; pour des dépendances dans des dépôts privés, un fichier `.repos` et l'accès au secret d'organisation `CI_ROS_RO` |
| Images privées | un secret de tirage du registre dans le namespace de déploiement, référencé par `imagePullSecrets` dans le chart |

Configuration pre-commit de départ pour un dépôt qui ne contient qu'un chart, à poser dans `.pre-commit-config.yaml` :

```yaml
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v6.0.0
    hooks:
      - id: check-case-conflict
      - id: check-merge-conflict
      - id: check-yaml
        exclude: ^templates/
      - id: end-of-file-fixer
      - id: trailing-whitespace
```

Les templates Helm sont exclus de `check-yaml`, car ils ne sont du YAML qu'une fois rendus ; si le chart est dans `helm/`, écrire `^helm/templates/`. Lancer `pre-commit run --all-files` avant d'ouvrir la pull request : le premier passage corrige souvent des fins de ligne.

# Ce qui se passe

| Événement | Pipeline `ci` | Pipeline `service-trunk` |
| -------------------- | -------------------- | ---------------------------------------- |
| Pull request | CI | CI et vérification du chart en parallèle, puis construction de l'image sans poussée (sautée avec `build-image: false`) |
| Nouveau commit sur la pull request | le run précédent est annulé | le run précédent est annulé |
| Push sur `main` | (non déclenché par l'exemple) | CI et vérification du chart, image poussée avec le tag `sha-<commit>`, déploiement de ce tag. Avec `build-image: false` : pas d'image, déploiement du chart tel que ses values le décrivent |
| Lancement manuel sur `main` | | comme un push : redéploie le commit courant |
| Plusieurs push rapprochés sur `main` | | les commits passent dans l'ordre ; un commit encore en attente quand un plus récent arrive est sauté, et c'est le plus récent qui est déployé |

La vérification du chart est le job `chart` : il rend le chart avec `helm template`, sans accès au cluster, avec les mêmes options et les mêmes values que le déploiement. Il attrape un chart cassé, un fichier de values absent ou une version introuvable avant la fusion. Il ne voit pas ce que seul le cluster connaît : un type d'objet inconnu de lui, un champ qu'il refuse, une application qui ne démarre pas. Pour un projet avec image, il utilise le tag `sha-<commit>` et le nom d'image du chart.

Une CI ou un chart rouge sur `main` bloque la livraison et le déploiement.

`pipeline-docker-artifact-trunk` lance la CI, construit l'image et la démarre si le projet a un fichier de test. Sur `main`, il la publie ensuite. Un nouveau commit sur une pull request annule le run précédent. Sur `main`, aucun run n'est annulé ni sauté : chaque push donne son image. `pipeline-docker-artifact-release` fait de même, et tient en plus une PR de release. Ses runs sur `main` passent l'un après l'autre.

# Passer des secrets à l'application

Un service a souvent besoin de mots de passe ou de clés, qu'il lit dans son environnement. Les valeurs vivent dans les secrets GitHub du dépôt, la CI les passe à Helm, et le chart les écrit dans un `Secret` Kubernetes que l'application lit. Rien n'est écrit en clair dans le dépôt.

## Créer les secrets GitHub

Dans le dépôt, Settings, Secrets and variables, Actions : un secret par valeur (`DB_PASSWORD`, `OAUTH_CLIENT_SECRET`). Un secret défini dans un environment GitHub n'est pas lisible ici : le bloc de values est composé par le job du projet, qui n'a pas d'environment. Les secrets du dépôt ou de l'organisation suffisent.

## Côté chart

Le chart reçoit les valeurs dans une table `secret` de ses values et en fait un `Secret`.

`helm/values.yaml` :

```yaml
secret: {}
```

`helm/templates/secret.yaml` :

```yaml
{{- if .Values.secret }}
apiVersion: v1
kind: Secret
metadata:
  name: {{ .Release.Name }}
type: Opaque
stringData:
  {{- range $key, $value := .Values.secret }}
  {{ $key }}: {{ $value | quote }}
  {{- end }}
{{- end }}
```

La boucle écrit une entrée par clé de `secret`. `stringData` évite d'encoder en base64 à la main. `quote` met chaque valeur entre guillemets, ce qui garde un `0123` ou un `true` comme texte.

Dans le `Deployment`, `envFrom` expose chaque clé comme variable d'environnement du conteneur, et l'annotation `checksum/secret` redémarre les pods quand une valeur change. Sans elle, Kubernetes ne relance pas un pod pour un `Secret` modifié.

```yaml
spec:
  template:
    metadata:
      annotations:
        checksum/secret: {{ include (print $.Template.BasePath "/secret.yaml") . | sha256sum }}
    spec:
      containers:
        - name: app
          envFrom:
            - secretRef:
                name: {{ .Release.Name }}
```

Cet exemple suppose que le bloc `values` est toujours passé : sans lui, le `Secret` n'est pas créé et les pods qui le citent dans `envFrom` ne démarrent pas.

## Côté fichier du projet

Le bloc `values` est du YAML de values, composé avec les secrets GitHub. Chaque valeur passe par `toJSON`.

```yaml
jobs:
  pipeline:
    uses: catie-aq/workflows/.github/workflows/pipeline-service-trunk.yml@v1
    with:
      release: mon-service
      namespace: mon-namespace
    secrets:
      KUBECONFIG: ${{ secrets.KUBECONFIG }}
      values: |
        secret:
          DB_PASSWORD: ${{ toJSON(secrets.DB_PASSWORD) }}
          API_KEY: ${{ toJSON(secrets.API_KEY || '') }}
```

Ce qu'il faut savoir sur ce bloc :

- `toJSON` met la valeur entre guillemets et échappe ce qui pourrait casser le YAML : apostrophe, deux-points, dièse, guillemet, retour à la ligne. Sans lui, un mot de passe qui contient `: ` ou `#` donne un bloc invalide ou une valeur tronquée.
- `KUBECONFIG` est listé explicitement : GitHub refuse `secrets: inherit` combiné avec une liste de secrets. Le secret d'organisation `KUBECONFIG` n'est plus transmis tout seul, il faut le nommer.
- `|| ''` rend un secret facultatif. Un secret qui n'existe pas donne `null`, et le pipeline s'arrête en nommant la clé. Avec `|| ''`, la valeur devient une chaîne vide et le déploiement continue.
- Un nombre sans guillemets est refusé : un mot de passe fait de chiffres passe par `toJSON` comme les autres, et un nombre qui n'est pas secret (un port, par exemple) va dans `values-file`.
- Les valeurs du bloc passent après `values-file` et avant l'image. Helm fusionne les tables, mais remplace une liste en entier : un bloc ne peut pas modifier un seul élément d'une liste du chart. Pour un secret, garder une table.
- Le pipeline masque dans les logs chaque texte de 4 caractères ou plus ; les textes plus courts et les booléens ne sont pas masqués.
- Le job `chart` reçoit aussi le bloc, sur les pull requests. Une pull request de fork ou de Dependabot n'a pas accès aux secrets : le job `chart` y échoue.

Après le premier déploiement, `kubectl get secret mon-service -n mon-namespace` montre que le `Secret` existe, et les pods démarrent avec les variables. Un secret modifié sur GitHub est pris au déploiement suivant, qui relance les pods grâce à `checksum/secret`.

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
       uses: catie-aq/workflows/.github/workflows/pipeline-python-artifact-release.yml@v1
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

Si le tag est posé mais que les fichiers manquent dans la release GitHub, relancer les jobs en échec dans les 7 jours. Après ce délai, les fichiers construits n'existent plus et le job s'arrête au téléchargement : supprimer de la release les fichiers déjà joints, s'il y en a, puis relancer tous les jobs. Constaté le 16/12/2026 : le run relancé ajoute le fichier manquant et ne touche pas aux autres.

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

# Publier un firmware Zephyr

Avec `pipeline-zephyr-artifact-release`, le firmware d'une application sort quand l'équipe fusionne la PR de release. Les labels des PR donnent le numéro, et le pipeline l'écrit dans le fichier `VERSION` de l'application. La fiche REF-027 décrit les jobs et les fichiers publiés.

## Mettre en place

À faire une fois par dépôt.

1. Demander à un propriétaire de l'organisation d'installer l'App SONU PR Bot sur le dépôt et de partager avec lui la variable `SONU_PR_BOT_CLIENT_ID` et le secret `SONU_PR_BOT_PRIVATE_KEY`, comme pour un paquet Python (« Publier des versions d'un paquet Python », étape 1).

2. Si l'application signe avec MCUboot, créer dans le dépôt le secret `MCUBOOT_SIGNATURE_KEY` avec la clé privée (PEM) qui signe les versions actuelles. Sans lui, la livraison s'arrête. MCUboot doit être activé dans le `sysbuild.conf` de l'application : la clé n'est pas transmise à un build sans ce fichier. Poser aussi `sysbuild: true` dans le fichier du projet (étape 5), sauf avec le nRF Connect SDK, qui utilise sysbuild sans qu'on le demande. Ne créer ce secret qu'au moment de passer à ce pipeline : une personne qui peut pousser une branche peut modifier le fichier de workflow et lire les secrets du dépôt, cette clé comprise.

3. Vérifier le fichier `VERSION` dans le dossier de l'application, sous la forme exacte de Zephyr, avec les espaces autour du `=` et la ligne `VERSION_TWEAK` :

   ```
   VERSION_MAJOR = 1
   VERSION_MINOR = 2
   PATCHLEVEL = 3
   VERSION_TWEAK = 0
   EXTRAVERSION =
   ```

4. Si le projet a déjà publié des versions, vérifier que la dernière a un tag `vX.Y.Z`. Les numéros partent de ce tag. Sans aucun tag, la première release est `v0.0.1` (`v0.1.0` avec `minor`, `v1.0.0` avec `major`), quel que soit le contenu de `VERSION`. Les labels de toutes les anciennes PR comptent alors : si l'une d'elles porte `major`, la première release proposée est `v1.0.0`. Pour partir d'un autre numéro, poser d'abord un tag `vX.Y.Z`. Publier ou supprimer aussi les releases restées en brouillon.

5. Sur une branche, poser ce fichier dans `.github/workflows/pipeline.yml`, et supprimer les anciens workflows de CI et de release :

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
       uses: catie-aq/workflows/.github/workflows/pipeline-zephyr-artifact-release.yml@v1
       with:
         application: app
         board: zest_core_stm32h753zi
       secrets: inherit
   ```

   Les entrées `board`, `blobs`, `sysbuild`, `zephyr-image-tag` et `working-directory` sont celles de `pipeline-zephyr-ci`. Un dépôt n'appelle qu'un seul pipeline `artifact-release`, une seule fois : avec deux, tagpr prendrait la PR de release de l'un pour celle de l'autre.

6. Ouvrir la PR. Le pipeline lui donne le label `patch`.

7. Protéger la branche par défaut : « Require status checks to pass before merging » et « Require branches to be up to date before merging », en exigeant les checks des jobs `lint`, `build` et `labels`.

8. Fusionner. Le premier run de la branche par défaut crée les labels `major`, `minor` et `patch` qui manquent, puis tagpr ouvre la première PR de release.

## Choisir le label

| Label | Quand | Après `v1.6.0` |
| -------------- | ---------------------------------------- | ------------ |
| `major` | le changement casse l'usage actuel | `v2.0.0` |
| `minor` | une fonctionnalité s'ajoute | `v1.7.0` |
| `patch`, par défaut | un défaut est corrigé, ou rien ne change pour l'utilisateur | `v1.6.1` |

Le label le plus fort des PR fusionnées depuis la dernière release l'emporte. Pour monter, ajouter `minor` ou `major` ; pour baisser, retirer d'abord le label le plus haut. Il n'y a pas de pré-version.

## Sortir une version

1. Attendre la fin du dernier run de la branche par défaut. Ne pas utiliser le bouton « Update branch » de la PR de release : il ne recalcule pas le numéro.
2. Ouvrir la PR de release (`Release vX.Y.Z`, label `tagpr`), vérifier le numéro dans son titre et relire la liste des changements.
3. Fusionner. Le run construit le firmware avec la clé de production, pose le tag et publie la release GitHub avec les fichiers `.hex` et `.bin`.

## Corriger un numéro

Toujours par un label, jamais en modifiant `VERSION`. Hors de la PR de release, le pipeline réécrit le fichier. Sur la PR de release, la modification reste, `VERSION` ne correspond plus au tag et la livraison s'arrête.

Avant la fusion de la PR de release :

1. Changer le label sur la PR fusionnée qui porte le mauvais niveau.
2. Si le niveau baisse, retirer aussi `tagpr:major` ou `tagpr:minor` de la PR de release.
3. Dans l'onglet Actions, lancer Run workflow sur la branche par défaut, puis vérifier le numéro dans le titre.

Si `tagpr:minor` ou `tagpr:major` a été ajouté ou retiré sur la PR de release sans qu'elle soit mise à jour avant la fusion, la livraison s'arrête. Seuls ces deux labels provoquent cet arrêt.

- Pour garder l'ancien numéro : remettre ces labels comme avant sur la PR de release, puis relancer tous les jobs (« Re-run all jobs »). « Re-run failed jobs » réutilise la version déjà calculée, et la livraison échoue de nouveau.
- Pour un autre numéro : corriger au besoin les labels `minor` et `major` des PR fusionnées depuis la dernière version, puis fusionner une PR. La nouvelle PR de release suit le plus fort de ces labels ; les labels `tagpr:` de l'ancienne ne sont pas repris.

Le label d'une PR ordinaire changé juste avant sa fusion est pris en compte à la mise à jour suivante de la PR de release. Changé pendant la fusion de la PR de release, il ne modifie pas le numéro de cette release.

Si `VERSION` a été modifié à la main sur la PR de release fusionnée, fusionner un correctif : une nouvelle PR de release s'ouvre et réécrit le numéro. Avant cela, supprimer la branche `tagpr-from-…` de l'ancienne si elle existe encore, sinon tagpr peut y reprendre la modification.

## Quand une release Zephyr ne sort pas

Si la CI ou la livraison échoue, aucun tag n'est posé. Après une panne passagère, relancer les jobs en échec (« Re-run failed jobs ») dans les 7 jours, y compris si la release GitHub existe sans tous ses fichiers. Relancer tous les jobs peut alors mélanger les fichiers de deux constructions ; au-delà de 7 jours, supprimer d'abord les fichiers déjà joints. Pour un défaut du code, fusionner un correctif : la PR de release se rouvre, avec une section en double dans `CHANGELOG.md`, à retirer juste avant de fusionner. Les messages de la phase version sont ceux du tableau de « Quand une release ne sort pas », plus haut.

# Publier une image sans la déployer

Certains dépôts produisent une image Docker que d'autres projets utilisent : une image de base, un outil, un composant déployé par un autre dépôt. `pipeline-docker-artifact-trunk` publie cette image à chaque push sur `main`. Il sait aussi vérifier qu'elle démarre avant de la publier. Ses images n'ont pas de numéro de version : pour en avoir un, voir « Publier des versions d'une image Docker ».

## Poser le pipeline

Il faut un Dockerfile et un `.pre-commit-config.yaml` à la racine du dépôt.

Fichier `.github/workflows/pipeline.yml` :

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
    uses: catie-aq/workflows/.github/workflows/pipeline-docker-artifact-trunk.yml@v1
    with:
      test-file: compose.test.yml
```

Le pipeline n'a besoin d'aucun secret : il n'y a pas de ligne `secrets:`. Un Dockerfile rangé ailleurs se déclare avec `context` et `file` (REF-020).

Après la fusion, l'image s'appelle `ghcr.io/catie-aq/<dépôt>:sha-<commit>`, où `<commit>` est le numéro complet du commit, sur 40 caractères.

## Vérifier que l'image démarre

Le test est facultatif. Pour publier sans tester, retirer `with:` et `test-file` du fichier précédent.

Pour tester, poser un fichier `compose.test.yml` à la racine. Exemple pour une image qui sert une page sur le port 8080 :

```yaml
services:
  app:
    image: ${IMAGE}
    healthcheck:
      test: ["CMD", "wget", "-q", "-O", "/dev/null", "http://127.0.0.1:8080"]
      interval: 1s
      retries: 10
```

Écrire `${IMAGE}` tel quel : le pipeline le remplace par l'image qu'il vient de construire. Il démarre ensuite le conteneur et attend que le `healthcheck` réussisse, pendant 2 minutes au plus. En cas d'échec, les logs du conteneur sont affichés et l'image n'est pas publiée.

Le `healthcheck` est obligatoire, dans ce fichier ou dans le Dockerfile (`HEALTHCHECK`). Sans lui, une image qui plante au bout d'une seconde passerait pour bonne, et le pipeline refuse donc le fichier.

Le `healthcheck` doit interroger votre produit. Le pipeline ne sait pas ce que fait l'image : il constate seulement que la commande réussit. Une commande qui réussit toujours, comme `true`, ne vérifie rien et serait acceptée. La commande tourne dans le conteneur, donc l'outil qu'elle appelle (`wget` ici) doit être installé dans l'image.

Pour un outil en ligne de commande, qui n'a pas de serveur à interroger, garder le conteneur en vie avec `sleep` et lancer l'outil dans le `healthcheck` :

```yaml
services:
  app:
    image: ${IMAGE}
    entrypoint: sleep infinity
    healthcheck:
      test: ["CMD", "mon-outil", "--version"]
      interval: 1s
      retries: 10
```

`entrypoint` remplace ce que l'image lance d'habitude, que son Dockerfile utilise `ENTRYPOINT` ou `CMD`. La commande `sleep` doit exister dans l'image ; une image minimale, sans shell ni outils système, ne l'a souvent pas.

Si l'image a besoin de variables pour démarrer, leur donner des valeurs fictives sous `environment:`. Le test ne reçoit aucun secret. Une image qui ne démarre pas sans vrai mot de passe se publie sans test.

Pour essayer sur son poste, avec Docker Compose :

```bash
docker build -t mon-image:test .
export IMAGE=mon-image:test
docker compose -f compose.test.yml up --wait
docker compose -f compose.test.yml down
```

## Publier deux images

Un Dockerfile à plusieurs étapes peut donner deux images, par exemple `dev` et `prod`. Dans le fichier du projet, le bloc `jobs` appelle alors le pipeline deux fois, avec deux `target` :

```yaml
jobs:
  dev:
    uses: catie-aq/workflows/.github/workflows/pipeline-docker-artifact-trunk.yml@v1
    with:
      target: dev
  prod:
    uses: catie-aq/workflows/.github/workflows/pipeline-docker-artifact-trunk.yml@v1
    with:
      target: prod
      test-file: compose.test.yml
```

Les images ont pour tags `sha-<commit>-dev` et `sha-<commit>-prod`. Les deux `target` doivent être différents.

## Utiliser l'image dans un autre projet

Le projet qui utilise l'image écrit le tag d'un commit précis :

```yaml
image: ghcr.io/catie-aq/mon-image:sha-0123456789abcdef0123456789abcdef01234567
```

Ce tag correspond toujours au code du même commit. L'image, elle, peut changer : si quelqu'un relance le run de ce commit, elle est reconstruite et remplacée sous le même tag, parfois avec une image de base plus récente.

Pour passer à une image plus récente, remplacer le tag à la main : Renovate ne propose pas de mise à jour pour un tag `sha-<commit>`. Il en propose pour une image publiée avec des versions.

Le tag doit être celui d'un commit publié. Quand un push contient plusieurs commits, comme une fusion par rebase, seul le dernier a son image.

Si le paquet de l'image est privé, un workflow d'un autre dépôt ne peut pas la télécharger tant que ce dépôt n'y a pas accès. Dans les réglages du paquet sur GitHub, section « Manage Actions access », ajouter le dépôt qui utilise l'image, avec le rôle « Read ».

## Remplacer un ancien workflow

Un ancien workflow publiait souvent l'image sous le tag `main`, déplacé à chaque commit. Le pipeline ne touche pas à ce tag. Il reste dans le registre et désigne pour toujours la dernière image de l'ancien workflow. Un projet qui l'utilise encore continue de fonctionner, sans erreur, avec une image qui vieillit.

1. Avant la migration, chercher dans l'organisation les projets qui utilisent le nom de l'image.
2. Vérifier que le dépôt a le droit d'écrire dans le paquet, surtout si l'image a d'abord été publiée avec un jeton personnel. GitHub refuse la poussée d'un workflow dont le dépôt n'a pas ce droit. Il se donne dans les réglages du paquet, section « Manage Actions access » : ajouter le dépôt avec le rôle « Write ».
3. Poser le pipeline et supprimer l'ancien workflow dans la même pull request.
4. Après la fusion, remplacer le tag `main` par un tag `sha-<commit>` dans chacun de ces projets. La migration est finie quand tous l'ont fait.

# Publier des versions d'une image Docker

Avec `pipeline-docker-artifact-release`, une image Docker reçoit un numéro de version quand l'équipe fusionne la PR de release. Les labels des PR donnent le numéro. L'image est construite et testée, publiée sous `sha-<commit>`, puis reçoit le tag `X.Y.Z` sans être reconstruite. La fiche REF-030 décrit les jobs et les cas limites.

## Choisir entre les deux pipelines

| Besoin | Pipeline |
| ------------------------------------------------------------ | ------------------------------ |
| Les projets qui utilisent l'image la mettent à jour avec Renovate, ou veulent savoir ce qui a changé d'une version à l'autre | `pipeline-docker-artifact-release` |
| L'image change rarement ou a peu d'utilisateurs, et un tag de commit leur suffit | `pipeline-docker-artifact-trunk` |
| Un Dockerfile donne plusieurs images | `pipeline-docker-artifact-trunk`, appelé une fois par `target` |

Les versions demandent plus de travail : l'App à installer, un label à choisir sur les PR, et une PR de release à fusionner pour chaque version.

## Mettre en place

À faire une fois par dépôt.

1. Demander à un propriétaire de l'organisation d'installer l'App SONU PR Bot sur le dépôt et de partager avec lui la variable `SONU_PR_BOT_CLIENT_ID` et le secret `SONU_PR_BOT_PRIVATE_KEY`, comme pour un paquet Python (« Publier des versions d'un paquet Python », étape 1).

2. Si l'image existe déjà sur GHCR, vérifier que le dépôt a le droit d'écrire dans le paquet (« Remplacer un ancien workflow », étape 2).

3. Si le projet a déjà publié des versions, vérifier que la dernière a un tag git `X.Y.Z`, sans `v`. Les numéros partent de ce tag. Aucun tag incomplet, comme `3.14`, ne doit être plus haut que lui : tagpr le lirait comme `3.14.0` et partirait de ce numéro. Sans aucun tag, la première version est `0.0.1`, `0.1.0` avec un label `minor` ou `1.0.0` avec `major`.

4. Sur une branche, poser ce fichier dans `.github/workflows/pipeline.yml`, avec la branche par défaut du dépôt dans `branches`, et supprimer les anciens workflows de CI et de publication :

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
     packages: write
     pull-requests: write
   jobs:
     pipeline:
       uses: catie-aq/workflows/.github/workflows/pipeline-docker-artifact-release.yml@v1
       with:
         test-file: compose.test.yml
       secrets: inherit
   ```

   Le fichier `compose.test.yml` s'écrit comme dans « Vérifier que l'image démarre ». Pour publier sans tester, retirer `with:` et `test-file`. Un dépôt n'appelle qu'un seul pipeline `artifact-release`, une seule fois.

5. Ouvrir la PR. Le pipeline lui donne le label `patch`.

6. Protéger la branche par défaut : « Require status checks to pass before merging » et « Require branches to be up to date before merging », en exigeant les checks des jobs `pre-commit`, `docker` et `labels`.

7. Fusionner. Le premier run de la branche par défaut crée les labels `major`, `minor` et `patch` qui manquent, puis tagpr ouvre la première PR de release.

## Choisir le label

| Label | Quand | Après `1.6.0` |
| -------------- | ---------------------------------------- | ------------ |
| `major` | le changement casse l'usage actuel de l'image | `2.0.0` |
| `minor` | une fonctionnalité ou un outil s'ajoute | `1.7.0` |
| `patch`, par défaut | un défaut est corrigé, ou rien ne change pour l'utilisateur | `1.6.1` |

Le label le plus fort des PR fusionnées depuis la dernière release l'emporte. Pour monter, ajouter `minor` ou `major` ; pour baisser, retirer d'abord le label le plus haut. Un mauvais label se corrige comme pour un paquet Python (« Corriger un mauvais label »).

Il n'y a pas de pré-version. Pour essayer une image avant de sortir sa version, utiliser son tag `sha-<commit>`, publié à chaque push sur la branche par défaut.

## Sortir une version

1. Attendre la fin du dernier run de la branche par défaut. Ne pas utiliser le bouton « Update branch » de la PR de release : il ne recalcule pas le numéro.
2. Ouvrir la PR de release (`Release X.Y.Z`, label `tagpr`), vérifier le numéro dans son titre et relire la liste des changements. Après avoir ajouté ou retiré un label `tagpr:minor` ou `tagpr:major` sur cette PR, lancer Run workflow sur la branche par défaut, puis vérifier de nouveau le titre. Sinon, le numéro publié peut différer de celui du titre et de `CHANGELOG.md`, car tagpr le calcule à la fusion.
3. Fusionner. Le run construit et teste l'image, pose le tag git, crée la release GitHub, puis ajoute le numéro à l'image.

Les autres projets écrivent ensuite ce numéro :

```yaml
image: ghcr.io/catie-aq/mon-image:1.7.0
```

Le pipeline ne publie ni `latest`, ni tag court comme `1.7`. Si un ancien workflow publiait `latest`, ce tag reste sur la dernière image qu'il a publiée.

## Quand une version de l'image ne sort pas

Si la CI, la construction ou le test échoue, rien n'est tagué. Après une panne passagère, relancer les jobs en échec (« Re-run failed jobs »). Pour un défaut du code, fusionner un correctif : la PR de release se rouvre, avec une section en double dans `CHANGELOG.md`, à retirer juste avant de fusionner.

Un échec peut aussi arriver après la pose du tag git : la release GitHub manque si `publish` a échoué, ou l'image n'a pas son numéro si `number` a échoué. Dans les deux cas, relancer les jobs en échec complète la version. Après un échec de `publish`, le faire avant de sortir une autre version.

Ne pas utiliser « Re-run all jobs » pour une ancienne version : ce choix ne réussit que pour la dernière. Sur une version plus ancienne, le job `publish` échoue, et l'image déjà publiée sous ce numéro ne change pas. Si une ancienne version n'a pas son image numérotée, seul « Re-run failed jobs » peut la compléter.

Les messages de la phase version sont ceux du tableau de « Quand une release ne sort pas », plus haut.

# Compiler des documents

Un dépôt de documents Markdown (guides, spécifications, notes) peut les compiler en PDF à chaque pull request et à chaque push, avec le moteur de documents CATIE. `pipeline-doc-artifact-trunk` lance pre-commit, compile les documents, et garde les PDF comme artefact du run. Rien n'est publié : les PDF se téléchargent depuis la page du run.

Il faut un `.pre-commit-config.yaml` à la racine, et un dossier de fichiers `.md` qui commencent par le frontmatter du modèle de documents (`projet_id`, `projet_name`, `confidentiel`, `revision`, `authors`, `date`). Seuls les fichiers placés directement dans ce dossier sont compilés.

Fichier `.github/workflows/pipeline.yml` :

```yaml
name: pipeline
on:
  pull_request:
  push:
    branches: [main]
  workflow_dispatch:
permissions:
  contents: read
jobs:
  pipeline:
    uses: catie-aq/workflows/.github/workflows/pipeline-doc-artifact-trunk.yml@v1
    with:
      source-directory: src
```

Le pipeline n'a besoin d'aucun secret. Sans `source-directory`, le dossier est `src`.

Pour récupérer les PDF, ouvrir le run dans l'onglet Actions, puis la section « Artifacts » en bas de la page : l'artefact s'appelle `documents-<dossier>-<commit>`. Il disparaît après 7 jours. Sur une pull request, le commit du nom est celui de la fusion d'essai que GitHub construit.

Le moteur de la CI est celui de l'image du pipeline. Sur un poste, `./compile.sh` utilise le dernier moteur : un document peut donc compiler d'un côté et pas de l'autre.

# Projets ROS 2

`pipeline-ros-ci` lance, à chaque pull request et à chaque push, les hooks pre-commit, le lint des `package.xml` et des `CMakeLists.txt`, puis installe les dépendances avec rosdep, compile le workspace et lance les tests avec leur couverture. Rien n'est publié.

Fichier `.github/workflows/pipeline.yml` :

```yaml
name: pipeline
on:
  pull_request:
  push:
    branches: [main]
permissions:
  contents: read
jobs:
  pipeline:
    uses: catie-aq/workflows/.github/workflows/pipeline-ros-ci.yml@v1
    with:
      repos-file: deps.repos
    secrets: inherit
```

Par défaut, la distribution est `jazzy` et tous les paquets du dépôt sont pris. Les entrées `distribution` et `working-directory` changent cela (REF-023).

Les paquets ROS qui viennent d'un autre dépôt se déclarent dans un fichier `.repos`, ici `deps.repos` à la racine :

```yaml
repositories:
  mes_messages:
    type: git
    url: https://github.com/catie-aq/mes_messages.git
    version: main
```

Il ne liste que les dépendances, jamais le projet lui-même. `version` est une branche ou un tag. Les dépendances système, elles, restent déclarées dans les `package.xml`, et rosdep les installe. Sans dépendance dans un autre dépôt, retirer le bloc `with:`.

Un dépôt privé demande le secret d'organisation `CI_ROS_RO`, en lecture seule. Le projet ne le déclare pas : `secrets: inherit` le transmet, à condition qu'un administrateur de l'organisation l'ait partagé avec le dépôt.

Il faut aussi un `.pre-commit-config.yaml` à la racine ; la configuration de départ de « Prérequis » convient, sans la ligne `exclude`.

Après le run, le résumé donne les tests et la couverture par paquet. Les rapports sont dans l'artefact `ros-test-reports-<distribution>-<dossier>` et, après un échec du job `build-test`, les logs colcon dans `ros-logs-<distribution>-<dossier>`, pendant 7 jours. Les paquets Python sont toujours testés avec pytest ; un paquet sans test ne fait pas échouer le run.

# Quand ça échoue

| Job en échec | Où regarder | Cause fréquente |
| ---------------------------------- | ---------------------------------- | -------------------------------------------- |
| `ci / lint` (hors ROS) ou `ci / pre-commit` | diff affiché par pre-commit | fichier non formaté, fin de ligne, hook mis à jour ; lancer `pre-commit run --all-files` en local |
| `ci / test` | sortie de pytest | test rouge, pytest absent des dépendances de développement, `tool` ne correspond pas au lockfile |
| `version / …`, `delivery / build`, `publish / publish` | message d'erreur du job | voir « Quand une release ne sort pas » et, pour un firmware, « Quand une release Zephyr ne sort pas », ou pour une image, « Quand une version de l'image ne sort pas » |
| `number / docker-version`, « Could not read … » ou « Could not add the tag … » | erreur de Docker citée dans le message ou affichée au-dessus | registre injoignable, ou dépôt sans le droit d'écrire dans le paquet ; corriger, puis relancer les jobs en échec |
| `number / docker-version`, « is already published from another commit » | message du job | ce numéro est déjà pris sur GHCR par une autre image, qui n'est pas remplacée ; fusionner une PR pour sortir le numéro suivant |
| `delivery / build`, « VERSION holds … » | message du job | `VERSION` modifié à la main sur la PR de release, ou label changé juste avant la fusion (voir « Publier un firmware Zephyr ») |
| `delivery / build`, « not signed with the MCUboot development key » | message du job | secret `MCUBOOT_SIGNATURE_KEY` absent, ou `secrets: inherit` oublié |
| `delivery / build`, « is not signed with MCUBOOT_SIGNATURE_KEY » | image nommée dans le message | MCUboot activé ailleurs que dans le `sysbuild.conf` de l'application, entrée `sysbuild` absente, ou secret `MCUBOOT_SIGNATURE_KEY` absent |
| `version / release`, « No VERSION in … » | message du job | fichier `VERSION` absent du dossier de l'application |
| `chart / render` | message de Helm dans le log du job | chart cassé, `values-file` ou dossier du chart absent, `chart-repository` ou `chart-version` incorrect |
| `chart / render`, chart qui exige une CRD | message du chart (`fail`) dans le log du job | le chart teste `.Capabilities.APIVersions` pour une API de CRD, que le rendu sans cluster ne connaît pas ; le job `chart` ne peut pas être désactivé, il faut retirer ce test du chart ou le rendre facultatif |
| `chart / render`, « The value of … is null » | clé citée dans le message | le secret GitHub de cette clé n'existe pas, son nom est faux ou il n'est pas partagé avec le dépôt ; s'il est facultatif, lui donner un repli vide (voir « Passer des secrets à l'application ») |
| `chart / render`, message sur `chart-version` ou `chart-repository` | message du job | chart distant sans `chart-version`, `chart-version` avec un chart du dépôt, `chart-repository` avec une adresse `oci://`, ou fichier ou dossier du dépôt qui porte le nom du chart distant |
| `chart / render`, bloc `values` refusé | message du job, qui ne cite pas le bloc | le bloc n'est pas une table YAML, ou contient un nombre ou une valeur vide : valeur posée sans `toJSON`, ou ligne mal indentée |
| `chart / render` sur une pull request de fork ou de Dependabot | valeur `null` dans le message | ces pull requests n'ont pas les secrets du dépôt |
| `delivery / docker` | sortie de la construction | Dockerfile cassé ; `denied` à la poussée : `packages: write` manque dans le fichier du projet |
| `delivery / docker`, « No file … in the repository (test-file) » | chemin cité dans le message | le fichier de test n'est pas dans le dépôt, ou `test-file` n'est pas écrit depuis la racine du dépôt |
| `delivery / docker`, « did not become healthy » | logs du conteneur, au-dessus du message | l'image plante au démarrage, une variable d'environnement manque, la commande du `healthcheck` n'existe pas dans l'image ou vise le mauvais port |
| `delivery / docker`, « nothing was tested » | fichier de test | le service n'utilise pas `${IMAGE}`, ou n'a pas de `healthcheck` |
| `delivery / documents`, « No PDF for: … » | document cité dans le message, et journal du moteur au-dessus | commande LaTeX inconnue : le moteur n'a pas produit de PDF |
| `delivery / documents`, « A Mermaid diagram could not be drawn » | journal du moteur | schéma Mermaid invalide : le PDF aurait montré le code du schéma à la place |
| `delivery / documents`, « Image not found: … » | chemin cité dans le message | image absente ou chemin faux, relatif au dossier du document |
| `delivery / documents`, « No .md file directly in … » ou « No directory … » | message du job | `source-directory` faux, ou documents rangés dans un sous-dossier |
| `ci / lint`, pipeline ROS, « must be a relative path inside the repository » | message du job | `working-directory` ou `repos-file` écrit en chemin absolu ou avec `..` |
| `ci / lint`, pipeline ROS, « reported errors » | sortie de `ament_xmllint` ou `ament_lint_cmake` | `package.xml` mal formé ou hors schéma, style d'un `CMakeLists.txt` |
| `ci / lint`, « LINT_PATH … is not a directory » | chemin cité dans le message | `working-directory` faux |
| `ci / lint`, « setup.bash is missing: run in a ros:… image » | entrées `image` et `distribution` | l'image n'est pas de la distribution demandée |
| `ci / build-test`, « REPOS_FILE … does not exist » | chemin cité, précédé de `repo/` | `repos-file` faux ou fichier absent du dépôt |
| `ci / build-test`, « vcs import » | sortie de vcs | dépendance privée sans `CI_ROS_RO` partagé avec le dépôt ou sans `secrets: inherit`, adresse ou `version` fausse |
| `ci / build-test`, « No ROS package in » | message du job | aucun `package.xml` sous `working-directory` |
| `ci / build-test`, « rosdep install failed » | sortie de rosdep | dépendance sans clé rosdep, paquet d'un autre dépôt absent du fichier `.repos` |
| `ci / build-test`, « colcon build failed » | sortie de colcon, artefact `ros-logs-…` | erreur de compilation |
| `ci / build-test`, « colcon test-result reports failed tests » ou « colcon test exited with » | annotations des tests, résumé du run, artefacts | test en échec, ou erreur de pytest avant les tests (import, configuration) |
| `deploy / deploy` | étape Diagnose du job et résumé du run | `ImagePullBackOff` (dépôt d'image, tag, secret de tirage), pod qui plante au démarrage, délai dépassé, variable d'environnement vide faute de `envFrom` dans le chart |

En cas d'échec du déploiement, le workflow relève l'état de la release (pods non prêts, événements, logs si le projet est privé) puis revient tout seul à la dernière révision réussie. Le service reste sur l'ancienne version.

Si le run a été annulé à la main pendant le déploiement, la release peut rester en `pending-upgrade` : les déploiements suivants échouent tant que quelqu'un n'a pas lancé `helm rollback <release> -n <namespace>`.

Message « Empty kubeconfig » : le secret d'organisation `KUBECONFIG` n'est pas accessible au projet ; demander l'accès à un administrateur de l'organisation.
