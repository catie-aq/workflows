# workflows

Pipelines GitHub Actions partagés des projets `catie-aq`. Un projet pose un seul fichier, `.github/workflows/pipeline.yml`, qui appelle un pipeline de ce dépôt : CI, et selon le type, livraison de l'image et déploiement.

> Pilote : tout est en statut Pilote et s'appelle en `@main`, sans version. Ne l'adopter qu'en accord avec les mainteneurs.

## Choisir son pipeline

| Mon projet est… | Pipeline |
| ---------------------------------------- | -------------------- |
| un projet Python (uv ou poetry), sans livraison | [`pipeline-python-ci-only`](docs/pipeline-python-ci-only.md) |
| un service Python en conteneur, déployé avec Helm à chaque commit de `main` | [`pipeline-python-service-trunk`](docs/pipeline-python-service-trunk.md) |
| un service en conteneur d'une autre technologie, déployé avec Helm | [`pipeline-service-trunk`](docs/pipeline-service-trunk.md) |
| autre chose (doc, scripts, configuration, recherche) | [`pipeline-ci-only`](docs/pipeline-ci-only.md) |

```yaml
name: pipeline
on:
  pull_request:
jobs:
  pipeline:
    uses: catie-aq/workflows/.github/workflows/pipeline-python-ci-only.yml@main
    with:
      tool: uv
    secrets: inherit
```

Le pas-à-pas, les prérequis et le dépannage sont dans [GU-001](src/GU-001_adopter-un-pipeline.md).

## Documentation

| Code | Document | Pour qui | Révision | Statut |
| ------- | ---------------------------------------- | -------------------- | ----- | -------------------- |
| [GU-001](src/GU-001_adopter-un-pipeline.md) | Adopter un pipeline dans un projet | développeurs des projets | 0.1 | En vigueur |
| [REF-001](src/REF-001_catalogue.md) | Catalogue des pipelines, workflows et actions | tous | 0.1 | En vigueur |
| [REF-002](src/REF-002_modele-pipelines.md) | Modèle pipeline, workflow, action | qui veut comprendre ou modifier | 0.1 | En vigueur |
| [MO-001](src/MO-001_modifier-le-monorepo.md) | Modifier le dépôt des workflows | mainteneurs | 0.1 | En vigueur |

REF-001 est la source de vérité de l'état du dépôt ; les autres documents y renvoient.

Chaque pipeline et workflow a sa fiche dans `docs/<nom>.md`, chaque action dans `<domaine>/<action>/README.md` : entrées, secrets, sorties, fonctionnement.

Workflows appelés par les pipelines : [`ci-pre-commit`](docs/ci-pre-commit.md), [`python-ci`](docs/python-ci.md), [`delivery-docker`](docs/delivery-docker.md), [`deploy-helm`](docs/deploy-helm.md).

## Workflows internes

CI de ce dépôt, détaillée dans REF-001 :

| Workflow | Rôle |
| -------------------- | ---------------------------------------- |
| `internal-lint.yml` | règles de structure et `actionlint` |
| `internal-test-ci.yml` | test de `pipeline-ci-only` |
| `internal-test-python.yml` | test de `pipeline-python-ci-only` sur des projets uv et poetry |
| `internal-test-service.yml` | test des pipelines `service-trunk`, de la livraison et du déploiement Helm |

## Convention des documents

- Code `<TYPE>-<NNN>`, numéro séquentiel par type, jamais réutilisé ; un document retiré garde son code et passe en « Obsolète ».
- Fichier `src/<CODE>_<slug>.md`, compilé en `out/<CODE>_<slug>.pdf`. Révision dans le frontmatter, jamais dans le nom.
- Types : REF (référence), GU (guide d'utilisation), MO (mode opératoire, une procédure).
- Chaque modification d'un document `src/` incrémente `revision` de 0.1, ajoute une ligne à son historique des versions et met à jour ce tableau. Statut : « Brouillon (points « À vérifier » restants) » tant qu'il reste un `> À vérifier`, « En vigueur » sinon.

Compilation PDF (moteur `catie-aq/doc_latex-template_config`, accès restreint aux membres de l'organisation, cloné dans `.config/`) : `./compile.sh`. Prérequis : pandoc 3.9 ou plus, xelatex, mermaid-cli, ou l'image du `Dockerfile`.

## Contribuer

Voir [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

Ce dépôt est distribué sous licence Apache 2.0 : voir le fichier `LICENSE`.
