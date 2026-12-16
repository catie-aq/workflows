---
titre: Action deploy/helm-upgrade
---

# Action deploy/helm-upgrade

Installe ou met à jour une release Helm à partir d'un chart du dépôt ou d'un chart distant, et attend qu'elle soit prête, avec des valeurs secrètes et, si le projet a une image, le tag posé dans `image.tag`. Utilisée par le workflow `deploy-helm`.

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

Chart distant, sans image, avec des valeurs secrètes :

```yaml
  - uses: catie-aq/workflows/deploy/helm-upgrade@main
    with:
      release: mon-service
      namespace: mon-namespace
      chart: mon-chart
      chart-repository: https://exemple.org/charts
      chart-version: 1.2.3
      with-image: "false"
      values: |
        secret:
          password: ${{ toJSON(secrets.MOT_DE_PASSE) }}
```

Le bloc `values` est une table YAML dont chaque valeur est composée avec `toJSON` (le JSON est du YAML valide), qui met la valeur entre guillemets et échappe les caractères spéciaux. Un secret facultatif s'écrit `toJSON(secrets.X || '')`.

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `release` | string | Nom de la release Helm | oui | |
| `namespace` | string | Namespace Kubernetes, créé s'il n'existe pas | oui | |
| `chart` | string | Chemin du chart relatif à la racine, nom d'un chart d'un dépôt, ou référence `oci://` | oui | |
| `chart-repository` | string | URL du dépôt de charts, pour un chart distant ; vide pour un chart du dépôt ou une référence `oci://` | non | `""` |
| `chart-version` | string | Version d'un chart distant ; obligatoire pour un chart distant, refusée pour un chart du dépôt | non | `""` |
| `values-file` | string | Fichier passé à `--values` ; vide pour les valeurs par défaut du chart | non | `""` |
| `values` | string | Bloc YAML de valeurs secrètes, appliqué après `values-file` ; jamais affiché, chaque texte de 4 caractères ou plus est masqué | non | `""` |
| `image-repository` | string | Nom de l'image, posé par `--set-string image.repository` ; vide pour garder la valeur du chart | non | `""` |
| `image-tag` | string | Tag de l'image, posé par `--set-string image.tag` ; obligatoire tant que `with-image` vaut `"true"` | non | `""` |
| `with-image` | string | exactement `"true"` (projet avec une image) ou `"false"` (`image-repository` et `image-tag` sont ignorés) ; toute autre valeur est refusée | non | `"true"` |
| `timeout` | string | `--timeout` de Helm | non | `5m0s` |

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

## Fonctionnement

1. Refus d'un `with-image` qui n'est ni `true` ni `false`, puis d'un `image-tag` vide quand il vaut `"true"`, avant tout appel à Helm. Avec `"false"`, `image-repository` et `image-tag` sont ignorés.
2. Composition des options de chart et de values par `chart_args` (voir `deploy/helm-setup/README.md` : refus, masquage des secrets, fichier temporaire supprimé en fin d'étape).
3. `helm upgrade <release> <chart> [--repo <chart-repository>] [--version <chart-version>] [--values <values-file>] [--values <bloc>] [--set-string image.repository=<image-repository>] [--set-string image.tag=<image-tag>] --install --wait --timeout <timeout> --namespace <namespace> --create-namespace`.

Pour un appelant actuel (chart du dépôt, image, pas de bloc), les options de la commande sont inchangées.

## Dépendances

- `deploy/helm-setup` (Helm, yq, `chart-args.sh`), à lancer plus tôt dans le même job.

## Points d'attention

- Pas de `--atomic` : son retour arrière effacerait les pods en échec avant le diagnostic. Le retour arrière est fait par `deploy/helm-rollback`.
- L'étape ne pose aucun `trap EXIT` de plus : celui de `chart_args` supprime le fichier des secrets.
- Les dépendances du chart (`helm dependency build`) ne sont pas gérées.
