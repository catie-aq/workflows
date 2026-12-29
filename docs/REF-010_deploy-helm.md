---
titre: Déploiement Helm
projet_id: REF-010
projet_name: Déploiement Helm
confidentiel: Public
revision: 0.3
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
| 0.2 | 16/12/2026 | Chart distant, image facultative, secrets applicatifs | Sébastien Delpeuch |
| 0.3 | 29/12/2026 | Appels des actions au commit du workflow, projets en `@v1` | Sébastien Delpeuch |

## Objet

Workflow de la phase `deploy`, sans thématique : installe ou met à jour une release Helm à partir d'un chart du dépôt appelant ou d'un chart distant (dépôt Helm ou adresse `oci://`), avec le tag d'image reçu en entrée ou sans image construite, et avec des values secrètes facultatives. En cas d'échec, relève l'état de la release dans les logs du job, puis revient à la dernière révision réussie. Il n'est pas appelé directement par les projets, mais par les pipelines `service-trunk`.

Fichier : `.github/workflows/deploy-helm.yml` · Déclencheur : `workflow_call` · Runner : `sonu-github-arc`

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `release` | string | Nom de la release Helm | oui | |
| `namespace` | string | Namespace Kubernetes, créé s'il n'existe pas | oui | |
| `chart` | string | Chemin du chart relatif à la racine, nom du chart dans `chart-repository`, ou adresse `oci://` | non | `helm` |
| `chart-repository` | string | URL du dépôt Helm qui contient le chart ; vide pour un chart du dépôt ou une adresse `oci://` | non | `""` |
| `chart-version` | string | Version d'un chart distant ; obligatoire pour un chart distant, refusée pour un chart du dépôt | non | `""` |
| `values-file` | string | Fichier passé à `--values` ; vide pour les valeurs par défaut du chart | non | `""` |
| `image-repository` | string | Nom de l'image, posé par `--set-string image.repository` (sortie `image` de `delivery-docker`) ; vide pour garder la valeur du chart | non | `""` |
| `image-tag` | string | Tag de l'image, posé par `--set-string image.tag` (sortie `image-tag` de `delivery-docker`) ; obligatoire quand `with-image` vaut `true` | non | `""` |
| `with-image` | boolean | Le déploiement porte une image construite par le pipeline ; `true` refuse un `image-tag` vide, `false` laisse l'image au chart et à ses values | non | `true` |
| `timeout` | string | `--timeout` de Helm pour l'upgrade et le retour arrière, 25 minutes au plus | non | `5m0s` |
| `environment` | string | Environment GitHub du job de déploiement (historique des déploiements, secrets et règles de protection de l'environment) ; vide pour aucun | non | `""` |
| `show-pod-logs` | boolean | Affiche les logs des conteneurs en cas d'échec ; `false` pour un dépôt appelant public | non | `false` |

# Secrets

| Nom | Description | Requis |
| ------------ | ---------------------------------------- | ----- |
| `KUBECONFIG` | Kubeconfig du cluster, secret d'organisation transmis par `secrets: inherit` | oui |
| `values` | Bloc de values YAML, passé à `--values` après `values-file` ; chaque texte de 4 caractères ou plus est masqué dans les logs | non |

# Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

# Fonctionnement

Job `deploy` (runner `sonu-github-arc`, conteneur `ubuntu:24.04`), groupe de concurrence `deploy-helm-<namespace>-<release>` sans annulation :

1. `actions/checkout@v4` du dépôt appelant.
2. Action [`deploy/helm-setup`](../deploy/helm-setup/README.md) : Helm, kubectl et yq à versions fixées, kubeconfig.
3. Action [`deploy/helm-revision`](../deploy/helm-revision/README.md) : dernière révision avant l'upgrade.
4. Action [`deploy/helm-upgrade`](../deploy/helm-upgrade/README.md) : `helm upgrade --install --wait`, avec le chart, ses values et l'image dans cet ordre de priorité croissante : chart, `values-file`, bloc `values`, image.
5. Si l'upgrade échoue : action [`deploy/helm-diagnose`](../deploy/helm-diagnose/README.md) (son propre échec ne masque pas celui du déploiement), puis action [`deploy/helm-rollback`](../deploy/helm-rollback/README.md).
6. Suppression du fichier kubeconfig, toujours.

Avec une image, le chart doit la lire dans `image.repository` et `image.tag` ; les pipelines renseignent les deux. Sans image (`with-image: false`), ces deux valeurs ne sont pas posées.

# Secrets applicatifs

Le projet compose le bloc `values` dans son appel, avec `toJSON` pour chaque valeur. `toJSON` met la valeur entre guillemets et échappe les caractères spéciaux, si bien qu'une valeur sur plusieurs lignes tient sur une seule :

```yaml
    secrets:
      KUBECONFIG: ${{ secrets.KUBECONFIG }}
      values: |
        oauth:
          clientSecret: ${{ toJSON(secrets.OAUTH_CLIENT_SECRET) }}
```

Le bloc passe à l'action sans jamais être affiché. Avant tout appel à Helm, chaque texte du bloc est déclaré masqué, ligne par ligne pour une valeur sur plusieurs lignes ; le masque vaut pour tout le job, diagnostic compris. Le bloc est écrit dans un fichier lisible par lui seul, passé à `--values`, puis supprimé à la fin de l'étape, échec compris.

- Un secret GitHub absent ou mal nommé donne `null` avec `toJSON`. Le job s'arrête alors en nommant la clé, sans afficher le bloc, au lieu de déployer une valeur vide. Pour un secret vraiment facultatif, écrire `toJSON(secrets.X || '')`. Constaté le 16/12/2026 : secret absent refusé en nommant sa clé, et valeur masquée dans un message d'erreur du cluster qui la recopiait.
- Un bloc qui n'est pas une table YAML (valeur posée sans `toJSON`, par exemple) est refusé avec un message qui ne cite pas son contenu.
- Un nombre sans guillemets est refusé en nommant la clé : YAML peut le modifier (`0123`) et Helm l'afficher sans masque. Un secret fait de chiffres passe par `toJSON` ; un nombre qui n'est pas secret (port, nombre de répliques) va dans `values-file`.
- Les textes de moins de 4 caractères ne sont pas masqués, car ils rendraient les logs illisibles.
- Helm fusionne les tables de values mais remplace les listes entières : le bloc ne peut pas modifier un seul élément d'une liste.
- Le bloc est composé par le job appelant, qui n'a pas d'environment : un secret défini seulement dans un environment GitHub n'y est pas lisible. Le `KUBECONFIG` d'un environment, lui, remplace celui de l'organisation.
- Un projet qui passe `values` liste ses secrets dans son appel au lieu de `secrets: inherit` ; `KUBECONFIG` reste obligatoire.

# Dépendances

- `$/deploy/helm-setup`, `$/deploy/helm-revision`, `$/deploy/helm-upgrade`, `$/deploy/helm-diagnose`, `$/deploy/helm-rollback`.

# Points d'attention

- La concurrence est portée par le job : deux déploiements de la même release, quel que soit le pipeline appelant, passent l'un après l'autre. Un déploiement en cours n'est jamais annulé, car un `helm upgrade` interrompu laisse la release en `pending-upgrade` et bloque les suivants. Si le job est annulé à la main pendant l'upgrade, le retour arrière ne s'exécute pas : débloquer avec `helm rollback`.
- Le job est limité à 60 minutes et doit contenir l'upgrade puis le retour arrière : au-delà de 25 minutes de `timeout`, un job tué en plein retour arrière laisserait la release en `pending-rollback`.
- Avec `environment`, un secret `KUBECONFIG` défini dans cet environment remplace celui de l'organisation, et ses règles de protection (approbation, branches autorisées) s'appliquent au déploiement.
- Pas d'arguments libres (`extra_args`, `extra_secret` de l'ancien `deploy-helm.yml`) : les options de chart sont des entrées typées et les secrets passent par le bloc `values`.
- Un chart distant sans `chart-version`, `chart-version` avec un chart du dépôt, `chart-repository` avec une adresse `oci://` ou avec un chart qui porte le nom d'un fichier ou d'un dossier du dépôt, et `with-image` sans `image-tag` sont refusés avec un message clair, avant tout appel à Helm.
- Les messages du diagnostic et du retour arrière sont en français, repris tels quels de l'ancien `deploy-helm.yml`.
