---
titre: Catalogue des pipelines, workflows et actions
projet_id: REF-001
projet_name: Catalogue des pipelines et workflows
confidentiel: Public
revision: 0.27
authors:
  - nom: Sébastien Delpeuch
    email: s.delpeuch@catie.fr
date: Décembre 2026
---

# Contexte

## Historique des versions

| Version | Date | Motif | Auteur |
| -------- | ---------------- | ------------------------------------------- | -------------------- |
| 0.1 | 09/12/2026 | Création (pilote du monorepo) | Sébastien Delpeuch |
| 0.2 | 09/12/2026 | Fiches des pipelines et workflows en REF-003 à REF-010 | Sébastien Delpeuch |
| 0.3 | 09/12/2026 | Pipeline Zephyr ci-only, workflows zephyr-application-ci, zephyr-driver-ci et ci-reject, actions zephyr/* | Sébastien Delpeuch |
| 0.4 | 09/12/2026 | CI interne regroupée dans internal.yml | Sébastien Delpeuch |
| 0.5 | 09/12/2026 | CI interne : jobs filtrés selon la modification, run hebdomadaire | Sébastien Delpeuch |
| 0.6 | 11/12/2026 | Premier appelant réel de pipeline-python-service-trunk : sonu_kiosk | Sébastien Delpeuch |
| 0.7 | 14/12/2026 | Type `ci-only` renommé `ci` | Sébastien Delpeuch |
| 0.8 | 16/12/2026 | Workflow `delivery-python`, action `python/build`, entrée `locked` de `python-ci` ; test d'échec de `python/build` | Sébastien Delpeuch |
| 0.9 | 16/12/2026 | Pipeline `pipeline-python-artifact-release`, workflows `version-python` et `version-publish`, actions `version/tagpr` et `version/prerelease`, App SONU PR Bot | Sébastien Delpeuch |
| 0.10 | 16/12/2026 | Actions `deploy` : charts distants, secrets applicatifs, action `deploy/helm-template`, tests de `deploy/` | Sébastien Delpeuch |
| 0.11 | 16/12/2026 | `service-trunk` : livraison facultative, charts distants, secrets applicatifs ; workflow `ci-helm-chart`, tests de la section service | Sébastien Delpeuch |
| 0.12 | 17/12/2026 | Nouveaux appelants : helm_speedtest, sonu_top-contributors, sonu_documentation-pdf | Sébastien Delpeuch |
| 0.13 | 17/12/2026 | Action `delivery/docker-test`, entrée `load` de `delivery/docker-build`, essais de la section docker (code et message de chaque refus, image absente, `--pull missing`), image pre-commit fixée à 3.14.1 par défaut | Sébastien Delpeuch |
| 0.14 | 17/12/2026 | Pipeline `pipeline-docker-artifact-trunk`, entrée `test-file` de `delivery-docker`, essais de la section docker | Sébastien Delpeuch |
| 0.15 | 17/12/2026 | Action `doc/build` et section doc de internal.yml, tests de `doc/` | Sébastien Delpeuch |
| 0.16 | 21/12/2026 | Pipeline `pipeline-doc-artifact-trunk`, workflow `delivery-doc`, essai `doc-pipeline` | Sébastien Delpeuch |
| 0.17 | 22/12/2026 | Actions `ros/setup`, `ros/lint`, `ros/build` et `ros/test`, section ros de internal.yml, tests de `ros/` | Sébastien Delpeuch |
| 0.18 | 22/12/2026 | Pipeline `pipeline-ros-ci`, workflow `ros-ci`, secret `CI_ROS_RO`, essais de la section ros | Sébastien Delpeuch |
| 0.19 | 22/12/2026 | Schéma d'ensemble du catalogue | Sébastien Delpeuch |
| 0.20 | 22/12/2026 | Cartes et shields Zephyr : workflows `zephyr-board-ci` et `zephyr-shield-ci`, actions `zephyr/board` et `zephyr/shield`, tests de `zephyr/` | Sébastien Delpeuch |
| 0.21 | 22/12/2026 | `version-python` renommé `version-plan` ; phase version des applications Zephyr ; `pipeline-zephyr-artifact-release`, workflow `delivery-zephyr`, action `zephyr/collect`, contrôles de release de `zephyr/build`, essais de la section zephyr | Sébastien Delpeuch |
| 0.22 | 29/12/2026 | Résultats des essais de `pipeline-zephyr-artifact-release` | Sébastien Delpeuch |
| 0.23 | 29/12/2026 | Action `zephyr/manifest-update` et son essai dans la section zephyr | Sébastien Delpeuch |
| 0.24 | 29/12/2026 | `zephyr/shield` : variantes `_alt` laissées de côté | Sébastien Delpeuch |
| 0.25 | 29/12/2026 | Adresse du cluster masquée dans les logs | Sébastien Delpeuch |
| 0.26 | 29/12/2026 | Appels des actions au commit du workflow, projets en `@v1` | Sébastien Delpeuch |
| 0.27 | 30/12/2026 | Versions du dépôt tenues par tagpr : job `release` de internal.yml, `tool: actions` de `version/tagpr` | Sébastien Delpeuch |

## Objet

Ce catalogue est la source de vérité de l'état du dépôt : chaque pipeline, workflow et action, avec son rôle, son statut et ses appelants. Les autres documents y renvoient au lieu de le recopier. Le détail de chaque élément (entrées, secrets, sorties, fonctionnement) est dans sa fiche : un document REF de `docs/` pour un pipeline ou un workflow (lien sur le nom dans les tableaux ci-dessous), `<domaine>/<action>/README.md` pour une action.

Le vocabulaire (pipeline, workflow, action, type, thématique) est défini dans REF-002.

## Vue d'ensemble

Pour chaque pipeline, les workflows qu'il enchaîne, rangés par phase, et les actions qu'ils appellent. Le nom du pipeline est donné sans son préfixe `pipeline-`. L'image est générée à partir des `.yml`, et le lint échoue si elle ne suit plus le code.

![Vue d'ensemble des pipelines, workflows et actions](img/overview.png)

## Statuts

| Statut | Sens |
| ------------ | ---------------------------------------- |
| Sans appelant connu | testé par la CI du dépôt ; aucun projet ne l'appelle encore |
| Pilote | testé par la CI du dépôt et par des bancs ou des projets pilotes ; passe à Actif avec la `v1` |
| Actif | proposé à tous les projets, versionné |
| Obsolète | conservé pour ses appelants, à ne plus utiliser ; le remplaçant est indiqué |
| Retiré | supprimé du dépôt ; gardé ici avec son commit de suppression |

# Pipelines

| Pipeline | Type | Thématique | Enchaîne | Statut | Appelants |
| -------------------- | ------------ | ------------ | ---------------------------- | ------------ | -------------------- |
| [`pipeline-ci`](REF-003_pipeline-ci.md) | `ci` | aucune | `ci-pre-commit` | Pilote | `internal.yml` (section ci) |
| [`pipeline-python-ci`](REF-004_pipeline-python-ci.md) | `ci` | Python | `python-ci` | Pilote | `internal.yml` (section python) ; banc `python_package-ci` ; `sonu_documentation-pdf` (depuis le 17/12/2026) |
| [`pipeline-service-trunk`](REF-005_pipeline-service-trunk.md) | `service-trunk` | aucune | `ci-pre-commit`, `ci-helm-chart`, `delivery-docker`, `deploy-helm` | Pilote | `internal.yml` (section service) ; `helm_speedtest`, sans image (en production depuis le 16/12/2026) |
| [`pipeline-python-service-trunk`](REF-006_pipeline-python-service-trunk.md) | `service-trunk` | Python | `python-ci`, `ci-helm-chart`, `delivery-docker`, `deploy-helm` | Pilote | `internal.yml` (section service) ; `sonu_kiosk` (en production depuis le 11/12/2026) ; `sonu_top-contributors`, avec secrets applicatifs (en production depuis le 17/12/2026) |
| [`pipeline-zephyr-ci`](REF-011_pipeline-zephyr-ci.md) | `ci` | Zephyr | `zephyr-application-ci`, `zephyr-driver-ci`, `zephyr-board-ci` ou `zephyr-shield-ci` selon `kind`, `ci-reject` si `kind` est inconnu | Pilote | `internal.yml` (section zephyr) |
| [`pipeline-python-artifact-release`](REF-018_pipeline-python-artifact-release.md) | `artifact-release` | Python | `python-ci`, `version-plan`, `delivery-python`, `version-publish` | Pilote | aucun ; essais sur un dépôt séparé |
| [`pipeline-zephyr-artifact-release`](REF-027_pipeline-zephyr-artifact-release.md) | `artifact-release` | Zephyr | `zephyr-application-ci`, `version-plan`, `delivery-zephyr`, `version-publish` | Pilote | aucun ; essais sur un dépôt séparé |
| [`pipeline-docker-artifact-trunk`](REF-020_pipeline-docker-artifact-trunk.md) | `artifact-trunk` | aucune | `ci-pre-commit`, `delivery-docker` | Sans appelant connu | `internal.yml` (section docker) |
| [`pipeline-doc-artifact-trunk`](REF-021_pipeline-doc-artifact-trunk.md) | `artifact-trunk` | aucune | `ci-pre-commit`, `delivery-doc` | Sans appelant connu | `internal.yml` (section doc) |
| [`pipeline-ros-ci`](REF-023_pipeline-ros-ci.md) | `ci` | ROS | `ros-ci` | Sans appelant connu | `internal.yml` (section ros) |

`pipeline-ros-artifact-release` est prévu, pas encore construit. Pas de pipeline `service-release` partagé tant qu'un seul projet en a besoin.

# Workflows

| Workflow | Phase | Thématique | Runner | Conteneur | Actions | Statut |
| -------------------- | ------- | ------- | -------------------- | -------------------- | -------------------- | ------- |
| [`ci-pre-commit`](REF-007_ci-pre-commit.md) | `ci` | aucune | `sonu-github-arc` | `ghcr.io/catie-aq/pre-commit_docker` | `ci/pre-commit` | Pilote |
| [`python-ci`](REF-008_python-ci.md) | `ci` | Python | `sonu-github-arc` | `pre-commit_docker` (lint), `python-image` (tests) | `ci/pre-commit`, `python/setup`, `python/test` | Pilote |
| [`ros-ci`](REF-024_ros-ci.md) | `ci` | ROS | `sonu-github-arc` | `pre-commit_docker` (pre-commit), `ros:<distribution>-ros-base` ou `image` (lint, build-test) | `ci/pre-commit`, `ros/lint`, `ros/setup`, `ros/build`, `ros/test` | Sans appelant connu |
| [`delivery-python`](REF-015_delivery-python.md) | `delivery` | Python | `sonu-github-arc` | `python-image` | `python/build` | Pilote |
| [`delivery-zephyr`](REF-028_delivery-zephyr.md) | `delivery` | Zephyr | `sonu-github-arc` | `zephyr-image` | `zephyr/init`, `zephyr/build`, `zephyr/collect` | Sans appelant connu |
| [`version-plan`](REF-016_version-plan.md) | `version` | Python, Zephyr | `sonu-github-arc` | `python:3.12` | `version/prerelease`, `version/tagpr` | Pilote |
| [`version-publish`](REF-017_version-publish.md) | `version` | Python, Zephyr | `sonu-github-arc` | `python:3.12` | `version/tagpr`, `version/prerelease` | Pilote |
| [`ci-helm-chart`](REF-019_ci-helm-chart.md) | `ci` | aucune | `sonu-github-arc` | `ubuntu:24.04` | `deploy/helm-setup`, `deploy/helm-template` | Pilote |
| [`delivery-docker`](REF-009_delivery-docker.md) | `delivery` | aucune | `sonu-github-arc` | aucun (Docker du runner) | `delivery/docker-build`, `delivery/docker-test` (avec `test-file`) | Pilote |
| [`delivery-doc`](REF-022_delivery-doc.md) | `delivery` | aucune | `sonu-github-arc` | `ghcr.io/catie-aq/doc_latex-template_config` | `doc/build` | Sans appelant connu |
| [`deploy-helm`](REF-010_deploy-helm.md) | `deploy` | aucune | `sonu-github-arc` | `ubuntu:24.04` | `deploy/helm-*` | Pilote |
| [`ci-reject`](REF-014_ci-reject.md) | `ci` | aucune | `sonu-github-arc` | aucun | aucune | Pilote |
| [`zephyr-application-ci`](REF-012_zephyr-application-ci.md) | `ci` | Zephyr (application) | `sonu-github-arc` | `pre-commit_docker` (lint), `zephyr-image` (build) | `ci/pre-commit`, `zephyr/init`, `zephyr/build` | Pilote |
| [`zephyr-driver-ci`](REF-013_zephyr-driver-ci.md) | `ci` | Zephyr (driver) | `sonu-github-arc` | `pre-commit_docker` (lint), `zephyr-image` (build) | `ci/pre-commit`, `zephyr/manifest`, `zephyr/init`, `zephyr/twister` | Pilote |
| [`zephyr-board-ci`](REF-025_zephyr-board-ci.md) | `ci` | Zephyr (carte) | `sonu-github-arc` | `pre-commit_docker` (lint), `zephyr-image` (build) | `ci/pre-commit`, `zephyr/manifest`, `zephyr/init`, `zephyr/board` | Sans appelant connu |
| [`zephyr-shield-ci`](REF-026_zephyr-shield-ci.md) | `ci` | Zephyr (shield) | `sonu-github-arc` | `pre-commit_docker` (lint), `zephyr-image` (build) | `ci/pre-commit`, `zephyr/manifest`, `zephyr/init`, `zephyr/shield` | Sans appelant connu |

# Actions

| Action | Rôle | Utilisée par | Statut |
| -------------------- | ---------------------------------------- | -------------------- | ------- |
| [`ci/pre-commit`](../ci/pre-commit/README.md) | hooks pre-commit sur tout le dépôt | `ci-pre-commit`, `python-ci`, `ros-ci` | Pilote |
| [`python/setup`](../python/setup/README.md) | installe uv ou poetry et les dépendances | `python-ci` | Pilote |
| [`python/test`](../python/test/README.md) | lance pytest, seuil de couverture optionnel | `python-ci` | Pilote |
| [`python/build`](../python/build/README.md) | construit la wheel et le sdist, vérifie la version si elle est donnée | `delivery-python` | Pilote |
| [`version/tagpr`](../version/tagpr/README.md) | tient la PR de release à jour avec tagpr, puis pose le tag et crée la release GitHub ; déplace aussi le tag majeur pour ce dépôt | `version-plan`, `version-publish`, job `release` de `internal.yml` | Pilote |
| [`version/prerelease`](../version/prerelease/README.md) | pose le label `patch` sur une PR sans niveau, calcule sa pré-version, crée les labels manquants, supprime les pré-versions remplacées | `version-plan`, `version-publish` | Pilote |
| [`delivery/docker-build`](../delivery/docker-build/README.md) | construit l'image, la pousse sur GHCR avec le tag `sha-<commit>`, ou la charge dans le Docker du runner (`load`) | `delivery-docker` | Pilote |
| [`delivery/docker-test`](../delivery/docker-test/README.md) | démarre une image chargée avec un fichier Compose du dépôt et attend son `healthcheck` ; refuse une image qui s'arrête, un `healthcheck` en échec ou absent, un fichier pour une autre image | `delivery-docker` | Pilote |
| [`doc/build`](../doc/build/README.md) | compile en PDF les `.md` d'un dossier avec le moteur de documents CATIE (image du moteur) ; refuse un document sans PDF, un schéma Mermaid qui n'a pas pu être dessiné et une image absente, avertit d'un symbole absent de la police | `delivery-doc` | Pilote |
| [`deploy/helm-setup`](../deploy/helm-setup/README.md) | installe Helm et yq, et kubectl avec le kubeconfig quand l'accès au cluster est demandé ; sert aussi sans cluster ; compose les options de chart et de values | `deploy-helm`, `ci-helm-chart` | Pilote |
| [`deploy/helm-template`](../deploy/helm-template/README.md) | rend le chart avec `helm template`, sans cluster ; affiche le nombre d'objets par type, jamais le rendu | `ci-helm-chart` | Pilote |
| [`deploy/helm-revision`](../deploy/helm-revision/README.md) | lit la dernière révision d'une release | `deploy-helm` | Pilote |
| [`deploy/helm-upgrade`](../deploy/helm-upgrade/README.md) | `helm upgrade --install --wait` d'un chart du dépôt ou d'un chart distant, avec les secrets applicatifs du bloc `values` et, si le projet a une image, `image.repository` et `image.tag` | `deploy-helm` | Pilote |
| [`deploy/helm-diagnose`](../deploy/helm-diagnose/README.md) | relève l'état de la release après un échec | `deploy-helm` | Pilote |
| [`deploy/helm-rollback`](../deploy/helm-rollback/README.md) | revient à la dernière révision réussie après un échec | `deploy-helm` | Pilote |
| [`zephyr/init`](../zephyr/init/README.md) | `west init -l` et `west update`, jeton passé sans fichier | `zephyr-application-ci`, `zephyr-driver-ci`, `zephyr-board-ci`, `zephyr-shield-ci`, `delivery-zephyr` | Pilote |
| [`zephyr/manifest`](../zephyr/manifest/README.md) | écrit le `west.yml` de test d'un driver, d'une carte ou d'un shield | `zephyr-driver-ci`, `zephyr-board-ci`, `zephyr-shield-ci` | Pilote |
| [`zephyr/manifest-update`](../zephyr/manifest-update/README.md) | met à jour les révisions d'un manifeste west au dernier commit de chaque dépôt | aucun workflow ; à appeler directement par un dépôt de manifeste | Sans appelant connu |
| [`zephyr/build`](../zephyr/build/README.md) | `west build`, clé MCUboot du projet ou de développement ; pour une release, contrôle de `VERSION` (`version`) et de la clé de chaque image construite (`require-signing-key`) | `zephyr-application-ci`, `delivery-zephyr` | Pilote |
| [`zephyr/collect`](../zephyr/collect/README.md) | rassemble et nomme les fichiers firmware d'une release | `delivery-zephyr` | Sans appelant connu |
| [`zephyr/twister`](../zephyr/twister/README.md) | compile les samples d'un module avec Twister | `zephyr-driver-ci` | Pilote |
| [`zephyr/board`](../zephyr/board/README.md) | compile les tests de Zephyr adaptés à chaque carte d'un dépôt | `zephyr-board-ci` | Sans appelant connu |
| [`zephyr/shield`](../zephyr/shield/README.md) | compile `blinky` avec chaque shield d'un dépôt, sauf les variantes `_alt` | `zephyr-shield-ci` | Sans appelant connu |
| [`ros/setup`](../ros/setup/README.md) | prépare le workspace colcon : sources, dépôts d'un `.repos`, dépendances avec rosdep | `ros-ci` | Pilote |
| [`ros/lint`](../ros/lint/README.md) | contrôle les `package.xml` et les `CMakeLists.txt` sans compiler | `ros-ci` | Pilote |
| [`ros/build`](../ros/build/README.md) | compile le workspace avec couverture et cache ccache | `ros-ci` | Pilote |
| [`ros/test`](../ros/test/README.md) | lance `colcon test`, résume résultats et couverture, garde les rapports en artefact | `ros-ci` | Pilote |

# Workflows internes

CI du dépôt lui-même, dans un seul fichier `internal.yml`, déclenchée sur pull request, push sur `main`, à la main et chaque lundi à 4 h UTC (run complet qui attrape ce qui casse sans modification du dépôt : images, cluster, actions tierces). Elle n'est jamais appelée par les projets.

Sur une pull request, le job `changes` (`scripts/internal_changes.py`) ne lance que les jobs concernés par la modification : ceux dont le workflow appelé, les workflows et actions atteints depuis lui, ou les chemins de leurs `with:` (projets de test, chart) contiennent un fichier modifié. Les jobs liés par `needs` tournent ensemble ; une modification de `internal.yml` lance tout. Le lint, `ci` (pre-commit sur tout le dépôt) et les tests des jetons tournent toujours. Sur `main`, en lancement manuel et le lundi, tout tourne : jusqu'à la `v1`, une pull request teste les actions de `main`, et le vrai test d'une action modifiée est le run qui suit la fusion. Exception : les jobs qui appellent une action en chemin local (`docker-test`, `doc-build`, `ros-actions`, `zephyr-actions`, `zephyr-release-actions`, `python-build-mismatch`, `service-check`, `service-pipeline-check`, `service-chart-refused`, `service-cleanup`) testent la version de la branche.

| Workflow | Rôle |
| -------------------- | ---------------------------------------- |
| `internal.yml`, section lint | tests unitaires de `scripts/`, de `version/`, de `deploy/`, de `doc/`, de `ros/` et de `zephyr/` (installation de `jq` avant), `scripts/lint_structure.py`, `scripts/internal_changes.py --check` (portes des jobs filtrés, `needs` du job `internal`), puis `actionlint` |
| `internal.yml`, job `changes` | liste les jobs filtrés à lancer (`scripts/internal_changes.py`) |
| `internal.yml`, section ci | lance `pipeline-ci` sur ce dépôt |
| `internal.yml`, section python | lance `pipeline-python-ci` sur `python/fixtures/fixture-uv` et `python/fixtures/fixture-poetry`, `python-ci` avec `locked` sur `python/fixtures/package-uv`, `delivery-python` sur `package-uv` sans version (construction seule) puis en version `0.1.0` et `package-poetry` (version `0.2.0.dev1` posée dans le runner) ; vérifie que `python/build` échoue quand la version demandée n'est pas celle des fichiers (`python-build-mismatch`, action en chemin local) |
| `internal.yml`, section service | lance les deux pipelines `service-trunk` comme un projet (`service-pipeline`, avec la liste explicite `KUBECONFIG` et `values` et le bloc de fausses valeurs ; `service-pipeline-python`, en `secrets: inherit` sans bloc) ; sur `main`, où le pipeline déploie, `service-pipeline-check` compare le tag, le `Secret` de la release du pipeline et le message `ui.message` de `podinfo` (`service-pipeline-chart`) avec ce qui a été passé ; `service-pipeline-chart` lance `pipeline-service-trunk` sans image sur le chart public `podinfo`, avec un bloc `values` ; hors `main`, appelle aussi `delivery-docker` et `deploy-helm` directement (`service-delivery`, `service-deploy`, avec un bloc `values` de fausses valeurs à caractères spéciaux) et vérifie le tag et le contenu du `Secret` déployés (`service-check`) ; la comparaison du `Secret` est le script `deploy/fixtures/service/check-secret.sh`, avec les valeurs attendues dans `expected-secret.json`, et ses tests tournent dans le lint ; `service-deploy-oci` déploie `podinfo` depuis un registre OCI sans image ; `service-chart-refused` vérifie que `helm-template`, après `helm-setup` sans cluster, échoue sur le chart de test sans `image-tag`, puis sur un bloc qui contient un secret inexistant ; releases dans le namespace de test `ci-workflows`, nommées par run (`ci-deploy-helm-<run_id>`…) pour que deux runs ne se gênent jamais, désinstallées en fin de run avec celles laissées depuis plus de 24 h |
| `internal.yml`, section docker | construit deux images d'essai (`delivery/fixtures/image`, cibles `healthy` et `broken`) avec `load`, démarre la saine avec `delivery/docker-test` (réussite), puis appelle `start.sh` directement pour vérifier que cinq cas sont refusés (image qui s'arrête, `healthcheck` en échec, fichier Compose sans `healthcheck` sur l'image saine, fichier pour une autre image, image absente du runner), chacun avec le code 1 et son message, et qu'aucun conteneur du projet `docker-test-<run_id>` ne reste (`docker-test`, actions en chemin local) ; lance `pipeline-docker-artifact-trunk` comme un projet, avec la cible `healthy` et un fichier de test (`docker-pipeline`) ; hors `main`, appelle aussi `delivery-docker` avec le même test et `push` (`docker-delivery`) ; télécharge l'image publiée et vérifie que son label `revision` est le commit du run (`docker-delivery-check`). Sur `main`, l'image vérifiée est celle du pipeline. Le run du lundi ne publie rien et saute cette vérification |
| `internal.yml`, section doc | `doc-build`, dans le conteneur de l'image du moteur de documents, action en chemin local : compile `doc/fixtures/accepted` (un document avec un schéma Mermaid) avec `doc/build` et vérifie le PDF, le cache des schémas et le nom d'artefact ; puis appelle `build.sh` directement sur trois documents d'essai pour vérifier qu'ils sont refusés avec le code 1 et leur message (commande LaTeX inconnue, schéma Mermaid invalide, image absente) ; `doc-pipeline` lance `pipeline-doc-artifact-trunk` comme un projet, sur les documents de `docs/` : leur compilation, REF-021 et REF-022 compris, est vérifiée à chaque run |
| `internal.yml`, section ros | `ros-actions`, dans le conteneur `ros:jazzy-ros-base`, actions en chemin local : `ros/setup` (avec un fichier `.repos` qui importe `example_interfaces`), `ros/lint`, `ros/build` et `ros/test` sur `ros/fixtures/workspace`, puis `ros/setup`, `ros/build` et `ros/test` sur `ros/fixtures/no_pytest` (un paquet qui ne déclare pas pytest, un paquet sans test), puis contrôle des rapports JUnit et de couverture et de l'arbre ignoré ; appelle les scripts directement pour vérifier quatre refus, chacun avec le code 1 et son message (`package.xml` sans version, dépendance sans clé rosdep, test en échec, dossier sans paquet) ; `ros-pipeline` et `ros-pipeline-minimal` appellent `pipeline-ros-ci` comme un projet, deux fois dans le même run, sur `ros/fixtures/workspace` (avec son `.repos`) et sur `ros/fixtures/minimal` ; `ros-pipeline-check` télécharge leurs deux artefacts de rapports et vérifie que chacun contient les tests de son dossier et pas ceux de l'autre ; `ros-token` vérifie que `CI_ROS_RO` ouvre un dépôt privé |
| `internal.yml`, section zephyr | lance `pipeline-zephyr-ci` sur `zephyr/fixtures/application` (application, puis application signée avec la clé de développement), `zephyr/fixtures/driver`, `zephyr/fixtures/board` et `zephyr/fixtures/shield` ; lance les actions `zephyr/manifest`, `zephyr/init`, `zephyr/board` et `zephyr/shield` de la branche sur la même carte et le même shield, et vérifie qu'un shield qui ne compile pas est refusé ; `zephyr-delivery` appelle `delivery-zephyr` sur l'application simple en version `v1.2.3`, et `zephyr-delivery-check` vérifie les deux fichiers de l'artefact ; `zephyr-release-actions` lance `zephyr/init`, `zephyr/build` et `zephyr/collect` de la branche sur l'application signée avec une clé créée pendant le job, vérifie les fichiers et la version de l'image (`imgtool verify`), puis le refus d'une release sans clé et avec une autre version ; `zephyr-manifest-update` lance l'action de la branche sur un manifeste dont une révision est ancienne, puis sur le manifeste 6TRON complet, et vérifie que seules les révisions changent ; vérifie que `CI_6TRON_ZEPHYR_RO` ouvre un dépôt privé |
| `internal.yml`, job `release` | sur `main`, une fois `internal` vert (push ou lancement à la main) : tient la PR de release de ce dépôt avec `version/tagpr` ou, à sa fusion, pose `vX.Y.Z`, crée la release GitHub et déplace `v1` |
| `internal.yml`, job `internal` | échoue si une section a échoué ou a été annulée : le check à exiger sur les pull requests. `scripts/internal_report.py` explique chaque échec (étape, messages `::error`, fin du log) dans le résumé du run et dans un commentaire de la pull request, mis à jour à chaque run (action `marocchino/sticky-pull-request-comment`, épinglée sur son commit ; pas de commentaire sur une PR de fork, dont le jeton est en lecture seule) |

`internal.yml` n'appelle pas `pipeline-python-artifact-release`, `pipeline-zephyr-artifact-release`, ni `version-plan` et `version-publish` : ils poseraient des tags et ouvriraient des PR dans ce dépôt. Un dépôt d'essai séparé les remplace (REF-018 et REF-027, Tests). Les scripts de `version/` ont des tests unitaires.

# Runners et secrets

| Élément | Usage | Constaté |
| -------------------- | ---------------------------------------- | -------------------- |
| Runner `sonu-github-arc` | tous les jobs (runners auto-hébergés de l'organisation, Docker disponible hors conteneur) | 09/12/2026 |
| Secret d'organisation `KUBECONFIG` | lu par `deploy-helm`, par `secrets: inherit` ou par la liste explicite d'un projet qui a des secrets applicatifs ; accessible à ce dépôt | 09/12/2026 |
| `GITHUB_TOKEN` avec `packages: write` | poussée des images sur `ghcr.io/<dépôt>` par `delivery-docker` | 09/12/2026 |
| Secret d'organisation `CI_6TRON_ZEPHYR_RO` | lu par les quatre workflows `zephyr-*-ci` et par `delivery-zephyr` (dépôts privés du manifeste west) | 30/12/2026, par `internal.yml` |
| App SONU PR Bot, variable d'organisation `SONU_PR_BOT_CLIENT_ID` et secret d'organisation `SONU_PR_BOT_PRIVATE_KEY` | jeton de `version-plan` et `version-publish` ; App installée sur chaque dépôt appelant, `contents` et `pull-requests` en écriture, `issues` en lecture | 16/12/2026, sur le dépôt d'essai |
| Secret d'organisation `CI_ROS_RO` | lu par `ros-ci` via `secrets: inherit` (dépôts privés du fichier `.repos`) | 30/12/2026, par `internal.yml` |
| Secret de projet `MCUBOOT_SIGNATURE_KEY` | lu par `delivery-zephyr` pour signer une release (requis si l'application signe avec MCUboot), et par `zephyr-application-ci` quand `pipeline-zephyr-ci` le transmet | |

# Points d'attention

- `pipeline-ros-ci` remplace `ros2.yml` de `ros_workflows`, qui reste en place tant que ses appelants ne sont pas migrés.
- Les appelants utilisent `@v1` ; un appelant resté sur `@main` reçoit chaque fusion aussitôt (REF-002, Résolution des appels et versions).
- `service-trunk` prend en charge les secrets applicatifs (bloc `values`, GU-001), mais pas les sous-modules privés ni les arguments de construction Docker. Un secret défini dans un environment GitHub n'est pas lisible dans le bloc `values`, et une liste de values est remplacée en entier, pas fusionnée.
- Le namespace de test `ci-workflows` est écrit en dur dans `internal.yml`.
- Les jobs tournent sur des runners auto-hébergés, dont certains ont accès au cluster. Une pull request de fork ne reçoit pas les secrets, mais peut modifier le workflow : ses runs attendent l'approbation d'un mainteneur, à donner seulement après lecture du diff.
- `deploy/helm-setup` masque dans les logs l'adresse du cluster, que `kubectl` et `helm` écrivent dans leurs erreurs de connexion. Le diagnostic de `deploy-helm` affiche encore les noms de nœuds et les événements du namespace, quel que soit `show-pod-logs`.
- `pipeline-python-artifact-release` a été essayé en entier depuis un dépôt d'essai, pas encore depuis un projet réel ; REF-018 donne les résultats. Les modes `plan` et `apply` de tagpr sont expérimentaux.
- `pipeline-zephyr-artifact-release` a été essayé en entier depuis un dépôt d'essai, pas encore depuis un projet réel ; REF-027 donne les résultats. Aucun firmware publié n'a encore été installé sur une carte. Une modification à la main de `VERSION` sur la PR de release est rejouée par tagpr après son script, et la release est alors refusée.
- La clé privée de l'App est un secret d'organisation. Une personne qui peut pousser une branche dans un dépôt où ce secret est partagé peut la lire depuis un workflow, puis créer un jeton pour tous les dépôts où l'App est installée. Ne partager le secret et n'installer l'App que sur les dépôts qui publient.
- Le job `release` de `internal.yml` demande l'App SONU PR Bot sur ce dépôt. Sans elle, il échoue à la création du jeton et les versions se publient à la main. Les droits de l'App n'ont pas encore été essayés sur ce dépôt, en particulier pour déplacer `v1` quand une version modifie des fichiers de `.github/workflows/`.
- Deux actions tierces reçoivent le jeton de l'App SONU PR Bot, en écriture sur le dépôt appelant : `Songmu/tagpr` et `softprops/action-gh-release`, figées par SHA.
- `.github/actionlint.yaml` masque quatre messages d'actionlint 1.7.12, qui ne connaît ni la clé `queue` de `concurrency`, ni l'entrée `client-id` de `actions/create-github-app-token@v3` (constaté le 16/12/2026), ni la forme `$/<domaine>/<action>` (constaté le 29/12/2026). À retirer quand actionlint les connaîtra.
- `actions/checkout@v4` tourne sur Node.js 20, déprécié par GitHub (avertissement dans les runs).
