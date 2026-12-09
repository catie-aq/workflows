---
titre: Action deploy/helm-upgrade
---

# Action deploy/helm-upgrade

Installe ou met à jour une release Helm à partir d'un chart du dépôt et attend qu'elle soit prête, avec le tag d'image posé dans `image.tag`. Utilisée par le workflow `deploy-helm`.

Fichier : `deploy/helm-upgrade/action.yml` · Type : action composite

## Utilisation

```yaml
steps:
  - uses: catie-aq/workflows/deploy/helm-setup@main
    with:
      kubeconfig: ${{ secrets.KUBECONFIG }}
  - uses: catie-aq/workflows/deploy/helm-upgrade@main
    with:
      release: mon-service
      namespace: mon-namespace
      chart: helm
      image-tag: sha-0123abc
```

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `release` | string | Nom de la release Helm | oui | |
| `namespace` | string | Namespace Kubernetes, créé s'il n'existe pas | oui | |
| `chart` | string | Chemin du chart, relatif à la racine | oui | |
| `values-file` | string | Fichier passé à `--values` ; vide pour les valeurs par défaut du chart | non | `""` |
| `image-repository` | string | Nom de l'image, posé par `--set-string image.repository` ; vide pour garder la valeur du chart | non | `""` |
| `image-tag` | string | Tag de l'image, posé par `--set-string image.tag` | oui | |
| `timeout` | string | `--timeout` de Helm | non | `5m0s` |

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

## Fonctionnement

`helm upgrade <release> <chart> --install --wait --timeout <timeout> --namespace <namespace> --create-namespace --set-string image.tag=<image-tag>`, plus `--set-string image.repository=<image-repository>` et `--values <values-file>` s'ils sont fournis.

## Points d'attention

- Pas de `--atomic` : son retour arrière effacerait les pods en échec avant le diagnostic. Le retour arrière est fait par `deploy/helm-rollback`.
- Les dépendances du chart (`helm dependency build`) ne sont pas gérées.
