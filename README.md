# workflows

[![internal](https://github.com/catie-aq/workflows/actions/workflows/internal.yml/badge.svg?branch=main)](https://github.com/catie-aq/workflows/actions/workflows/internal.yml)

Pipelines GitHub Actions partagés des projets du [CATIE](https://www.catie.fr) : Python, Zephyr, ROS 2, images Docker, services déployés avec Helm et documents PDF. Un projet pose un seul fichier, `.github/workflows/pipeline.yml`, qui appelle un pipeline de ce dépôt. Le pipeline fait la CI et, selon son type, la version, la livraison et le déploiement.

Les pipelines s'appellent en `@v1` : les corrections et les ajouts compatibles arrivent sans rien changer au projet. Le statut de chaque pipeline est dans [REF-001](docs/REF-001_catalogue.md).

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
    uses: catie-aq/workflows/.github/workflows/pipeline-python-ci.yml@v1
    with:
      tool: uv
    secrets: inherit
```

Le pas-à-pas, les prérequis et le dépannage sont dans [GU-001](docs/GU-001_adopter-un-pipeline.md).

Les pipelines tournent sur les runners de l'organisation `catie-aq` et lisent ses secrets. Hors de l'organisation, le dépôt peut servir d'exemple, mais ne s'appelle pas tel quel.

## Comment c'est construit

Un pipeline lit l'événement (pull request, push) et enchaîne des workflows, un par phase. Un workflow assemble des actions, les briques réutilisables. [REF-002](docs/REF-002_modele-pipelines.md) explique ce découpage, et le lint du dépôt le vérifie.

![Vue d'ensemble des pipelines, workflows et actions](docs/img/overview.png)

| Dossier | Contenu |
| -------------------- | ---------------------------------------- |
| `.github/workflows/` | pipelines (`pipeline-*`), workflows, et `internal.yml`, la CI de ce dépôt |
| `ci/`, `version/`, `delivery/`, `deploy/`, `doc/`, `python/`, `ros/`, `zephyr/` | actions, un dossier par action avec sa fiche ; projets de test dans `fixtures/` |
| `docs/` | documentation |
| `scripts/` | lint de structure et outils de la CI |

## Documentation

Toute la doc est dans `docs/`, un document par fichier, au format des documents CATIE.

| Code | Document | Révision | Statut |
| ------- | ---------------------------------------- | ----- | -------------------- |
| [GU-001](docs/GU-001_adopter-un-pipeline.md) | Adopter un pipeline dans un projet | 0.17 | En vigueur |
| [MO-001](docs/MO-001_modifier-le-monorepo.md) | Modifier le dépôt des workflows | 0.21 | En vigueur |
| [REF-001](docs/REF-001_catalogue.md) | Catalogue des pipelines, workflows et actions | 0.27 | Brouillon (points « À vérifier » restants) |
| [REF-002](docs/REF-002_modele-pipelines.md) | Modèle pipeline, workflow, action | 0.18 | En vigueur |
| [REF-003](docs/REF-003_pipeline-ci.md) | Pipeline ci | 0.5 | En vigueur |
| [REF-004](docs/REF-004_pipeline-python-ci.md) | Pipeline Python ci | 0.4 | En vigueur |
| [REF-005](docs/REF-005_pipeline-service-trunk.md) | Pipeline service-trunk | 0.5 | En vigueur |
| [REF-006](docs/REF-006_pipeline-python-service-trunk.md) | Pipeline Python service-trunk | 0.5 | En vigueur |
| [REF-007](docs/REF-007_ci-pre-commit.md) | Workflow `ci-pre-commit` | 0.6 | En vigueur |
| [REF-008](docs/REF-008_python-ci.md) | Workflow `python-ci` | 0.5 | En vigueur |
| [REF-009](docs/REF-009_delivery-docker.md) | Workflow `delivery-docker` | 0.3 | En vigueur |
| [REF-010](docs/REF-010_deploy-helm.md) | Workflow `deploy-helm` | 0.3 | En vigueur |
| [REF-011](docs/REF-011_pipeline-zephyr-ci.md) | Pipeline Zephyr ci | 0.5 | En vigueur |
| [REF-012](docs/REF-012_zephyr-application-ci.md) | Workflow `zephyr-application-ci` | 0.5 | En vigueur |
| [REF-013](docs/REF-013_zephyr-driver-ci.md) | Workflow `zephyr-driver-ci` | 0.4 | Brouillon (points « À vérifier » restants) |
| [REF-014](docs/REF-014_ci-reject.md) | Workflow `ci-reject` | 0.1 | En vigueur |
| [REF-015](docs/REF-015_delivery-python.md) | Workflow `delivery-python` | 0.3 | En vigueur |
| [REF-016](docs/REF-016_version-plan.md) | Workflow `version-plan` | 0.5 | En vigueur |
| [REF-017](docs/REF-017_version-publish.md) | Workflow `version-publish` | 0.4 | En vigueur |
| [REF-018](docs/REF-018_pipeline-python-artifact-release.md) | Pipeline Python artifact-release | 0.5 | Brouillon (points « À vérifier » restants) |
| [REF-019](docs/REF-019_ci-helm-chart.md) | Workflow `ci-helm-chart` | 0.2 | En vigueur |
| [REF-020](docs/REF-020_pipeline-docker-artifact-trunk.md) | Pipeline docker-artifact-trunk | 0.2 | En vigueur |
| [REF-021](docs/REF-021_pipeline-doc-artifact-trunk.md) | Pipeline doc-artifact-trunk | 0.3 | En vigueur |
| [REF-022](docs/REF-022_delivery-doc.md) | Workflow `delivery-doc` | 0.3 | En vigueur |
| [REF-023](docs/REF-023_pipeline-ros-ci.md) | Pipeline ROS ci | 0.2 | En vigueur |
| [REF-024](docs/REF-024_ros-ci.md) | Workflow `ros-ci` | 0.2 | En vigueur |
| [REF-025](docs/REF-025_zephyr-board-ci.md) | Workflow `zephyr-board-ci` | 0.2 | En vigueur |
| [REF-026](docs/REF-026_zephyr-shield-ci.md) | Workflow `zephyr-shield-ci` | 0.3 | En vigueur |
| [REF-027](docs/REF-027_pipeline-zephyr-artifact-release.md) | Pipeline Zephyr artifact-release | 0.3 | Brouillon (points « À vérifier » restants) |
| [REF-028](docs/REF-028_delivery-zephyr.md) | Workflow `delivery-zephyr` | 0.3 | En vigueur |

REF-001 est la source de vérité de l'état du dépôt ; les autres documents y renvoient. Chaque action composite a sa fiche à côté de son code, dans `<domaine>/<action>/README.md`.

## Workflows internes

CI de ce dépôt, détaillée dans REF-001 : un seul fichier, `internal.yml`, avec une section par partie du dépôt (lint, `ci`, Python, Zephyr, service, docker, doc, ROS). Sur une pull request, seuls les jobs concernés par la modification tournent ; tout tourne sur `main` et chaque lundi. Son dernier job, `internal`, échoue si une section a échoué, et explique chaque échec (étape, messages d'erreur, fin du log) dans le résumé du run et dans un commentaire de la pull request, mis à jour à chaque run. Sur `main`, le job `release` tourne ensuite : il tient à jour la PR de release du dépôt et, à sa fusion, publie la version et déplace `v1` ([MO-001](docs/MO-001_modifier-le-monorepo.md), Publier une version).

## Convention des documents

- Code `<TYPE>-<NNN>`, numéro séquentiel par type, jamais réutilisé ; un document retiré garde son code et passe en « Obsolète ».
- Fichier `docs/<CODE>_<slug>.md`, compilé en `out/<CODE>_<slug>.pdf`. Révision dans le frontmatter, jamais dans le nom. La fiche d'un pipeline ou d'un workflow est un REF dont le slug est le nom du `.yml` sans extension.
- Types : REF (référence), GU (guide d'utilisation), MO (mode opératoire, une procédure).
- Images dans `docs/img/` : le schéma de chaque pipeline (`<pipeline>.png`), la vue d'ensemble du catalogue (`overview.png`) et leurs sources HTML autonomes, générés par le skill `.claude/skills/schemas-pipelines`.
- Un document est mis à jour dans la même pull request que le code, le plus souvent sans changer sa révision (`MAJEUR.MINEUR`) :
  - majeur (+1.0) : refonte du document ou de sa structure ;
  - mineur (+0.1) : changement de fond, qui modifie ce que le lecteur fait ou comprend (procédure, règle, partie ajoutée ou retirée) ;
  - pas de nouvelle révision pour le reste : entrée ajoutée à un tableau, fait mis à jour, correction, reformulation. L'historique git suffit.
- Une nouvelle révision ajoute une ligne à l'historique des versions du document et met à jour l'index ci-dessus.
- Statut dans l'index : « Brouillon (points « À vérifier » restants) » tant qu'il reste un `> À vérifier`, « En vigueur » sinon.

Compilation PDF (moteur `catie-aq/doc_latex-template_config`, accès restreint aux membres de l'organisation, cloné dans `.config/`) : `./compile.sh --src-dir=docs`, PDF dans `out/` (non versionné). Prérequis : pandoc 3.9 ou plus, xelatex, mermaid-cli, ou l'image du `Dockerfile` que le moteur écrit à la racine (ignoré par git).

## Contribuer

Voir [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

Ce dépôt est distribué sous licence Apache 2.0 : voir le fichier `LICENSE`.
