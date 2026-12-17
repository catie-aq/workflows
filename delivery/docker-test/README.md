---
titre: Action delivery/docker-test
---

# Action delivery/docker-test

Démarre une image chargée dans le Docker du runner par `delivery/docker-build` (entrée `load`), avec un fichier Compose du dépôt, et attend que son `healthcheck` passe. L'image n'est pas poussée : l'action sert à la tester avant sa poussée. Utilisée par le workflow `delivery-docker`. Les services et conteneurs sont supprimés en fin d'étape, qu'elle réussisse ou non.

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
    entrypoint: sleep infinity
    healthcheck:
      test: ["CMD", "mon-outil", "--version"]
      interval: 1s
      retries: 10
```

`entrypoint` remplace l'`ENTRYPOINT` et le `CMD` de l'image. Avec `command: sleep infinity`, une image qui a un `ENTRYPOINT` recevrait `sleep infinity` en arguments et s'arrêterait. La commande `sleep` doit exister dans l'image.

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
   2. refuse une image absente du Docker du runner ;
   3. `docker compose up --detach --no-build --pull missing --wait --wait-timeout 120` ; en cas d'échec (fichier invalide, image annexe introuvable, conteneur arrêté, `healthcheck` en échec ou pas encore sain après 2 minutes), affiche l'état et les logs des conteneurs puis échoue ;
   4. vérifie qu'au moins un conteneur fait tourner exactement `image` et que son `healthcheck` est `healthy` ; sinon échoue, car rien n'a été testé ;
   5. à la sortie, supprime les conteneurs et volumes du projet (`down --volumes --remove-orphans`).

## Dépendances

- `docker/setup-compose-action@v2`.

## Points d'attention

- Le `healthcheck` du service qui fait tourner `${IMAGE}` est déclaré dans le fichier Compose ou dans le Dockerfile (`HEALTHCHECK`) : sans lui, `--wait` accepterait un conteneur qui s'arrête une seconde plus tard, et l'action échoue. Il doit interroger le produit (requête sur le port, `<outil> --version`) : un `healthcheck` qui lance `true`, ou un conteneur qui redémarre en boucle, ne prouve rien et serait accepté.
- Les chemins relatifs du fichier Compose (volumes, `env_file`) partent du dossier de ce fichier.
- L'image doit déjà être dans le Docker du runner (`docker-build` avec `load: "true"`) : sinon l'action échoue avant Compose, avec un message qui le dit. Compose reçoit `--no-build` et `--pull missing` : il ne construit rien et ne télécharge que les images absentes, donc un `pull_policy: always` du fichier ne remplace pas l'image construite par une image publiée. Un service annexe (base de données) est téléchargé s'il manque.
- Le runner doit disposer de Docker ; le job n'a pas de conteneur.
- Aucune entrée n'accepte de commande ou d'arguments libres : le comportement du service vient du fichier Compose du dépôt.
