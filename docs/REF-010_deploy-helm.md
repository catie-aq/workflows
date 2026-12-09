---
titre: Déploiement Helm
projet_id: REF-010
projet_name: Déploiement Helm
confidentiel: Public
revision: 0.1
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

## Objet

Workflow de la phase `deploy`, sans thématique : installe ou met à jour une release Helm à partir d'un chart du dépôt appelant, avec le tag d'image reçu en entrée. En cas d'échec, relève l'état de la release dans les logs du job, puis revient à la dernière révision réussie. Il n'est pas appelé directement par les projets, mais par les pipelines `service-trunk`.

Fichier : `.github/workflows/deploy-helm.yml` · Déclencheur : `workflow_call` · Runner : `sonu-github-arc`

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `release` | string | Nom de la release Helm | oui | |
| `namespace` | string | Namespace Kubernetes, créé s'il n'existe pas | oui | |
| `chart` | string | Chemin du chart, relatif à la racine | non | `helm` |
| `values-file` | string | Fichier passé à `--values` ; vide pour les valeurs par défaut du chart | non | `""` |
| `image-repository` | string | Nom de l'image, posé par `--set-string image.repository` (sortie `image` de `delivery-docker`) ; vide pour garder la valeur du chart | non | `""` |
| `image-tag` | string | Tag de l'image, posé par `--set-string image.tag` (sortie `image-tag` de `delivery-docker`) | oui | |
| `timeout` | string | `--timeout` de Helm pour l'upgrade et le retour arrière, 25 minutes au plus | non | `5m0s` |
| `environment` | string | Environment GitHub du job de déploiement (historique des déploiements, secrets et règles de protection de l'environment) ; vide pour aucun | non | `""` |
| `show-pod-logs` | boolean | Affiche les logs des conteneurs en cas d'échec ; `false` pour un dépôt appelant public | non | `false` |

# Secrets

| Nom | Description | Requis |
| ------------ | ---------------------------------------- | ----- |
| `KUBECONFIG` | Kubeconfig du cluster, secret d'organisation transmis par `secrets: inherit` | oui |

# Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

# Fonctionnement

Job `deploy` (runner `sonu-github-arc`, conteneur `ubuntu:24.04`), groupe de concurrence `deploy-helm-<namespace>-<release>` sans annulation :

1. `actions/checkout@v4` du dépôt appelant.
2. Action [`deploy/helm-setup`](../deploy/helm-setup/README.md) : Helm et kubectl à versions fixées, kubeconfig.
3. Action [`deploy/helm-revision`](../deploy/helm-revision/README.md) : dernière révision avant l'upgrade.
4. Action [`deploy/helm-upgrade`](../deploy/helm-upgrade/README.md) : `helm upgrade --install --wait`.
5. Si l'upgrade échoue : action [`deploy/helm-diagnose`](../deploy/helm-diagnose/README.md) (son propre échec ne masque pas celui du déploiement), puis action [`deploy/helm-rollback`](../deploy/helm-rollback/README.md).
6. Suppression du fichier kubeconfig, toujours.

Le chart doit lire l'image dans `image.repository` et `image.tag` ; les pipelines renseignent les deux.

# Dépendances

- `catie-aq/workflows/deploy/helm-setup@main`, `deploy/helm-revision@main`, `deploy/helm-upgrade@main`, `deploy/helm-diagnose@main`, `deploy/helm-rollback@main`.

# Points d'attention

- La concurrence est portée par le job : deux déploiements de la même release, quel que soit le pipeline appelant, passent l'un après l'autre. Un déploiement en cours n'est jamais annulé, car un `helm upgrade` interrompu laisse la release en `pending-upgrade` et bloque les suivants. Si le job est annulé à la main pendant l'upgrade, le retour arrière ne s'exécute pas : débloquer avec `helm rollback`.
- Le job est limité à 60 minutes et doit contenir l'upgrade puis le retour arrière : au-delà de 25 minutes de `timeout`, un job tué en plein retour arrière laisserait la release en `pending-rollback`.
- Avec `environment`, un secret `KUBECONFIG` défini dans cet environment remplace celui de l'organisation, et ses règles de protection (approbation, branches autorisées) s'appliquent au déploiement.
- Pas d'arguments libres (`extra_args`, `extra_secret` de l'ancien `deploy-helm.yml`) : les secrets applicatifs ne sont pas encore pris en charge.
- Les messages du diagnostic et du retour arrière sont en français, repris tels quels de l'ancien `deploy-helm.yml`.
