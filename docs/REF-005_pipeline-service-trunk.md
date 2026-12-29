---
titre: Pipeline service-trunk
projet_id: REF-005
projet_name: Pipeline service-trunk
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
| 0.1 | 09/12/2026 | Création | Sébastien Delpeuch |
| 0.2 | 11/12/2026 | Schéma du pipeline en tête de Fonctionnement | Sébastien Delpeuch |
| 0.3 | 16/12/2026 | Image facultative, chart distant, secrets applicatifs, job `chart` | Sébastien Delpeuch |
| 0.4 | 17/12/2026 | Image pre-commit fixée à 3.14.1 par défaut | Sébastien Delpeuch |
| 0.5 | 29/12/2026 | Appels des actions au commit du workflow, projets en `@v1` | Sébastien Delpeuch |

## Objet

Pipeline du type `service-trunk`, sans thématique : service en conteneur, sans version, déployé avec Helm sur un seul environnement à chaque commit de la branche par défaut. Le chart est vérifié en CI avant la fusion. L'image, facultative, est identifiée par le sha du commit. Le chart peut être du dépôt, d'un dépôt Helm ou une adresse `oci://`.

Fichier : `.github/workflows/pipeline-service-trunk.yml` · Déclencheur : `workflow_call`

# Utilisation

Fichier `.github/workflows/pipeline.yml` du projet :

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
      release: mon-service
      namespace: mon-namespace
      environment: production
    secrets: inherit
```

Le chart (dossier `helm/` par défaut) lit l'image dans `image.repository` et `image.tag` ; le pipeline renseigne les deux avec l'image qu'il vient de construire.

Chart distant sans image, avec des secrets applicatifs :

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
    secrets:
      KUBECONFIG: ${{ secrets.KUBECONFIG }}
      values: |
        oauth:
          clientSecret: ${{ toJSON(secrets.OAUTH_CLIENT_SECRET) }}
```

Avec `build-image: false`, l'image reste celle du chart et de ses values ; le pipeline ne pose ni `image.repository` ni `image.tag`. `packages: write` reste demandé : GitHub vérifie les permissions d'un job même quand il est sauté.

