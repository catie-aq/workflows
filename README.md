# workflows

Pipelines GitHub Actions partagés des projets `catie-aq`. Un projet pose un seul fichier, `.github/workflows/pipeline.yml`, qui appelle un pipeline de ce dépôt : CI, et selon le type, version, livraison et déploiement.

> Pilote : tout est en cours d'essai (statuts dans [REF-001](docs/REF-001_catalogue.md)) et s'appelle en `@main`, sans version. Ne l'adopter qu'en accord avec les mainteneurs. Présentation du pilote et décisions à valider : [PILOTE.md](PILOTE.md).

## Choisir son pipeline

| Mon projet est… | Pipeline |
| ---------------------------------------- | -------------------- |
| un projet Python (uv ou poetry), sans livraison | [`pipeline-python-ci`](docs/REF-004_pipeline-python-ci.md) |
| un paquet Python (uv ou poetry) dont d'autres projets utilisent les versions | [`pipeline-python-artifact-release`](docs/REF-018_pipeline-python-artifact-release.md) |
| un service Python en conteneur, déployé avec Helm à chaque commit de `main` | [`pipeline-python-service-trunk`](docs/REF-006_pipeline-python-service-trunk.md) |
| un service en conteneur d'une autre technologie, déployé avec Helm | [`pipeline-service-trunk`](docs/REF-005_pipeline-service-trunk.md) |
| un logiciel tiers installé par un chart Helm, sans image à construire | [`pipeline-service-trunk`](docs/REF-005_pipeline-service-trunk.md) avec `build-image: false` |
| une image Docker utilisée par d'autres projets | [`pipeline-docker-artifact-trunk`](docs/REF-020_pipeline-docker-artifact-trunk.md) |
| une application, un driver, une carte ou un shield Zephyr, sans livraison | [`pipeline-zephyr-ci`](docs/REF-011_pipeline-zephyr-ci.md) |
| une application Zephyr dont le firmware est publié avec un numéro de version | [`pipeline-zephyr-artifact-release`](docs/REF-027_pipeline-zephyr-artifact-release.md) |
| un dépôt de documents Markdown à compiler en PDF | [`pipeline-doc-artifact-trunk`](docs/REF-021_pipeline-doc-artifact-trunk.md) |
| un projet ROS 2, sans livraison | [`pipeline-ros-ci`](docs/REF-023_pipeline-ros-ci.md) |
| autre chose (doc sans PDF, scripts, configuration, recherche) | [`pipeline-ci`](docs/REF-003_pipeline-ci.md) |

```yaml
name: pipeline
on:
  pull_request:
jobs:
  pipeline:
    uses: catie-aq/workflows/.github/workflows/pipeline-python-ci.yml@main
    with:
      tool: uv
    secrets: inherit
```

Le pas-à-pas, les prérequis et le dépannage sont dans [GU-001](docs/GU-001_adopter-un-pipeline.md).

## Documentation

Toute la doc est dans `docs/`, un document par fichier, au format des documents CATIE.

