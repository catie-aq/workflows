---
titre: Action deploy/helm-revision
---

# Action deploy/helm-revision

Lit la dernière révision d'une release Helm, ou `0` si la release n'existe pas encore. Appelée avant `deploy/helm-upgrade` pour que le diagnostic et le retour arrière sachent si l'upgrade a créé une révision.

Fichier : `deploy/helm-revision/action.yml` · Type : action composite

## Utilisation

```yaml
steps:
  - uses: catie-aq/workflows/deploy/helm-setup@main
    with:
      kubeconfig: ${{ secrets.KUBECONFIG }}
  - id: before
    uses: catie-aq/workflows/deploy/helm-revision@main
    with:
      release: mon-service
      namespace: mon-namespace
```

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `release` | string | Nom de la release Helm | oui | |
| `namespace` | string | Namespace Kubernetes de la release | oui | |

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |
| `revision` | Dernière révision, `0` si la release n'existe pas |

## Fonctionnement

`helm history --max 1` : numéro de la dernière révision, `0` si Helm répond `release: not found`. Toute autre erreur (droits, cluster injoignable) fait échouer l'étape, ce qui annule le déploiement.
