---
titre: Catalogue des pipelines, workflows et actions
projet_id: REF-001
projet_name: Catalogue des pipelines et workflows
confidentiel: Public
revision: 0.8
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

## Objet

Ce catalogue est la source de vérité de l'état du dépôt : chaque pipeline, workflow et action, avec son rôle, son statut et ses appelants. Les autres documents y renvoient au lieu de le recopier. Le détail de chaque élément (entrées, secrets, sorties, fonctionnement) est dans sa fiche : un document REF de `docs/` pour un pipeline ou un workflow (lien sur le nom dans les tableaux ci-dessous), `<domaine>/<action>/README.md` pour une action.

Le vocabulaire (pipeline, workflow, action, type, thématique) est défini dans REF-002.

## Statuts

| Statut | Sens |
| ------------ | ---------------------------------------- |
| Pilote | testé par la CI du dépôt et par des bancs ou des projets pilotes ; pas encore proposé aux autres projets |
| Actif | proposé à tous les projets, versionné |
| Obsolète | conservé pour ses appelants, à ne plus utiliser ; le remplaçant est indiqué |
| Retiré | supprimé du dépôt ; gardé ici avec son commit de suppression |

# Pipelines

| Pipeline | Type | Thématique | Enchaîne | Statut | Appelants |
| -------------------- | ------------ | ------------ | ---------------------------- | ------------ | -------------------- |
| [`pipeline-ci`](REF-003_pipeline-ci.md) | `ci` | aucune | `ci-pre-commit` | Pilote | `internal.yml` (section ci) |
| [`pipeline-python-ci`](REF-004_pipeline-python-ci.md) | `ci` | Python | `python-ci` | Pilote | `internal.yml` (section python) ; banc `python_package-ci` (branche `pilot/sonu-workflows`) |
| [`pipeline-service-trunk`](REF-005_pipeline-service-trunk.md) | `service-trunk` | aucune | `ci-pre-commit`, `delivery-docker`, `deploy-helm` | Pilote | `internal.yml` (section service) |
| [`pipeline-python-service-trunk`](REF-006_pipeline-python-service-trunk.md) | `service-trunk` | Python | `python-ci`, `delivery-docker`, `deploy-helm` | Pilote | `internal.yml` (section service) ; `sonu_kiosk` (en production depuis le 11/12/2026) |
| [`pipeline-zephyr-ci`](REF-011_pipeline-zephyr-ci.md) | `ci` | Zephyr | `zephyr-application-ci` ou `zephyr-driver-ci` selon `kind`, `ci-reject` si `kind` est inconnu | Pilote | `internal.yml` (section zephyr) |

Combinaisons prévues, pas encore construites : `pipeline-ros-ci`, `pipeline-python-artifact-release`, `pipeline-zephyr-artifact-release`, `pipeline-ros-artifact-release` (à confirmer). Pas de pipeline `service-release` partagé tant qu'un seul projet en a besoin.

# Workflows

| Workflow | Phase | Thématique | Runner | Conteneur | Actions | Statut |
| -------------------- | ------- | ------- | -------------------- | -------------------- | -------------------- | ------- |
| [`ci-pre-commit`](REF-007_ci-pre-commit.md) | `ci` | aucune | `sonu-github-arc` | `ghcr.io/catie-aq/pre-commit_docker` | `ci/pre-commit` | Pilote |
| [`python-ci`](REF-008_python-ci.md) | `ci` | Python | `sonu-github-arc` | `pre-commit_docker` (lint), `python-image` (tests) | `ci/pre-commit`, `python/setup`, `python/test` | Pilote |
| [`delivery-python`](REF-015_delivery-python.md) | `delivery` | Python | `sonu-github-arc` | `python-image` | `python/build` | Pilote |
| [`delivery-docker`](REF-009_delivery-docker.md) | `delivery` | aucune | `sonu-github-arc` | aucun (Docker du runner) | `delivery/docker-build` | Pilote |
| [`deploy-helm`](REF-010_deploy-helm.md) | `deploy` | aucune | `sonu-github-arc` | `ubuntu:24.04` | `deploy/helm-*` | Pilote |
| [`ci-reject`](REF-014_ci-reject.md) | `ci` | aucune | `sonu-github-arc` | aucun | aucune | Pilote |
| [`zephyr-application-ci`](REF-012_zephyr-application-ci.md) | `ci` | Zephyr (application) | `sonu-github-arc` | `pre-commit_docker` (lint), `zephyr-image` (build) | `ci/pre-commit`, `zephyr/init`, `zephyr/build` | Pilote |
| [`zephyr-driver-ci`](REF-013_zephyr-driver-ci.md) | `ci` | Zephyr (driver) | `sonu-github-arc` | `pre-commit_docker` (lint), `zephyr-image` (build) | `ci/pre-commit`, `zephyr/manifest`, `zephyr/init`, `zephyr/twister` | Pilote |