| Code | Document | Révision | Statut |
| ------- | ---------------------------------------- | ----- | -------------------- |
| [GU-001](docs/GU-001_adopter-un-pipeline.md) | Adopter un pipeline dans un projet | 0.15 | En vigueur |
| [MO-001](docs/MO-001_modifier-le-monorepo.md) | Modifier le dépôt des workflows | 0.16 | En vigueur |
| [REF-001](docs/REF-001_catalogue.md) | Catalogue des pipelines, workflows et actions | 0.22 | En vigueur |
| [REF-002](docs/REF-002_modele-pipelines.md) | Modèle pipeline, workflow, action | 0.15 | En vigueur |
| [REF-003](docs/REF-003_pipeline-ci.md) | Pipeline ci | 0.4 | En vigueur |
| [REF-004](docs/REF-004_pipeline-python-ci.md) | Pipeline Python ci | 0.3 | En vigueur |
| [REF-005](docs/REF-005_pipeline-service-trunk.md) | Pipeline service-trunk | 0.4 | En vigueur |
| [REF-006](docs/REF-006_pipeline-python-service-trunk.md) | Pipeline Python service-trunk | 0.4 | En vigueur |
| [REF-007](docs/REF-007_ci-pre-commit.md) | Workflow `ci-pre-commit` | 0.5 | En vigueur |
| [REF-008](docs/REF-008_python-ci.md) | Workflow `python-ci` | 0.4 | En vigueur |
| [REF-009](docs/REF-009_delivery-docker.md) | Workflow `delivery-docker` | 0.2 | En vigueur |
| [REF-010](docs/REF-010_deploy-helm.md) | Workflow `deploy-helm` | 0.2 | En vigueur |
| [REF-011](docs/REF-011_pipeline-zephyr-ci.md) | Pipeline Zephyr ci | 0.4 | En vigueur |
| [REF-012](docs/REF-012_zephyr-application-ci.md) | Workflow `zephyr-application-ci` | 0.4 | En vigueur |
| [REF-013](docs/REF-013_zephyr-driver-ci.md) | Workflow `zephyr-driver-ci` | 0.3 | Brouillon (points « À vérifier » restants) |
| [REF-014](docs/REF-014_ci-reject.md) | Workflow `ci-reject` | 0.1 | En vigueur |
| [REF-015](docs/REF-015_delivery-python.md) | Workflow `delivery-python` | 0.2 | En vigueur |
| [REF-016](docs/REF-016_version-plan.md) | Workflow `version-plan` | 0.4 | En vigueur |
| [REF-017](docs/REF-017_version-publish.md) | Workflow `version-publish` | 0.3 | En vigueur |
| [REF-018](docs/REF-018_pipeline-python-artifact-release.md) | Pipeline Python artifact-release | 0.4 | Brouillon (points « À vérifier » restants) |
| [REF-019](docs/REF-019_ci-helm-chart.md) | Workflow `ci-helm-chart` | 0.1 | En vigueur |
| [REF-020](docs/REF-020_pipeline-docker-artifact-trunk.md) | Pipeline docker-artifact-trunk | 0.1 | En vigueur |
| [REF-021](docs/REF-021_pipeline-doc-artifact-trunk.md) | Pipeline doc-artifact-trunk | 0.2 | En vigueur |
| [REF-022](docs/REF-022_delivery-doc.md) | Workflow `delivery-doc` | 0.2 | En vigueur |
| [REF-023](docs/REF-023_pipeline-ros-ci.md) | Pipeline ROS ci | 0.1 | En vigueur |
| [REF-024](docs/REF-024_ros-ci.md) | Workflow `ros-ci` | 0.1 | En vigueur |
| [REF-025](docs/REF-025_zephyr-board-ci.md) | Workflow `zephyr-board-ci` | 0.1 | En vigueur |
| [REF-026](docs/REF-026_zephyr-shield-ci.md) | Workflow `zephyr-shield-ci` | 0.1 | En vigueur |
| [REF-027](docs/REF-027_pipeline-zephyr-artifact-release.md) | Pipeline Zephyr artifact-release | 0.2 | Brouillon (points « À vérifier » restants) |
| [REF-028](docs/REF-028_delivery-zephyr.md) | Workflow `delivery-zephyr` | 0.2 | En vigueur |

REF-001 est la source de vérité de l'état du dépôt ; les autres documents y renvoient. Chaque action composite a sa fiche à côté de son code, dans `<domaine>/<action>/README.md`.

## Workflows internes

CI de ce dépôt, détaillée dans REF-001 : un seul fichier, `internal.yml`, avec une section par partie du dépôt (lint, `ci`, Python, Zephyr, service, docker, doc, ROS). Sur une pull request, seuls les jobs concernés par la modification tournent ; tout tourne sur `main` et chaque lundi. Son dernier job, `internal`, échoue si une section a échoué, et explique chaque échec (étape, messages d'erreur, fin du log) dans le résumé du run et dans un commentaire de la pull request, mis à jour à chaque run.

## Convention des documents

- Code `<TYPE>-<NNN>`, numéro séquentiel par type, jamais réutilisé ; un document retiré garde son code et passe en « Obsolète ».
- Fichier `docs/<CODE>_<slug>.md`, compilé en `out/<CODE>_<slug>.pdf`. Révision dans le frontmatter, jamais dans le nom. La fiche d'un pipeline ou d'un workflow est un REF dont le slug est le nom du `.yml` sans extension.
- Types : REF (référence), GU (guide d'utilisation), MO (mode opératoire, une procédure).
- Images dans `docs/img/` : le schéma de chaque pipeline (`<pipeline>.png`), la vue d'ensemble du catalogue (`overview.png`) et leurs sources HTML autonomes, générés par le skill `.claude/skills/schemas-pipelines`.
- Chaque modification d'un document incrémente `revision` de 0.1, ajoute une ligne à son historique des versions et met à jour ce tableau. Statut : « Brouillon (points « À vérifier » restants) » tant qu'il reste un `> À vérifier`, « En vigueur » sinon.

Compilation PDF (moteur `catie-aq/doc_latex-template_config`, accès restreint aux membres de l'organisation, cloné dans `.config/`) : `./compile.sh --src-dir=docs`, PDF dans `out/` (non versionné). Prérequis : pandoc 3.9 ou plus, xelatex, mermaid-cli, ou l'image du `Dockerfile` que le moteur écrit à la racine (ignoré par git).

## Contribuer

Voir [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

Ce dépôt est distribué sous licence Apache 2.0 : voir le fichier `LICENSE`.