Un dépôt qui déploie plusieurs releases (un dépôt de charts distants, par exemple) appelle le pipeline une fois par release, dans des jobs enchaînés par `needs`. Le pre-commit et la vérification du chart tournent alors une fois par release.

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `build-image` | boolean | Construit et pousse l'image Docker ; `false` saute la livraison, l'image reste celle du chart et de ses values | non | `true` |
| `context` | string | Contexte de construction Docker, relatif à la racine | non | `.` |
| `file` | string | Chemin du Dockerfile ; vide pour `<context>/Dockerfile` | non | `""` |
| `target` | string | Étape d'un Dockerfile multi-étapes | non | `""` |
| `release` | string | Nom de la release Helm | oui | |
| `namespace` | string | Namespace Kubernetes de la release | oui | |
| `chart` | string | Chemin du chart relatif à la racine, nom du chart dans `chart-repository`, ou adresse `oci://` | non | `helm` |
| `chart-repository` | string | URL du dépôt Helm qui contient le chart ; vide pour un chart du dépôt ou une adresse `oci://` | non | `""` |
| `chart-version` | string | Version d'un chart distant ; obligatoire pour un chart distant, refusée pour un chart du dépôt | non | `""` |
| `values-file` | string | Fichier passé à `--values` ; vide pour les valeurs par défaut du chart | non | `""` |
| `timeout` | string | `--timeout` de Helm pour l'upgrade et le retour arrière | non | `5m0s` |
| `environment` | string | Environment GitHub du job de déploiement (historique des déploiements, secrets et règles de protection de l'environment) ; vide pour aucun | non | `""` |
| `pre-commit-image-tag` | string | Tag de l'image `ghcr.io/catie-aq/pre-commit_docker` | non | `3.14.1` |

# Secrets

| Nom | Description | Requis |
| ------------ | ---------------------------------------- | ----- |
| `KUBECONFIG` | Kubeconfig du cluster ; facultatif, à lister seulement quand le projet remplace `secrets: inherit` par une liste explicite | non |
| `values` | Bloc de values YAML des secrets applicatifs, passé à `--values` après `values-file` ; chaque texte de 4 caractères ou plus est masqué dans les logs | non |

Sans secret applicatif, le projet garde `secrets: inherit` : `deploy-helm` y lit le secret d'organisation `KUBECONFIG`, qui doit être accessible au projet. Avec des secrets applicatifs, il liste `KUBECONFIG` et `values` dans son appel (exemple plus haut), et compose le bloc avec `toJSON` ; le détail (masquage, secret absent, listes) est dans [`deploy-helm`](REF-010_deploy-helm.md). Entre le pipeline et ses workflows, les secrets passent toujours par `secrets: inherit`.

# Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

# Fonctionnement

![Schéma du pipeline service-trunk](img/pipeline-service-trunk.png)

| Job | Appelle | Quand |
| ------------ | -------------------- | ---------------------------------------- |
| `ci` | [`ci-pre-commit`](REF-007_ci-pre-commit.md) | toujours |
| `chart` | [`ci-helm-chart`](REF-019_ci-helm-chart.md) | toujours, en parallèle de `ci` ; rend le chart sans accès au cluster |
| `delivery` | [`delivery-docker`](REF-009_delivery-docker.md) | après `ci` et `chart`, sauf si `build-image` vaut `false` ; pousse l'image seulement sur la branche par défaut |
| `deploy` | [`deploy-helm`](REF-010_deploy-helm.md) | seulement sur un push ou un lancement manuel de la branche par défaut, selon le tableau ci-dessous |

- Sur une pull request : CI et vérification du chart, puis construction de l'image sans poussée, ce qui vérifie le Dockerfile avant la fusion. Avec `build-image: false`, il ne reste que la CI et la vérification du chart.
- Sur la branche par défaut : CI et vérification du chart, image poussée avec le tag `sha-<commit>`, puis déploiement de ce tag. Avec `build-image: false`, déploiement du chart tel quel.
- La livraison sautée bloquerait le déploiement avec la condition implicite de GitHub : `deploy` porte donc une condition explicite.

| `ci` | `chart` | `delivery` | `build-image` | `deploy` |
| ------ | ------ | ------------ | ------------- | ------------ |
| succès | succès | succès | `true` | part |
| succès | succès | sautée | `false` | part |
| succès | succès | échec, annulée ou sautée | `true` | ne part pas |
| échec ou annulé | quelconque | quelconque | quelconque | ne part pas |
| quelconque | échec ou annulé | quelconque | quelconque | ne part pas |

- Concurrence (groupes par workflow appelant et par release, pour qu'un projet qui déploie deux services ne s'annule pas lui-même) :
  - sur une pull request, un nouveau commit annule le run précédent ;
  - sur une branche, `ci`, `chart` et `delivery` traitent un commit à la fois, donc les déploiements partent dans l'ordre des push ; un commit encore en attente quand un plus récent arrive est sauté, et c'est le plus récent qui est déployé ;
  - `deploy-helm` fait passer les déploiements d'une même release l'un après l'autre, quel que soit le pipeline.
- Les logs des conteneurs ne sont affichés en cas d'échec que si le dépôt appelant est privé.

# Points d'attention

- Un échec de la CI ou de la vérification du chart sur la branche par défaut bloque la livraison et le déploiement : rien ne part en production sans tests verts ni chart qui se rend, même avec `build-image: false`.
- La vérification du chart ne remplace pas un essai : elle ne détecte ni un type inconnu du cluster, ni un champ refusé par l'API, ni une application qui ne démarre pas (voir [`ci-helm-chart`](REF-019_ci-helm-chart.md)).
- `packages: write` est demandé même sans image, car GitHub contrôle les permissions d'un job sauté.
- Plusieurs releases dans un dépôt : un appel par release, enchaînés par `needs`. La seconde part si la première a réussi, même quand celle-ci n'a pas d'image et saute sa livraison ; aucune condition n'est à ajouter. Constaté le 16/12/2026 : deux releases du même chart déployées à la suite, la seconde non lancée quand la CI de la première échoue.
- Un secret absent ou mal nommé dans le bloc `values` donne `null` : le job `chart` s'arrête en nommant la clé, et rien n'est déployé.
