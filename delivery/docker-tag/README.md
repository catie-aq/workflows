---
titre: Action delivery/docker-tag
---

# Action delivery/docker-tag

Ajoute le tag de version `X.Y.Z` à une image déjà poussée sous `sha-<commit>`, sans la reconstruire. Une version déjà publiée n'est jamais remplacée.

Fichier : `delivery/docker-tag/action.yml` · Type : action composite

## Utilisation

```yaml
steps:
  - uses: docker/setup-buildx-action@v4
  - uses: docker/login-action@v3
    with:
      registry: ghcr.io
      username: ${{ github.actor }}
      password: ${{ secrets.GITHUB_TOKEN }}
  - uses: catie-aq/workflows/delivery/docker-tag@v1
    with:
      image: ghcr.io/<propriétaire>/<dépôt>
      source-tag: sha-${{ github.sha }}
      version: "1.4.0"
      commit: ${{ github.sha }}
```

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `image` | string | Nom de l'image sans tag, par exemple `ghcr.io/<propriétaire>/<dépôt>` | oui | |
| `source-tag` | string | Tag déjà poussé, `sha-<commit>` | oui | |
| `version` | string | Version à ajouter comme tag, `X.Y.Z` | oui | |
| `commit` | string | Commit dont l'image a été construite, comparé à son label de révision | oui | |

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

## Fonctionnement

`tag.sh` reçoit les entrées par `env:` :

1. refuse une version qui n'est pas de la forme `X.Y.Z`, avant tout appel à Docker ;
2. lit `<image>:<version>` avec `docker buildx imagetools inspect` ;
3. si le tag n'existe pas (erreur qui se termine par `<image>:<version>: not found`), l'ajoute à `<image>:<source-tag>` avec `docker buildx imagetools create --prefer-index=false` : la version a la même empreinte que `<image>:<source-tag>` ;
4. si le tag existe et que son label `org.opencontainers.image.revision` vaut `commit`, ne fait rien et réussit : le job peut être relancé ;
5. si le label est différent ou absent, échoue ;
6. toute autre erreur de lecture (droits, réseau, délai) fait échouer l'action, avec l'erreur de Docker.

## Dépendances

Aucune action. `docker` avec buildx, et `jq`, fournis par le runner.

## Points d'attention

- Le job doit être connecté au registre, avec buildx installé : l'action ne fait ni l'un ni l'autre.
- Sur GHCR, supprimer un tag supprime l'image avec tous ses tags : supprimer `X.Y.Z` supprime aussi `sha-<commit>`.
- Une image sans le label `org.opencontainers.image.revision` ne peut pas être reconnue : une relance après la pose du tag échoue. `delivery/docker-build` pose ce label.
