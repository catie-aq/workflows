---
titre: Action deploy/helm-template
---

# Action deploy/helm-template

Rend un chart Helm avec les options d'un déploiement, sans cluster, pour vérifier qu'il se construit. Le YAML rendu n'est jamais affiché, car il contient les secrets : le log donne le nombre d'objets par type, et le message de Helm en cas d'échec.

Fichier : `deploy/helm-template/action.yml` · Type : action composite

## Utilisation

```yaml
steps:
  - uses: actions/checkout@v4
  - uses: catie-aq/workflows/deploy/helm-setup@main
    with:
      cluster-access: "false"
  - uses: catie-aq/workflows/deploy/helm-template@main
    with:
      release: mon-service
      namespace: mon-namespace
      chart: helm
      values-file: helm/values.yaml
      image-tag: sha-0123abc
```

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `release` | string | Nom de la release Helm, comme au déploiement | oui | |
| `namespace` | string | Namespace Kubernetes, comme au déploiement | oui | |
| `chart` | string | Chemin du chart relatif à la racine, nom d'un chart d'un dépôt, ou référence `oci://` | oui | |
| `chart-repository` | string | URL du dépôt de charts, pour un chart distant | non | `""` |
| `chart-version` | string | Version d'un chart distant ; obligatoire pour un chart distant, refusée pour un chart du dépôt | non | `""` |
| `values-file` | string | Fichier passé à `--values` | non | `""` |
| `values` | string | Bloc YAML de valeurs secrètes, appliqué après `values-file` ; jamais affiché, chaque texte de 4 caractères ou plus est masqué | non | `""` |
| `image-tag` | string | Tag de l'image, posé par `--set-string image.tag` ; vide pour garder la valeur du chart | non | `""` |
| `kube-version` | string | Version de Kubernetes pour laquelle le chart est rendu (`--kube-version`) ; suit la version de kubectl de `deploy/helm-setup` | non | `1.35.12` |

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

## Fonctionnement

1. Composition des options de chart et de values par `chart_args`, le script que `deploy/helm-upgrade` utilise aussi : la vérification et le déploiement ne divergent pas (voir `deploy/helm-setup/README.md` pour les refus et le masquage des secrets).
2. `helm template <release> <chart> … --namespace <namespace> --include-crds --kube-version <kube-version>`, dont la sortie va dans un fichier du répertoire temporaire de `chart_args`, supprimé en fin d'étape.
3. Affichage des messages de Helm (avertissements compris), puis du nombre d'objets par type (`1 Secret`, `2 Service`…). En cas d'échec de Helm, l'étape affiche son message et sort en 1, sans jamais afficher le rendu.

## Dépendances

- `deploy/helm-setup`, à lancer plus tôt dans le même job, avec `cluster-access: "false"` si le job n'a pas de kubeconfig.

## Points d'attention

- L'action n'a pas d'entrée `image-repository` : il est forcé à vide, une variable du même nom dans l'environnement du job est ignorée.
- Le message d'erreur de Helm peut citer une valeur du bloc `values` : elle est masquée par `::add-mask::`, comme dans tout le job.
- L'étape ne pose aucun `trap EXIT` de plus : celui de `chart_args` supprime les fichiers temporaires.
- Une valeur `null` dans le bloc `values` arrête l'étape : le secret GitHub n'existe pas ou n'est pas partagé avec le dépôt.
- Helm remplace les listes entières au lieu de les fusionner : un bloc ne peut pas modifier un seul élément d'une liste du chart.
