---
titre: Action delivery/docker-test
---

# Action delivery/docker-test

Démarre une image chargée dans le Docker du runner par `delivery/docker-build` (entrée `load`), avec un fichier Compose du dépôt, et attend que son `healthcheck` passe. L'image n'est pas poussée : l'action sert à la tester avant sa poussée. Les services et conteneurs sont supprimés en fin d'étape, qu'elle réussisse ou non.

Fichier : `delivery/docker-test/action.yml` · Type : action composite

## Utilisation

```yaml
steps:
  - uses: actions/checkout@v4
  - id: build
    uses: catie-aq/workflows/delivery/docker-build@main
    with:
      load: "true"
  - uses: catie-aq/workflows/delivery/docker-test@main
    with:
      image: ${{ steps.build.outputs.image }}:${{ steps.build.outputs.image-tag }}
      test-file: compose.test.yml
```

Le fichier Compose lit l'image dans la variable `IMAGE`, que l'action renseigne :

```yaml
services:
  app:
    image: ${IMAGE}
    healthcheck:
      test: ["CMD", "wget", "-q", "-O", "/dev/null", "http://127.0.0.1:8080"]
      interval: 1s
      retries: 10
```

Pour un outil sans serveur, le service reste en vie et le `healthcheck` lance l'outil :

```yaml
services:
  app:
    image: ${IMAGE}
    command: sleep infinity
    healthcheck:
      test: ["CMD", "mon-outil", "--version"]
      interval: 1s
      retries: 10
```

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `image` | string | Référence complète de l'image à tester, `<nom>:<tag>` | oui | |
| `test-file` | string | Fichier Compose qui démarre l'image avec un `healthcheck`, relatif à la racine du dépôt | oui | |

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

## Fonctionnement

1. `docker/setup-compose-action@v2`, version `v5.8.1` : les runners ont Docker et buildx, pas Docker Compose.
2. `start.sh`, avec `IMAGE`, `TEST_FILE` et un nom de projet Compose `docker-test-<run_id>` passés par `env:` :
   1. refuse un fichier absent (`No file <chemin> in the repository (test-file).`) avant d'appeler Compose ;
   2. `docker compose up --detach --no-build --wait --wait-timeout 120` ; en cas d'échec ou de délai de 2 minutes, affiche l'état et les logs des conteneurs puis échoue ;
   3. vérifie qu'au moins un conteneur fait tourner exactement `image` et que son `healthcheck` est `healthy` ; sinon échoue, car rien n'a été testé ;
   4. à la sortie, supprime les conteneurs et volumes du projet (`down --volumes --remove-orphans`).

## Dépendances

- `docker/setup-compose-action@v2`.

## Points d'attention

- Le fichier Compose doit déclarer un `healthcheck` sur le service qui fait tourner `${IMAGE}` : sans lui, `--wait` accepterait un conteneur qui s'arrête une seconde plus tard, et l'action échoue.
- L'image doit déjà être dans le Docker du runner : `build` avec `load: "true"`. `--no-build` interdit à Compose de la construire ou de la télécharger sous un autre nom.
- Le runner doit disposer de Docker ; le job n'a pas de conteneur.
- Aucune entrée n'accepte de commande ou d'arguments libres : le comportement du service vient du fichier Compose du dépôt.
