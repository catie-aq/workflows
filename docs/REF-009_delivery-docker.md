---
titre: Livraison d'image Docker
projet_id: REF-009
projet_name: Livraison d'image Docker
confidentiel: Public
revision: 0.2
authors:
  - nom: Sébastien Delpeuch
    email: s.delpeuch@catie.fr
date: Décembre 2026
---

# Contexte

## Historique des versions

| Version | Date | Motif | Auteur |
| -------- | ---------------- | ------------------------------------------- | -------------------- |
| 0.1 | 09/12/2026 | Création | Sébastien Delpeuch |
| 0.2 | 17/12/2026 | Entrée `test-file` : image démarrée avant d'être poussée ; jeton du job absent de `.git/config` | Sébastien Delpeuch |

## Objet

Workflow de la phase `delivery`, sans thématique : construit l'image Docker du dépôt appelant et, si on le lui demande, la pousse sur GHCR avec le tag `sha-<commit>`. Avec un fichier de test, l'image est démarrée avant d'être poussée. Il n'est pas appelé directement par les projets, mais par les pipelines `service-trunk`, par `pipeline-docker-artifact-trunk` et par `pipeline-docker-artifact-release`. Seuls les deux derniers proposent le test.

Fichier : `.github/workflows/delivery-docker.yml` · Déclencheur : `workflow_call` · Runner : `sonu-github-arc`

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `context` | string | Contexte de construction, relatif à la racine | non | `.` |
| `file` | string | Chemin du Dockerfile ; vide pour `<context>/Dockerfile` | non | `""` |
| `target` | string | Étape d'un Dockerfile multi-étapes ; ajoutée en suffixe `-<target>` au tag | non | `""` |
| `push` | boolean | Pousse l'image sur GHCR (l'appelant doit accorder `packages: write`) | non | `false` |
| `test-file` | string | Fichier Compose qui démarre l'image (`${IMAGE}`) avec un `healthcheck`, testée avant d'être poussée ; vide pour ne pas tester | non | `""` |

# Secrets

| Nom | Description | Requis |
| ------------ | ---------------------------------------- | ----- |

Aucun.

# Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |
| `image` | Nom de l'image, `ghcr.io/<propriétaire>/<dépôt>` en minuscules |
| `image-tag` | Tag de l'image, `sha-<commit>` ou `sha-<commit>-<target>` |

# Fonctionnement

Job `docker` (runner `sonu-github-arc`, sans conteneur, permissions `contents: read` et `packages: write`) :

| Étape | Sans `test-file` | Avec `test-file` |
| -------------------- | ------------------------------ | ---------------------------------------- |
| 1. `actions/checkout@v4` | dépôt appelant, sans laisser le jeton dans `.git/config` | de même |
| 2. [`delivery/docker-build`](../delivery/docker-build/README.md) | connexion à GHCR si `push`, construction, poussée si `push` | construction, image chargée dans le Docker du runner, sans connexion ni poussée |
| 3. [`delivery/docker-test`](../delivery/docker-test/README.md) | sautée | démarre l'image avec le fichier Compose et attend que son `healthcheck` passe |
| 4. `docker/login-action@v3` | sautée | connexion à GHCR, si `push` |
| 5. `docker push` | sautée | pousse l'image testée, sans nouvelle construction, si `push` |

Une étape en échec arrête le job : une image qui ne démarre pas n'est jamais poussée.

Le jeton du job peut écrire des images, et le checkout ne le garde pas : un Dockerfile qui copie tout le dépôt (`COPY . .` sans `.dockerignore`) le mettrait sinon dans l'image. Avec `test-file`, la connexion au registre vient en plus après le test : le fichier Compose du projet ne tourne ni avec un Docker connecté, ni avec ce jeton dans le dossier du dépôt.

# Dépendances

- `$/delivery/docker-build`.
- `$/delivery/docker-test`, avec `test-file`.
- `docker/login-action@v3`, avec `test-file` et `push`.

# Points d'attention

- Un seul tag, `sha-<commit>` : pas de tag de branche, de PR ni `latest`, contrairement à `docker-ghcr.yml` de `generic_workflows`. Le déploiement désigne toujours un commit précis. Dans `pipeline-docker-artifact-release`, le numéro de version est ajouté ensuite par [`delivery-docker-version`](REF-029_delivery-docker-version.md).
- Le tag ne passe jamais à un autre commit, mais son image peut être remplacée. Un run relancé, ou un lancement manuel sur le même commit, reconstruit l'image et la pousse sous le même tag, parfois avec une image de base plus récente.
- Pas de sous-modules privés ni d'arguments de construction pour l'instant (`PAT`, `build_args`, `build_secrets` de `docker-ghcr.yml`).
- Se connecter après le test évite les accidents, mais n'arrête pas un fichier Compose malveillant. Un conteneur qui monte le dossier de travail du runner peut modifier ce qui s'exécute ensuite, poussée comprise. Un fichier de test se relit comme le reste du code.
- Une image poussée après un test n'a pas d'attestation de provenance (la description de sa construction, que buildx joint à l'image) : elle passe par le Docker du runner, puis par `docker push`. La poussée directe, sans `test-file`, en joint une. Les labels `source` et `revision` sont présents dans les deux cas.
- Le test vérifie ce que le `healthcheck` du projet interroge, rien de plus (voir [`delivery/docker-test`](../delivery/docker-test/README.md)).
