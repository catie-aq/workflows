---
titre: Workflow ros-ci
projet_id: REF-024
projet_name: Workflow ros-ci
confidentiel: Public
revision: 0.1
authors:
  - nom: Sébastien Delpeuch
    email: s.delpeuch@catie.fr
date: Décembre 2026
---

# Contexte

## Historique des versions

| Version | Date | Motif | Auteur |
| -------- | ---------------- | ------------------------------------------- | -------------------- |
| 0.1 | 22/12/2026 | Création | Sébastien Delpeuch |

## Objet

Workflow de la phase `ci`, thématique ROS : pre-commit, lint des paquets ROS 2, puis compilation et tests d'un workspace colcon avec ses dépendances. Il n'est pas appelé directement par les projets, mais par `pipeline-ros-ci`.

Fichier : `.github/workflows/ros-ci.yml` · Déclencheur : `workflow_call` · Runner : `sonu-github-arc`

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | -------- | ------------ |
| `distribution` | string | Distribution ROS 2, une seule par run | non | `jazzy` |
| `image` | string | Image des jobs `lint` et `build-test` ; vide pour `ros:<distribution>-ros-base` | non | vide |
| `working-directory` | string | Dossier des paquets ROS, relatif à la racine du dépôt, sans `..` | non | `.` |
| `repos-file` | string | Fichier `.repos` des dépendances à importer avec vcs, relatif à la racine du dépôt, sans `..` | non | vide |
| `pre-commit-image-tag` | string | Tag de l'image `ghcr.io/catie-aq/pre-commit_docker` | non | `3.14.1` |

# Secrets

| Nom | Description | Requis |
| ------------ | ---------------------------------------- | ----- |
| `CI_ROS_RO` | Jeton de lecture des dépôts privés listés dans le fichier `.repos` | non |

# Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

# Fonctionnement

Trois jobs, permission `contents: read`. Les jobs `lint` et `build-test` tournent dans `image`, ou `ros:<distribution>-ros-base` si elle est vide. La distribution est passée aux quatre actions `ros/*`.

1. Job `pre-commit` (délai de 15 minutes, conteneur `pre-commit_docker`) : `actions/checkout@v4`, puis [`ci/pre-commit`](../ci/pre-commit/README.md) sur tout le dépôt. Il tourne en parallèle des deux autres.
2. Job `lint` (15 minutes) : refuse un chemin absolu ou avec `..` dans `working-directory` et `repos-file`, avant toute extraction ; `actions/checkout@v4` dans `repo`, sans laisser le jeton dans `.git/config` ; [`ros/lint`](../ros/lint/README.md) sur `repo/<working-directory>`.
3. Job `build-test`, après `lint` (60 minutes) :
   - même extraction dans `repo` ; le workspace `ws` et le dossier `.ccache` sont créés à côté, à la racine du dossier de travail ;
   - [`ros/setup`](../ros/setup/README.md) : copie de `repo/<working-directory>` dans `ws/src/project`, import de `repo/<repos-file>` avec `CI_ROS_RO`, puis rosdep ;
   - [`ros/build`](../ros/build/README.md), avec un cache ccache dont la clé contient la distribution et le dossier, restauré par préfixe ;
   - [`ros/test`](../ros/test/README.md), qui garde les rapports dans l'artefact `ros-test-reports-<distribution>-<dossier>` ;
   - si une étape échoue, `ws/log` est gardé dans l'artefact `ros-logs-<distribution>-<dossier>` (`actions/upload-artifact@v4`, 7 jours).

`<dossier>` est `working-directory` sans `./` initial ni `/` final ; `.` ou une valeur vide donne `root`, et tout autre caractère que les lettres, les chiffres, `.`, `_` et `-` devient `-` (`a/b` donne `a-b`).

Messages d'erreur du workflow (les autres sont ceux des actions, décrits dans leurs fiches) :

| Message | Cause |
| ---------------------------------------- | ------------------------------ |
| `title=ros-ci::Input working-directory '...' must be a relative path inside the repository, without '..'` | chemin absolu ou avec `..` dans `working-directory` |
| `title=ros-ci::Input repos-file '...' must be a relative path inside the repository, without '..'` | même chose pour `repos-file` |

# Dépendances

- Actions de ce dépôt, sur `@main` :
  - `catie-aq/workflows/ci/pre-commit`
  - `catie-aq/workflows/ros/lint`
  - `catie-aq/workflows/ros/setup`
  - `catie-aq/workflows/ros/build`
  - `catie-aq/workflows/ros/test`
- `actions/checkout@v4` et `actions/upload-artifact@v4`.

# Points d'attention

- Les actions de ce dépôt sont référencées sur `@main`, pas au commit du workflow (REF-002, Résolution des appels et versions).
- `package.xml` n'est vérifié contre son schéma que s'il a une ligne `<?xml-model ...?>` ; sans elle, seul le XML bien formé est contrôlé.
- `distribution` doit correspondre à l'image. Avec une `image` d'une autre distribution et sans changer `distribution`, `lint` échoue avec `/opt/ros/<distribution>/setup.bash is missing: run in a ros:<distribution> image`.
- Une `image` propre au projet doit contenir bash, git, colcon, vcs, rosdep, `ament_xmllint` et `ament_lint_cmake`, et tourner en root (ou avec `sudo` sans mot de passe).
- Les messages des actions citent les chemins avec leur préfixe `repo/`. Un `working-directory` absent échoue dans `lint` avec `LINT_PATH repo/... is not a directory: run ros/setup first`, alors que la cause est l'entrée.
- L'échec de `pre-commit` n'arrête pas `lint` ni `build-test`, mais fait échouer le run.
- Les noms tirés de `working-directory` peuvent se confondre : `a/b` et `a-b` donnent le même, comme `.` et un dossier nommé `root`. Deux appels d'un même run remplaceraient alors les rapports l'un de l'autre.
- La clé du cache ccache contient la distribution et le dossier, pas l'image : deux images d'une même distribution partagent leur cache.
- La restauration du cache compare un préfixe de la clé : le dossier `a` peut restaurer un cache enregistré pour `a-b`. ccache vérifie le contenu de ce qu'il réutilise, la compilation reste donc juste.
