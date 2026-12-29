---
titre: CI du chart Helm
projet_id: REF-019
projet_name: CI du chart Helm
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
| 0.1 | 16/12/2026 | Création | Sébastien Delpeuch |
| 0.2 | 29/12/2026 | Appels des actions au commit du workflow, projets en `@v1` | Sébastien Delpeuch |

## Objet

Workflow de la phase `ci`, sans thématique : rend le chart Helm du dépôt appelant avec `helm template`, avec les options et les valeurs du déploiement, pour qu'un chart cassé échoue avant la fusion. Il n'a pas besoin d'accès au cluster. Il n'est pas appelé directement par les projets, mais par les pipelines `service-trunk`.

Fichier : `.github/workflows/ci-helm-chart.yml` · Déclencheur : `workflow_call` · Runner : `sonu-github-arc`

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `release` | string | Nom de la release Helm | oui | |
| `namespace` | string | Namespace Kubernetes de la release | oui | |
| `chart` | string | Chemin du chart relatif à la racine, nom du chart dans `chart-repository`, ou adresse `oci://` | non | `helm` |
| `chart-repository` | string | URL du dépôt Helm qui contient le chart ; vide pour un chart du dépôt ou une adresse `oci://` | non | `""` |
| `chart-version` | string | Version d'un chart distant ; obligatoire pour un chart distant, refusée pour un chart du dépôt | non | `""` |
| `values-file` | string | Fichier passé à `--values` ; vide pour les valeurs par défaut du chart | non | `""` |
| `image-tag` | string | Tag de l'image, posé par `--set-string image.tag` ; vide pour garder la valeur du chart | non | `""` |

# Secrets

| Nom | Description | Requis |
| ------------ | ---------------------------------------- | ----- |
| `values` | Bloc de values YAML, passé à `--values` après `values-file` ; chaque texte de 4 caractères ou plus est masqué dans les logs | non |

# Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

# Fonctionnement

Job `render` (runner `sonu-github-arc`, conteneur `ubuntu:24.04`, 10 minutes) :

1. `actions/checkout@v4` du dépôt appelant.
2. Action [`deploy/helm-setup`](../deploy/helm-setup/README.md) avec `cluster-access: "false"` : Helm et yq, ni kubectl ni kubeconfig.
3. Action [`deploy/helm-template`](../deploy/helm-template/README.md) : `helm template` avec les mêmes options de chart et de values que le déploiement. Le rendu n'est jamais affiché, car il contient les secrets ; le log donne le nombre d'objets par type, ou le message de Helm en cas d'échec.

Le tag d'image reçu est posé comme au déploiement. Un pipeline sans image le laisse vide, et le rendu garde l'image du chart.

# Dépendances

- `$/deploy/helm-setup`, `$/deploy/helm-template`.

# Points d'attention

- Le rendu ne garantit pas que le déploiement réussira : un type d'objet inconnu du cluster, un champ que l'API refuse ou une application qui ne démarre pas ne sont pas détectés. Le chart n'est pas vérifié contre l'API du cluster.
- Sans cluster, la fonction `lookup` des templates ne trouve rien : un chart qui en dépend se rend autrement qu'au déploiement.
- `.Capabilities.APIVersions` ne connaît que les types natifs de Kubernetes : un chart qui s'arrête quand il ne trouve pas une API de CRD (par exemple `monitoring.coreos.com/v1`) échoue dans le job `chart`, alors qu'il se déploie dans un cluster qui a la CRD. La vérification ne peut pas être désactivée : un tel chart ne passe pas ce pipeline tant que son test sur `.Capabilities` n'est pas retiré ou rendu facultatif.
- Le tag d'image reçu est celui du commit, mais l'image n'existe pas encore au moment du rendu. Le rendu vérifie le chart, pas l'image.
- Une pull request de fork ou de Dependabot n'a pas accès aux secrets : le job échoue pour un projet qui passe un bloc `values`.
- Le job reçoit les secrets applicatifs sur les pull requests. Quiconque peut pousser une branche du dépôt peut déjà les lire en modifiant un workflow, donc les accès ne s'élargissent pas.
- Une valeur `null` dans le bloc `values` arrête le job et nomme la clé concernée : le secret GitHub n'existe pas ou n'est pas partagé avec le dépôt.
