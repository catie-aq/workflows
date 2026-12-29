---
titre: Pipeline Python service-trunk
projet_id: REF-006
projet_name: Pipeline Python service-trunk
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
| 0.3 | 16/12/2026 | Job `chart`, secrets `KUBECONFIG` et `values` | Sébastien Delpeuch |
| 0.4 | 17/12/2026 | Image pre-commit fixée à 3.14.1 par défaut | Sébastien Delpeuch |
| 0.5 | 29/12/2026 | Appels des actions au commit du workflow, projets en `@v1` | Sébastien Delpeuch |

## Objet

Pipeline du type `service-trunk`, thématique Python : lint et tests du projet Python (uv ou poetry) et rendu du chart Helm en CI, puis service en conteneur déployé avec Helm sur un seul environnement à chaque commit de la branche par défaut. L'image est identifiée par le sha du commit.

Fichier : `.github/workflows/pipeline-python-service-trunk.yml` · Déclencheur : `workflow_call`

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
    uses: catie-aq/workflows/.github/workflows/pipeline-python-service-trunk.yml@v1
    with:
      tool: uv
      release: mon-service
      namespace: mon-namespace
      environment: production
    secrets: inherit
```

Le chart (dossier `helm/` par défaut) lit l'image dans `image.repository` et `image.tag` ; le pipeline renseigne les deux avec l'image qu'il vient de construire.

Un projet qui a des secrets applicatifs remplace `secrets: inherit` par la liste :

```yaml
    secrets:
      KUBECONFIG: ${{ secrets.KUBECONFIG }}
      values: |
        database:
          password: ${{ toJSON(secrets.DATABASE_PASSWORD) }}
```

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `tool` | string | Gestionnaire du projet : `uv` ou `poetry` | oui | |
| `python-image` | string | Image du conteneur des tests | non | `python:3.12` |
| `working-directory` | string | Dossier du projet Python, relatif à la racine | non | `.` |
| `coverage` | boolean | Échoue sous 80 % de couverture (`pytest-cov` requis dans le projet) | non | `false` |
| `context` | string | Contexte de construction Docker, relatif à la racine | non | `.` |
| `file` | string | Chemin du Dockerfile ; vide pour `<context>/Dockerfile` | non | `""` |
| `target` | string | Étape d'un Dockerfile multi-étapes | non | `""` |
| `release` | string | Nom de la release Helm | oui | |
| `namespace` | string | Namespace Kubernetes de la release | oui | |
| `chart` | string | Chemin du chart, relatif à la racine du dépôt | non | `helm` |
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

![Schéma du pipeline Python service-trunk](img/pipeline-python-service-trunk.png)

| Job | Appelle | Quand |
| ------------ | -------------------- | ---------------------------------------- |
| `ci` | [`python-ci`](REF-008_python-ci.md) | toujours |
| `chart` | [`ci-helm-chart`](REF-019_ci-helm-chart.md) | toujours, en parallèle de `ci` ; rend le chart du dépôt avec le tag `sha-<commit>`, sans accès au cluster |
| `delivery` | [`delivery-docker`](REF-009_delivery-docker.md) | après `ci` et `chart` ; pousse l'image seulement sur la branche par défaut |
| `deploy` | [`deploy-helm`](REF-010_deploy-helm.md) | après `delivery`, seulement sur un push ou un lancement manuel de la branche par défaut |

- Sur une pull request : CI et vérification du chart, puis construction de l'image sans poussée, ce qui vérifie le Dockerfile avant la fusion.
- Sur la branche par défaut : CI et vérification du chart, image poussée avec le tag `sha-<commit>`, puis déploiement de ce tag.
- Concurrence (groupes par workflow appelant et par release, pour qu'un projet qui déploie deux services ne s'annule pas lui-même) :
  - sur une pull request, un nouveau commit annule le run précédent ;
  - sur une branche, `ci`, `chart` et `delivery` traitent un commit à la fois, donc les déploiements partent dans l'ordre des push ; un commit encore en attente quand un plus récent arrive est sauté, et c'est le plus récent qui est déployé ;
  - `deploy-helm` fait passer les déploiements d'une même release l'un après l'autre, quel que soit le pipeline.
- Les logs des conteneurs ne sont affichés en cas d'échec que si le dépôt appelant est privé.

# Points d'attention

- Un échec de la CI ou de la vérification du chart sur la branche par défaut bloque la livraison et le déploiement : rien ne part en production sans tests verts ni chart qui se rend.
- Ce pipeline a toujours une image et ne déploie que le chart du dépôt : pas d'entrée `build-image`, `chart-repository` ni `chart-version`.
- Un secret absent ou mal nommé dans le bloc `values` donne `null` : le job `chart` s'arrête en nommant la clé, et rien n'est déployé.
