---
titre: Action deploy/helm-rollback
---

# Action deploy/helm-rollback

Après un upgrade en échec, revient à la dernière révision réussie, ou désinstalle la release s'il n'y en a aucune, comme le ferait `--atomic`. Utilisée par le workflow `deploy-helm`.

Fichier : `deploy/helm-rollback/action.yml` · Type : action composite

## Utilisation

```yaml
steps:
  - if: failure() && steps.upgrade.outcome == 'failure'
    uses: catie-aq/workflows/deploy/helm-rollback@main
    with:
      release: mon-service
      namespace: mon-namespace
      revision-before: ${{ steps.before.outputs.revision }}
```

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `release` | string | Nom de la release Helm | oui | |
| `namespace` | string | Namespace Kubernetes de la release | oui | |
| `revision-before` | string | Dernière révision avant l'upgrade (sortie de `deploy/helm-revision`) | oui | |
| `timeout` | string | `--timeout` de Helm pour le retour arrière ou la désinstallation | non | `5m0s` |

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

## Fonctionnement

Selon `helm history` :

- dernière révision `pending-*` (une autre opération Helm en cours) : avertissement, aucune action ;
- aucune révision créée par l'upgrade, ou release absente : aucune action ;
- révision créée par l'upgrade et en `failed` : `helm rollback --wait` vers la dernière révision `deployed` ou `superseded`, ou `helm uninstall --wait` s'il n'y en a aucune (premier déploiement en échec) ;
- toute autre erreur de `helm history` (droits, cluster injoignable) : l'étape échoue.

Logique reprise du `deploy-helm.yml` de `generic_workflows`.
