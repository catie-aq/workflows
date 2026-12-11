---
titre: Pipeline service-trunk
projet_id: REF-005
projet_name: Pipeline service-trunk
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
| 0.1 | 09/12/2026 | Création | Sébastien Delpeuch |
| 0.2 | 11/12/2026 | Schéma du pipeline en tête de Fonctionnement | Sébastien Delpeuch |

## Objet

Pipeline du type `service-trunk`, sans thématique : service en conteneur, sans version, déployé avec Helm sur un seul environnement à chaque commit de la branche par défaut. L'image est identifiée par le sha du commit.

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
    uses: catie-aq/workflows/.github/workflows/pipeline-service-trunk.yml@main
    with:
      release: mon-service
      namespace: mon-namespace
      environment: production
    secrets: inherit
```

Le chart (dossier `helm/` par défaut) lit l'image dans `image.repository` et `image.tag` ; le pipeline renseigne les deux avec l'image qu'il vient de construire.

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `context` | string | Contexte de construction Docker, relatif à la racine | non | `.` |
| `file` | string | Chemin du Dockerfile ; vide pour `<context>/Dockerfile` | non | `""` |
| `target` | string | Étape d'un Dockerfile multi-étapes | non | `""` |
| `release` | string | Nom de la release Helm | oui | |
| `namespace` | string | Namespace Kubernetes de la release | oui | |
| `chart` | string | Chemin du chart, relatif à la racine | non | `helm` |
| `values-file` | string | Fichier passé à `--values` ; vide pour les valeurs par défaut du chart | non | `""` |
| `timeout` | string | `--timeout` de Helm pour l'upgrade et le retour arrière | non | `5m0s` |
| `environment` | string | Environment GitHub du job de déploiement (historique des déploiements, secrets et règles de protection de l'environment) ; vide pour aucun | non | `""` |
| `pre-commit-image-tag` | string | Tag de l'image `ghcr.io/catie-aq/pre-commit_docker` | non | `latest` |

# Secrets

| Nom | Description | Requis |
| ------------ | ---------------------------------------- | ----- |

Aucun. Le pipeline transmet les secrets du projet par `secrets: inherit` ; `deploy-helm` y lit le secret d'organisation `KUBECONFIG`, qui doit être accessible au projet.

# Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

# Fonctionnement

![Schéma du pipeline service-trunk](img/pipeline-service-trunk.png)

| Job | Appelle | Quand |
| ------------ | -------------------- | ---------------------------------------- |
| `ci` | [`ci-pre-commit`](REF-007_ci-pre-commit.md) | toujours |
| `delivery` | [`delivery-docker`](REF-009_delivery-docker.md) | après `ci` ; pousse l'image seulement sur la branche par défaut |
| `deploy` | [`deploy-helm`](REF-010_deploy-helm.md) | après `delivery`, seulement sur un push ou un lancement manuel de la branche par défaut |

- Sur une pull request : CI, puis construction de l'image sans poussée, ce qui vérifie le Dockerfile avant la fusion.
- Sur la branche par défaut : CI, image poussée avec le tag `sha-<commit>`, puis déploiement de ce tag.
- Concurrence (groupes par workflow appelant et par release, pour qu'un projet qui déploie deux services ne s'annule pas lui-même) :
  - sur une pull request, un nouveau commit annule le run précédent ;
  - sur une branche, `ci` et `delivery` traitent un commit à la fois, donc les déploiements partent dans l'ordre des push ; un commit encore en attente quand un plus récent arrive est sauté, et c'est le plus récent qui est déployé ;
  - `deploy-helm` fait passer les déploiements d'une même release l'un après l'autre, quel que soit le pipeline.
- Les logs des conteneurs ne sont affichés en cas d'échec que si le dépôt appelant est privé.

# Points d'attention

- Un échec de la CI sur la branche par défaut bloque la livraison et le déploiement : rien ne part en production sans tests verts.
