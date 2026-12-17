---
titre: Action delivery/docker-build
---

# Action delivery/docker-build

Construit l'image Docker du dépôt extrait et, si `push` vaut `true`, la pousse sur GHCR avec le tag immuable `sha-<commit>`. Utilisée par le workflow `delivery-docker`.

Fichier : `delivery/docker-build/action.yml` · Type : action composite

## Utilisation

```yaml
steps:
  - uses: actions/checkout@v4
  - uses: catie-aq/workflows/delivery/docker-build@main
    with:
      push: "true"
```

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `context` | string | Contexte de construction, relatif à la racine | non | `.` |
| `file` | string | Chemin du Dockerfile ; vide pour `<context>/Dockerfile` | non | `""` |
| `target` | string | Étape d'un Dockerfile multi-étapes ; ajoutée en suffixe `-<target>` au tag | non | `""` |
| `push` | string | `true` pour pousser l'image, `false` pour construire seulement | non | `false` |
| `load` | string | `true` pour charger l'image dans le Docker du runner, où une étape suivante peut la démarrer (`delivery/docker-test`) | non | `false` |

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |
| `image` | Nom de l'image, `ghcr.io/<propriétaire>/<dépôt>` en minuscules |
| `image-tag` | Tag de l'image, `sha-<commit>` ou `sha-<commit>-<target>` |

## Fonctionnement

1. Calcul du nom (`ghcr.io/<dépôt>` en minuscules) et du tag (`sha-<commit>`, suffixe `-<target>`).
2. Si `push` : connexion à `ghcr.io` avec `docker/login-action@v3` et le `GITHUB_TOKEN` du job.
3. `docker/setup-buildx-action@v4`.
4. `docker/build-push-action@v6` avec les labels OCI `source` et `revision` ; `load` est transmis tel quel, `push` ne change pas.

## Points d'attention

- Le runner doit disposer de Docker ; le job n'a pas de conteneur.
- Pousser demande la permission `packages: write`, accordée par le dépôt appelant.
- `load` et `push` ensemble publient l'image avant tout test : pour tester avant de pousser, construire avec `load` seul, tester avec `delivery/docker-test`, puis pousser.
