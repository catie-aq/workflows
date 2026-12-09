# workflows

Monorepo des workflows GitHub Actions de `catie-aq`, en pilote. Il met en œuvre la refonte décrite dans le dépôt `catie-aq/sonu_workflow` (notes de refonte et page de présentation) : les projets appellent un pipeline, le pipeline enchaîne des workflows, un workflow assemble des actions.

## Vocabulaire

| Terme | Ce que c'est | Nommage |
| ------------ | ---------------------------------------- | -------------------- |
| action | action composite, rangée dans le dossier de son domaine | `<domaine>/<action>/` |
| workflow | workflow réutilisable qui fait une phase pour un domaine | `.github/workflows/<domaine>-<phase>.yml` |
| pipeline | workflow réutilisable qui enchaîne des workflows ; ce que les projets appellent | `.github/workflows/pipeline-<thématique>-<type>.yml` |
| interne | CI de ce dépôt | `.github/workflows/internal-*.yml` |

GitHub impose que les workflows réutilisables soient à plat dans `.github/workflows/` : le domaine est donc le premier mot du nom de fichier.

## Catalogue

| Pipeline | Type | Thématique | Appelle |
| -------------------- | ------------ | ------------ | -------------------- |
| [`pipeline-ci-only`](docs/pipeline-ci-only.md) | `ci-only` | aucune | [`ci-pre-commit`](docs/ci-pre-commit.md) |
| [`pipeline-python-ci-only`](docs/pipeline-python-ci-only.md) | `ci-only` | Python | [`python-ci`](docs/python-ci.md) |
| [`pipeline-service-trunk`](docs/pipeline-service-trunk.md) | `service-trunk` | aucune | [`ci-pre-commit`](docs/ci-pre-commit.md), [`delivery-docker`](docs/delivery-docker.md), [`deploy-helm`](docs/deploy-helm.md) |
| [`pipeline-python-service-trunk`](docs/pipeline-python-service-trunk.md) | `service-trunk` | Python | [`python-ci`](docs/python-ci.md), [`delivery-docker`](docs/delivery-docker.md), [`deploy-helm`](docs/deploy-helm.md) |

## Actions

| Action | Rôle | Utilisée par |
| -------------------- | ---------------------------------------- | -------------------- |
| [`ci/pre-commit`](ci/pre-commit/README.md) | hooks pre-commit sur tout le dépôt | `ci-pre-commit`, `python-ci` |
| [`python/setup`](python/setup/README.md) | installe uv ou poetry et les dépendances | `python-ci` |
| [`python/test`](python/test/README.md) | lance pytest, seuil de couverture optionnel | `python-ci` |
| [`delivery/docker-build`](delivery/docker-build/README.md) | construit l'image, la pousse sur GHCR avec le tag `sha-<commit>` | `delivery-docker` |
| [`deploy/helm-setup`](deploy/helm-setup/README.md) | installe Helm et kubectl, écrit le kubeconfig | `deploy-helm` |
| [`deploy/helm-revision`](deploy/helm-revision/README.md) | lit la dernière révision d'une release | `deploy-helm` |
| [`deploy/helm-upgrade`](deploy/helm-upgrade/README.md) | `helm upgrade --install --wait` avec `image.tag` | `deploy-helm` |
| [`deploy/helm-diagnose`](deploy/helm-diagnose/README.md) | relève l'état de la release après un échec | `deploy-helm` |
| [`deploy/helm-rollback`](deploy/helm-rollback/README.md) | revient à la dernière révision réussie après un échec | `deploy-helm` |

## Utiliser un pipeline

Un seul fichier dans le projet, `.github/workflows/pipeline.yml` : il déclare les déclencheurs du type et appelle le pipeline. Exemple pour un projet Python géré avec uv :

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

## Règles de structure

Vérifiées par `scripts/lint_structure.py` (workflow `internal-lint`) :

- tout fichier de `.github/workflows/` porte un préfixe connu (`ci-`, `version-`, `delivery-`, `deploy-`, `python-`, `ros-`, `zephyr-`, `pipeline-`, `internal-`) ;
- un fichier partagé (tout sauf `internal-*`) ne se déclenche que par `workflow_call` et a sa doc dans `docs/<nom>.md` ;
- un pipeline n'a pas de `steps:` et n'appelle que des workflows de ce dépôt, en chemin local (`./.github/workflows/…`), qui existent ;
- un workflow ne lit jamais l'événement déclencheur (`github.event_name`, `github.ref`…) et n'appelle que des actions ;
- une action vit dans `<domaine>/<action>/`, avec un domaine connu, est composite, a son `README.md`, ne lit jamais l'événement et donne un `shell` à chaque étape `run` ;
- une action de ce dépôt est appelée en `catie-aq/workflows/<domaine>/<action>@main` et existe ; jamais en `./<domaine>/<action>`, qui se résoudrait dans le dépôt appelant.

Les appels internes en chemin local se résolvent dans ce dépôt, au même commit que le pipeline appelé (vérifié le 07/12/2026) : ce qu'un projet exécute est exactement ce qui a été testé ensemble.

## Tests

- `internal-test-ci` : lance `pipeline-ci-only` sur ce dépôt (lint du monorepo).
- `internal-test-python` : lance `pipeline-python-ci-only` sur les projets de test `python/fixtures/fixture-uv` et `python/fixtures/fixture-poetry`.
- `internal-test-service` : lance `pipeline-service-trunk` et `pipeline-python-service-trunk` comme un projet (sur une PR, CI et construction sans poussée ; sur `main`, poussée et déploiement) ; hors `main`, appelle aussi `delivery-docker` puis `deploy-helm` directement, pour tester la poussée et le déploiement à chaque PR, et vérifie le tag déployé. Releases dans le namespace de test `ci-workflows`, désinstallées en fin de run. Projets de test : `deploy/fixtures/service` et `python/fixtures/fixture-uv`.
- `internal-lint` : tests et exécution de `scripts/lint_structure.py`, puis `actionlint`.

En local :

```bash
uv run --with pytest --with 'pyyaml>=6' pytest scripts/ -q
uv run scripts/lint_structure.py
uvx --from actionlint-py actionlint
```

## Limites du pilote

- Périmètre : types `ci-only` et `service-trunk`, sans thématique et Python. Zephyr, ROS, `artifact-release` et `service-release` viendront ensuite.
- `service-trunk` : pas de secrets applicatifs, de sous-modules privés ni d'arguments de construction Docker ; le chart doit lire l'image dans `image.repository` et `image.tag`. Le kubeconfig est le secret d'organisation `KUBECONFIG`, qui doit être accessible au dépôt appelant.
- Le namespace de test `ci-workflows` est écrit dans `internal-test-service` : à passer en variable avant le passage en public.
- Pas encore de version : les appelants utilisent `@main`. La version unique (`v1`), release-please, l'environnement `release` et le ruleset de tags viendront avant tout usage hors pilote.
- Dépôt privé : le `GITHUB_TOKEN` d'un appelant ne peut pas extraire ce dépôt, donc un workflow ne peut pas utiliser ses actions au même commit que lui (`./<domaine>/<action>`). En attendant le passage en public, les actions sont appelées en `catie-aq/workflows/<domaine>/<action>@main`. Conséquence : une PR qui modifie une action est testée avec la version de `main`, pas la sienne ; la modification n'est vérifiée qu'après fusion.
- `main` n'est pas encore protégée.

## Licence

Usage interne au CATIE.
