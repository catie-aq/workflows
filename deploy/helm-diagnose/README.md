---
titre: Action deploy/helm-diagnose
---

# Action deploy/helm-diagnose

Après un upgrade en échec, relève l'état de la release dans les logs et le résumé du job : révisions, charges de travail, pods non prêts, événements et logs des conteneurs. Utilisée par le workflow `deploy-helm`.

Fichier : `deploy/helm-diagnose/action.yml` · Type : action composite

## Utilisation

```yaml
steps:
  - id: upgrade
    uses: catie-aq/workflows/deploy/helm-upgrade@main
    with: {...}
  - if: failure() && steps.upgrade.outcome == 'failure'
    continue-on-error: true
    uses: catie-aq/workflows/deploy/helm-diagnose@main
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
| `show-pod-logs` | string | `true` pour afficher les logs des conteneurs ; `false` pour un dépôt appelant public | non | `false` |
| `log-lines` | string | Nombre de lignes de logs par conteneur | non | `50` |

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

## Fonctionnement

Si l'upgrade n'a créé aucune révision (erreur de rendu du chart, `--dry-run`), l'action s'arrête là. Sinon elle affiche, pour la release :

- les cinq dernières révisions et leur statut ;
- les Deployment, StatefulSet, DaemonSet et Job de la release (annotation `meta.helm.sh/release-name` ou label `app.kubernetes.io/instance`) et leurs réplicas prêts ;
- les pods non prêts : phase, nœud, état de chaque conteneur et conteneur d'init, conditions en échec ;
- les 40 derniers événements du namespace sur ces pods, leurs ReplicaSet ou Job, leurs PVC et les charges de travail de la release ;
- si `show-pod-logs` vaut `true`, les dernières lignes de logs de chaque conteneur des pods non prêts (et de l'exécution précédente après un redémarrage), 20 conteneurs au plus.

Un résumé (pods non prêts, dix derniers événements `Warning`) est ajouté au résumé du job. Logique reprise du `deploy-helm.yml` de `generic_workflows`.

## Points d'attention

- Helm ne pose pas l'annotation `meta.helm.sh/release-name` sur les hooks : un Job de hook n'est trouvé que si le chart lui met le label `app.kubernetes.io/instance`.
- Les messages d'événements peuvent citer des noms de Secret ou de ConfigMap, jamais leur contenu.