# Actions

| Action | Rôle | Utilisée par | Statut |
| -------------------- | ---------------------------------------- | -------------------- | ------- |
| [`ci/pre-commit`](../ci/pre-commit/README.md) | hooks pre-commit sur tout le dépôt | `ci-pre-commit`, `python-ci` | Pilote |
| [`python/setup`](../python/setup/README.md) | installe uv ou poetry et les dépendances | `python-ci` | Pilote |
| [`python/test`](../python/test/README.md) | lance pytest, seuil de couverture optionnel | `python-ci` | Pilote |
| [`python/build`](../python/build/README.md) | construit la wheel et le sdist, vérifie la version si elle est donnée | `delivery-python` | Pilote |
| [`delivery/docker-build`](../delivery/docker-build/README.md) | construit l'image, la pousse sur GHCR avec le tag `sha-<commit>` | `delivery-docker` | Pilote |
| [`deploy/helm-setup`](../deploy/helm-setup/README.md) | installe Helm et kubectl, écrit le kubeconfig | `deploy-helm` | Pilote |
| [`deploy/helm-revision`](../deploy/helm-revision/README.md) | lit la dernière révision d'une release | `deploy-helm` | Pilote |
| [`deploy/helm-upgrade`](../deploy/helm-upgrade/README.md) | `helm upgrade --install --wait`, avec `image.repository` et `image.tag` | `deploy-helm` | Pilote |
| [`deploy/helm-diagnose`](../deploy/helm-diagnose/README.md) | relève l'état de la release après un échec | `deploy-helm` | Pilote |
| [`deploy/helm-rollback`](../deploy/helm-rollback/README.md) | revient à la dernière révision réussie après un échec | `deploy-helm` | Pilote |
| [`zephyr/init`](../zephyr/init/README.md) | `west init -l` et `west update`, jeton passé sans fichier | `zephyr-application-ci`, `zephyr-driver-ci` | Pilote |
| [`zephyr/manifest`](../zephyr/manifest/README.md) | écrit le `west.yml` de test d'un driver | `zephyr-driver-ci` | Pilote |
| [`zephyr/build`](../zephyr/build/README.md) | `west build`, clé MCUboot du projet ou de développement | `zephyr-application-ci` | Pilote |
| [`zephyr/twister`](../zephyr/twister/README.md) | compile les samples d'un module avec Twister | `zephyr-driver-ci` | Pilote |

# Workflows internes

CI du dépôt lui-même, dans un seul fichier `internal.yml`, déclenchée sur pull request, push sur `main`, à la main et chaque lundi à 4 h UTC (run complet qui attrape ce qui casse sans modification du dépôt : images, cluster, actions tierces). Elle n'est jamais appelée par les projets.

Sur une pull request, le job `changes` (`scripts/internal_changes.py`) ne lance que les jobs concernés par la modification : ceux dont le workflow appelé, les workflows et actions atteints depuis lui, ou les chemins de leurs `with:` (projets de test, chart) contiennent un fichier modifié. Les jobs liés par `needs` tournent ensemble ; une modification de `internal.yml` lance tout. Le lint, `ci` (pre-commit sur tout le dépôt) et le test du jeton tournent toujours. Sur `main`, en lancement manuel et le lundi, tout tourne : pendant le pilote, une pull request teste les actions de `main`, et le vrai test d'une action modifiée est le run qui suit la fusion.

