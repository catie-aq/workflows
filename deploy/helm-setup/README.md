---
titre: Action deploy/helm-setup
---

# Action deploy/helm-setup

Installe Helm, yq et, avec accès au cluster, kubectl, à des versions fixées et avec vérification des sommes SHA-256, puis écrit le kubeconfig pour les étapes suivantes du job et masque l'adresse du cluster dans les logs. Utilisée par le workflow `deploy-helm`, qui l'appelle avant `deploy/helm-upgrade`, et par le workflow de vérification du chart, qui l'appelle avant `deploy/helm-template`. Le script `chart-args.sh`, rangé ici, est le seul code partagé avec ces deux actions : il compose leurs options de chart et de values.

Fichier : `deploy/helm-setup/action.yml` · Type : action composite

## Utilisation

```yaml
steps:
  - uses: catie-aq/workflows/deploy/helm-setup@main
    with:
      kubeconfig: ${{ secrets.KUBECONFIG }}
```

Pour seulement rendre un chart, sans cluster :

```yaml
steps:
  - uses: catie-aq/workflows/deploy/helm-setup@main
    with:
      cluster-access: "false"
```

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `cluster-access` | string | `"true"` installe kubectl et écrit le kubeconfig ; `"false"` ne fait ni l'un ni l'autre ; toute autre valeur est refusée | non | `"true"` |
| `kubeconfig` | string | Contenu du kubeconfig, obligatoire quand `cluster-access` vaut `"true"` | non | `""` |
| `helm-version` | string | Version de Helm | non | `v3.16.4` |
| `kubectl-version` | string | Version de kubectl | non | `v1.35.12` |
| `yq-version` | string | Version de yq ; seules les versions dont la somme est écrite dans l'action sont acceptées | non | `v4.55.1` |

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

## Fonctionnement

1. Contrôle de `cluster-access`, avant toute installation : exactement `true` ou `false`, sinon l'étape échoue.
2. Installation de `curl`, `jq` et `ca-certificates` avec `apt-get` s'ils manquent. Chaque téléchargement de l'action est limité en temps et retenté : un miroir qui ne répond plus fait échouer l'étape en quelques minutes, au lieu de bloquer le déploiement jusqu'à la limite du job. Constaté le 16/12/2026 : `apt-get` resté bloqué une heure. Les téléchargements de `curl` (Helm, yq, kubectl) sont retentés trois fois après toute erreur, connexion refusée comprise, grâce à `--retry-all-errors`. Constaté le 17/12/2026 : avec `--retry` seul, une connexion refusée par le serveur de Helm a fait échouer le job au premier essai.
3. Téléchargement de Helm, vérification de sa somme SHA-256, installation dans `/usr/local/bin`.
4. Installation de yq : la somme SHA-256 de `amd64` et de `arm64` est écrite dans l'action, comparée à celle du fichier `checksums` publié avec la release, puis au binaire téléchargé. yq lit le bloc de values secrètes de `chart-args.sh`.
5. Avec `cluster-access: "true"` seulement : téléchargement de kubectl et vérification de sa somme, puis écriture du kubeconfig dans `$RUNNER_TEMP/kubeconfig` (droits 600) et export de `KUBECONFIG` pour la suite du job. Échec explicite si le kubeconfig est vide.
6. L'hôte de chaque cluster du kubeconfig est masqué dans les logs du job (`::add-mask::`), ainsi que les adresses IP derrière lui si c'est un nom. GitHub masque le secret en entier, pas l'adresse qu'il contient, et `kubectl` comme `helm` l'écrivent dans leurs erreurs de connexion.

### Script `chart-args.sh`

Fichier à sourcer (`source "$GITHUB_ACTION_PATH/../helm-setup/chart-args.sh"; chart_args`), qui ne lance rien tout seul. Il lit `CHART`, `CHART_REPOSITORY`, `CHART_VERSION`, `VALUES_FILE`, `VALUES`, `IMAGE_REPOSITORY` et `IMAGE_TAG`, et remplit le tableau `CHART_ARGS` dans cet ordre : chart, `--repo`, `--version`, `--values` (fichier), `--values` (bloc), `--set-string image.repository`, `--set-string image.tag`. Les valeurs vont donc, de la plus faible à la plus forte : chart, fichier, bloc, image.

Il refuse, par une ligne `::error title=helm chart::` et la sortie 1 :

- un chart distant (`chart-repository` ou référence `oci://`) sans `chart-version` ;
- `chart-version` avec un chart du dépôt, que Helm ignorerait en silence ;
- `chart-repository` avec un chart `oci://` ;
- `chart-repository` quand un fichier ou un dossier du dépôt porte le nom du chart : Helm 3 le prendrait à la place du chart distant et ignorerait `chart-version`, sans message ;
- `image-repository` sans `image-tag` ;
- un bloc `VALUES` qui n'est pas une table YAML, ou qui compte plusieurs documents (un `---` initial est accepté), sans en citer le contenu ;
- un bloc dont la valeur est `null` : le secret GitHub n'existe pas ou n'est pas partagé avec le dépôt. Seul un bloc vide ou fait de commentaires compte comme absence de bloc ;
- une valeur `null` dans le bloc, en nommant sa clé quand le `null` est écrit (comme le fait `toJSON`) ; pour une valeur vide ou un mot seul entre accolades, seule la clé parente est nommée, car la clé elle-même peut être un secret ;
- un nombre dans le bloc, en nommant sa clé : Helm pourrait l'afficher sans masque et YAML peut le modifier (`12345678` devient `1.2345678e+07`). Un secret est un texte, écrit avec `toJSON(secrets.X)` ; un nombre qui n'est pas un secret va dans `values-file`. Les booléens sont acceptés.

Le bloc n'est jamais affiché, ni aucune valeur refusée. Avant tout appel à Helm, chaque ligne de chaque texte de 4 caractères ou plus est déclarée par `::add-mask::` (les `%` et les retours chariot sont échappés). Les textes de moins de 4 caractères ne sont pas masqués, pour ne pas rendre les logs illisibles. Le bloc est ensuite écrit dans un répertoire privé (`CHART_WORK`, droits 700, fichier en 600) que l'unique `trap EXIT` de l'étape supprime, échec compris. L'étape appelante ne doit donc pas poser d'autre `trap EXIT`. Un bloc vide, ou qui ne contient que des commentaires, n'ajoute aucun `--values`.

## Points d'attention

- À lancer dans un conteneur Debian ou Ubuntu.
- Pour ajouter une version de yq, ajouter ses deux sommes SHA-256 dans l'étape « Install yq » de l'action.
- Le fichier kubeconfig reste dans `$RUNNER_TEMP` jusqu'à la fin du job : le workflow appelant le supprime dans une dernière étape `if: always()`.
- Kubeconfig vide avec `cluster-access: "true"` : le secret d'organisation `KUBECONFIG` n'est pas accessible au dépôt appelant.
