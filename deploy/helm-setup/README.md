---
titre: Action deploy/helm-setup
---

# Action deploy/helm-setup

Installe Helm et kubectl à des versions fixées, avec vérification des sommes SHA-256, et écrit le kubeconfig pour les étapes suivantes du job. Utilisée par le workflow `deploy-helm`.

Fichier : `deploy/helm-setup/action.yml` · Type : action composite

## Utilisation

```yaml
steps:
  - uses: catie-aq/workflows/deploy/helm-setup@main
    with:
      kubeconfig: ${{ secrets.KUBECONFIG }}
```

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `kubeconfig` | string | Contenu du kubeconfig | oui | |
| `helm-version` | string | Version de Helm | non | `v3.16.4` |
| `kubectl-version` | string | Version de kubectl | non | `v1.29.15` |

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

## Fonctionnement

1. Installation de `curl`, `jq` et `ca-certificates` avec `apt-get` s'ils manquent.
2. Téléchargement de Helm et de kubectl, vérification de leur somme SHA-256, installation dans `/usr/local/bin`.
3. Écriture du kubeconfig dans `$RUNNER_TEMP/kubeconfig` (droits 600) et export de `KUBECONFIG` pour la suite du job. Échec explicite si le kubeconfig est vide.

## Points d'attention

- À lancer dans un conteneur Debian ou Ubuntu.
- Le fichier kubeconfig reste dans `$RUNNER_TEMP` jusqu'à la fin du job : le workflow appelant le supprime dans une dernière étape `if: always()`.
- Kubeconfig vide : le secret d'organisation `KUBECONFIG` n'est pas accessible au dépôt appelant.