| Workflow | Rôle |
| -------------------- | ---------------------------------------- |
| `internal.yml`, section lint | tests des scripts, `scripts/lint_structure.py`, `scripts/internal_changes.py --check` (portes des jobs filtrés, `needs` du job `internal`), puis `actionlint` |
| `internal.yml`, job `changes` | liste les jobs filtrés à lancer (`scripts/internal_changes.py`) |
| `internal.yml`, section ci | lance `pipeline-ci` sur ce dépôt |
| `internal.yml`, section python | lance `pipeline-python-ci` sur `python/fixtures/fixture-uv` et `python/fixtures/fixture-poetry`, `python-ci` avec `locked` sur `python/fixtures/package-uv`, `delivery-python` sur `package-uv` sans version (construction seule) puis en version `0.1.0` et `package-poetry` (version `0.2.0.dev1` posée dans le runner) ; vérifie que `python/build` échoue quand la version demandée n'est pas celle des fichiers (`python-build-mismatch`, action en chemin local) |
| `internal.yml`, section service | lance les deux pipelines `service-trunk` comme un projet ; hors `main`, appelle aussi `delivery-docker` et `deploy-helm` directement et vérifie le tag déployé ; releases dans le namespace de test `ci-workflows`, nommées par run (`ci-deploy-helm-<run_id>`…) pour que deux runs ne se gênent jamais, désinstallées en fin de run avec celles laissées depuis plus de 24 h |
| `internal.yml`, section zephyr | lance `pipeline-zephyr-ci` sur `zephyr/fixtures/application` (application, puis application signée avec la clé de développement) et `zephyr/fixtures/driver` ; vérifie que `CI_6TRON_ZEPHYR_RO` ouvre un dépôt privé |
| `internal.yml`, job `internal` | échoue si une section a échoué ou a été annulée : le check à exiger sur les pull requests. `scripts/internal_report.py` explique chaque échec (étape, messages `::error`, fin du log) dans le résumé du run et dans un commentaire de la pull request, mis à jour à chaque run (action `marocchino/sticky-pull-request-comment`, épinglée sur son commit ; pas de commentaire sur une PR de fork, dont le jeton est en lecture seule) |

# Runners et secrets

| Élément | Usage | Constaté |
| -------------------- | ---------------------------------------- | -------------------- |
| Runner `sonu-github-arc` | tous les jobs (runners auto-hébergés de l'organisation, Docker disponible hors conteneur) | 09/12/2026 |
| Secret d'organisation `KUBECONFIG` | lu par `deploy-helm` via `secrets: inherit` ; accessible à ce dépôt | 09/12/2026 |
| `GITHUB_TOKEN` avec `packages: write` | poussée des images sur `ghcr.io/<dépôt>` par `delivery-docker` | 09/12/2026 |
| Secret d'organisation `CI_6TRON_ZEPHYR_RO` | lu par `zephyr-application-ci` et `zephyr-driver-ci` via `secrets: inherit` (dépôts privés du manifeste west) | à vérifier au premier run |
| Secret de projet `MCUBOOT_SIGNATURE_KEY` | facultatif, lu par `zephyr-application-ci` pour signer avec la clé du projet | |

# Points d'attention

- Pilote : les appelants utilisent `@main` et les actions sont appelées en `@main` (REF-002, Résolution des appels et versions). Une fusion sur `main` s'applique aussitôt.
- `service-trunk` ne prend pas encore en charge les secrets applicatifs, les sous-modules privés ni les arguments de construction Docker.
- Le namespace de test `ci-workflows` est écrit en dur dans `internal.yml` ; à passer en variable avant le passage du dépôt en public.
- Avant le passage en public : les jobs de la section service de `internal.yml` tournent sur un runner auto-hébergé avec accès au cluster. Une pull request de fork ne reçoit pas les secrets mais peut modifier le workflow : restreindre le groupe de runners aux dépôts privés ou imposer l'approbation des workflows des contributeurs externes.
- Le diagnostic de `deploy-helm` affiche les noms de nœuds et les événements du namespace, quel que soit `show-pod-logs`.
- `actions/checkout@v4` tourne sur Node.js 20, déprécié par GitHub (avertissement dans les runs).
