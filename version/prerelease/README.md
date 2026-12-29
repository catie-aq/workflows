---
titre: Action version/prerelease
---

# Action version/prerelease

Pose le label `patch` sur une PR sans niveau et donne sa pré-version (`check`), crée les labels qui manquent dans le dépôt (`labels`), ou supprime les pré-versions qu'une release remplace (`clean`). Les releases sont faites par [`version/tagpr`](../tagpr/README.md). Utilisée par les workflows `version-plan` et `version-publish`.

Fichier : `version/prerelease/action.yml` · Type : action composite

## Utilisation

```yaml
steps:
  - uses: actions/checkout@v4
    with:
      ref: ${{ inputs.commit }}
      fetch-depth: 0
      persist-credentials: false
  - id: check
    uses: catie-aq/workflows/version/prerelease@main
    with:
      mode: check
      pull-request: ${{ inputs.pull-request }}
      token: ${{ github.token }}
```

Le job tourne dans une image qui contient `python3` et `git` (par exemple `python:3.12`). Les tags sont nécessaires (`fetch-depth: 0`).

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `mode` | string | `check` (labels et pré-version d'une PR), `labels` (crée ceux qui manquent) ou `clean` (après une release) | oui | |
| `pull-request` | string | Pour `check` : numéro de la PR | non | `""` |
| `version` | string | Pour `clean` : version qui vient de sortir, `X.Y.Z` | non | `""` |
| `prereleases` | string | Avec `false`, le label `prerelease` n'est ni créé par `labels` ni pris en compte par `check` | non | `true` |
| `token` | string | Jeton en écriture sur les PR pour `check` et `labels`, sur le contenu pour `clean` | oui | |

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |
| `version` | Pré-version `X.Y.Z.devN`, vide sans le label `prerelease` |

## Fonctionnement

Échec avec un message `::error title=version::` si `mode` ne vaut ni `check`, ni `labels`, ni `clean`. Le reste est dans `prerelease.py`, en bibliothèque standard.

Mode `check` :

1. Lit les labels de la PR par l'API, au moment du run. Le niveau est le plus fort de `major`, `minor` et `patch` ; sans aucun des trois, c'est `patch`.
2. Pose le label de ce niveau s'il manque et retire les autres labels de niveau. La PR de release, reconnue à son label `tagpr` ou à sa branche `tagpr-from-*`, n'est pas modifiée. Si le jeton n'a pas le droit d'écrire (PR de fork ou de Dependabot), une notice le dit et le niveau compte quand même.
3. Avec le label `prerelease`, et sauf si `prereleases` vaut `false`, la pré-version est le plus haut tag `X.Y.Z` monté selon ce niveau, suivi de `.dev` et du numéro du run. Sans tag `X.Y.Z`, le calcul part de `0.0.0`. Les autres tags (`v3.0.0`, `1.2`, `2.0.0.dev4`) sont ignorés.
4. Si le commit a déjà une pré-version du même `X.Y.Z` (run relancé, changement de label), il la garde. Si le tag calculé existe sur un autre commit, échec avec un message qui demande un nouveau commit.

| Dernière release | Label | Pré-version du run 57 |
| ------------ | ------------ | ------------ |
| `0.10.0` | `major` | `1.0.0.dev57` |
| `0.10.0` | `minor` | `0.11.0.dev57` |
| `0.10.0` | `patch` | `0.10.1.dev57` |

Mode `labels` : crée les labels `major`, `minor`, `patch` et `prerelease` absents du dépôt (sans `prerelease` si `prereleases` vaut `false`), avec leur couleur et leur description. Un label qui existe déjà n'est pas modifié. tagpr crée lui-même les siens (`tagpr`, `tagpr:minor`, `tagpr:major`).

Mode `clean` : supprime la release GitHub puis le tag de chaque `X.Y.Z.devN` dont `X.Y.Z` est inférieur ou égal à `version`. La release `0.3.0` supprime ainsi `0.2.1.dev3` et `0.3.0.dev12`, et laisse `0.3.1.dev13`.

Les tests unitaires sont dans `test_prerelease.py` et tournent dans la section lint de `internal.yml`.

## Dépendances

Aucune.

## Points d'attention

- Le numéro vient du label de la seule PR. Les PR déjà fusionnées et pas encore publiées ne sont pas prises en compte : la release suivante peut avoir un numéro plus haut.
- Pour `check`, donner le jeton du workflow et non celui d'une App : un label posé par une App lancerait un second run.
- N est `github.run_number`, unique dans un workflow. Il repart de 1 si le fichier appelant est renommé.
- `clean` supprime aussi les pré-versions créées à la main, si leur tag a la forme `X.Y.Z.devN`.
- Les labels `tagpr:minor` et `tagpr:major` ne sont pas lus : `prerelease` posé sur la PR de release donne une pré-version de niveau `patch`.
