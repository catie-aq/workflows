# Pilote de la refonte des workflows

Ce dépôt regroupe en un seul endroit les workflows GitHub Actions partagés des projets `catie-aq`. Il remplacera `generic_workflows`, `python_workflows`, `ros_workflows` et `zephyr_workflows`. Le pilote a commencé le 08/12/2026 : le dépôt reste privé, sans version, et tout s'appelle en `@main`.

Cette page donne l'ordre de lecture et les décisions à valider avant d'aller plus loin. Elle sera supprimée à la fin du pilote.

## En dix minutes

1. [README](README.md) : ce que pose un projet (un seul fichier `.github/workflows/pipeline.yml`) et le tableau « Mon projet est… → pipeline ».
2. [REF-002](docs/REF-002_modele-pipelines.md), sections « Trois niveaux » et « Règles de frontière » : le modèle pipeline, workflow, action.
3. Un exemple complet, de haut en bas : [`pipeline-python-service-trunk.yml`](.github/workflows/pipeline-python-service-trunk.yml) et sa fiche [REF-006](docs/REF-006_pipeline-python-service-trunk.md). Le pipeline lit l'événement et enchaîne `python-ci`, `delivery-docker` et `deploy-helm`. Chacun de ces workflows n'appelle que des actions (`python/`, `delivery/`, `deploy/`).
4. La CI du dépôt, [`internal.yml`](.github/workflows/internal.yml) : chaque pipeline y est appelé comme le ferait un projet, sur un projet de test de `<domaine>/fixtures/`.

## Pour aller plus loin

| Document | Pour quoi |
| ---------------------------------------- | ---------------------------------------- |
| [GU-001](docs/GU-001_adopter-un-pipeline.md) | adopter un pipeline dans un projet : prérequis, ce qui se passe, dépannage |
| [REF-001](docs/REF-001_catalogue.md) | état de chaque pipeline, workflow et action, et points d'attention |
| [REF-002](docs/REF-002_modele-pipelines.md) | le modèle complet : croissance, nommage, versions, concurrence, secrets |
| [MO-001](docs/MO-001_modifier-le-monorepo.md) | modifier le dépôt : tests, doc, vérification, retour arrière |
| [REF-011](docs/REF-011_pipeline-zephyr-ci.md) | le pipeline Zephyr et l'aiguillage par variante |
| [`scripts/lint_structure.py`](scripts/lint_structure.py) | les règles du modèle, vérifiées à chaque run |

## Ce qui tourne

| Pipeline | Ce qui est vérifié |
| -------------------- | ---------------------------------------- |
| `pipeline-ci` | pre-commit sur ce dépôt |
| `pipeline-python-ci` | lint puis pytest, avec uv et avec poetry ; vert aussi depuis un vrai dépôt appelant (`python_package-ci`) |
| `pipeline-service-trunk` et `pipeline-python-service-trunk` | CI, image poussée sur `main`, déploiement Helm dans un namespace de test, tag déployé contrôlé ; chemin d'échec testé (diagnostic et retour à la révision précédente) |
| `pipeline-python-artifact-release` | label `patch` par défaut, création des labels et calcul des pré-versions par des tests unitaires ; construction de la wheel et du sdist avec uv et avec poetry ; pipeline entier essayé sur un dépôt séparé les 16 et 29/12, pas encore sur un projet réel ([REF-018](docs/REF-018_pipeline-python-artifact-release.md)) |
| `pipeline-docker-artifact-trunk` | image construite, démarrée avec un fichier Compose, poussée, puis téléchargée pour contrôler son commit ; pas encore sur un projet réel ([REF-020](docs/REF-020_pipeline-docker-artifact-trunk.md)) |
| `pipeline-doc-artifact-trunk` | pre-commit, puis compilation en PDF des documents de `docs/` dans l'image du moteur, PDF gardés comme artefact du run ; pas encore sur un projet réel ([REF-021](docs/REF-021_pipeline-doc-artifact-trunk.md)) |
| `pipeline-ros-ci` | pre-commit, lint, rosdep, compilation, tests et couverture sur les deux workspaces de test, un appel par workspace dans le même run ; jeton des dépendances privées ; pas encore sur un projet réel ([REF-023](docs/REF-023_pipeline-ros-ci.md)) |
| `pipeline-zephyr-ci` | application, application signée MCUboot, driver (Twister sur les samples) ; jeton des dépendances privées |
| `pipeline-zephyr-artifact-release` | dans `internal.yml`, un job de livraison sur l'application non signée et un job des actions de release sur l'application signée ; chaîne entière essayée sur un dépôt séparé les 22 et 29/12, refus compris, pas encore sur un projet réel ([REF-027](docs/REF-027_pipeline-zephyr-artifact-release.md)) |

Sur une pull request, le job `internal` résume le run dans un commentaire : section par section, et pour chaque échec, l'étape en cause, le message d'erreur et la fin du log.

## Décisions à valider

1. Un seul dépôt, destiné à devenir public. Les quatre dépôts actuels ont chacun leur structure et leurs conventions ; ici, tous les workflows suivent le même modèle, vérifié par le même lint, avec une seule doc. Les règles du dépôt interdisent déjà toute information interne dans le code et la doc, ce qui prépare le passage en public.
2. Trois niveaux. Un projet appelle un pipeline. Le pipeline est le seul à lire l'événement et décide ce qui tourne. Un workflow fait une phase (CI, version, livraison, déploiement). Une action est une brique réutilisable. En général, un projet choisit un pipeline et lui passe quelques entrées. S'il ne rentre dans aucun pipeline, il peut écrire le sien en appelant directement les workflows : c'est un pipeline libre, que ce dépôt ne maintient pas (REF-002, « Trois niveaux »).
3. Variantes : le pipeline aiguille, un workflow par variante. Un projet Zephyr est une application, un driver, une carte ou un shield. Les quatre utilisent les mêmes outils, mais pas de la même façon. Trois options ont été étudiées :
   - un workflow `zephyr-ci` qui aiguille ses propres étapes : compact, mais il mélange décider et faire, et ses entrées ne valent que pour certaines variantes ;
   - une action composite par variante, appelée par ce même workflow : l'aiguillage reste au même endroit, et une action imbriquée s'affiche comme une seule étape dans les logs ;
   - retenue : un workflow par variante (`zephyr-application-ci`, `zephyr-driver-ci`, plus tard board et shield), avec l'aiguillage dans le pipeline sur l'entrée `kind`. Ajouter une variante ajoute un fichier sans toucher aux autres.

   Pour un projet, les trois options s'écrivent pareil : ce choix ne touche que la maintenance de ce dépôt.
4. Zephyr : moins d'entrées. Les versions de Zephyr et du manifeste 6TRON sont lues dans la variable `WORKSPACE_VERSION` de l'image Docker, pour que l'image et le manifeste ne divergent jamais. Ce lien repose sur une convention de nommage entre l'image et le tag du workspace. sysbuild est utilisé si et seulement si l'application a un `sysbuild.conf`. Conséquence : plusieurs dépôts `physio_*` ont un `sysbuild.conf` que leur CI actuelle ignore, et seront compilés avec MCUboot à leur migration.
5. `@main` pendant le pilote. Tant que le dépôt est privé, un projet ne peut pas télécharger ses actions au même commit que le workflow. Elles s'appellent donc en `catie-aq/workflows/<domaine>/<action>@main`. Prix : une pull request qui modifie une action teste celle de `main`, et le vrai test est le run qui suit la fusion. Au passage en public, les actions s'appelleront en `./` et les projets épingleront une version (`@v1`).
6. Tests dans ce dépôt. Un seul fichier de CI, `internal.yml`. Son job final, `internal`, sera le seul check exigé sur `main`. Sur une pull request, seuls les jobs concernés par la modification tournent ; tout tourne sur `main` et chaque lundi, pour attraper ce qui casse sans modification du dépôt (images, cluster, actions tierces).
7. Secrets d'organisation. Le jeton des dépendances Zephyr privées est le secret d'organisation `CI_6TRON_ZEPHYR_RO`, transmis par `secrets: inherit` : les projets ne le déclarent plus. Il remplace le `secrets.PAT` propre à chaque dépôt. Les dépôts ROS privés d'un fichier `.repos` ont le leur, `CI_ROS_RO`, sur le même modèle.
8. Cinq types de pipelines, lus par leurs phases (CI, version, livraison, déploiement) : `ci`, `artifact-trunk`, `artifact-release`, `service-trunk`, `service-release` (REF-002, « Types de pipelines et thématiques »). La livraison est facultative dans les types `service` : un dépôt qui ne contient qu'un chart d'un logiciel tiers est un `service-trunk` sans livraison. Un artefact qu'un autre projet épingle est un `artifact-release`. Les images Docker font exception : un seul projet aurait besoin de versions numérotées, et un pipeline en demande deux. Elles sortent donc en `artifact-trunk`, et leurs utilisateurs fixent le tag `sha-<commit>`. Le type `ci-only` a été renommé `ci` le 14/12, avant que des projets ne l'appellent.

9. Release Python avec tagpr. Une version sort à la fusion d'une PR de release, et son numéro vient des labels `major`, `minor` et `patch` des PR (`patch` par défaut). L'outil tiers [tagpr](https://github.com/Songmu/tagpr) tient cette PR, le changelog, le tag et la release GitHub. Ce dépôt n'ajoute que la création des labels, le label `patch` par défaut, les pré-versions `.devN` et les fichiers joints. Prix : tagpr reçoit un jeton en écriture, et les deux modes utilisés, `plan` et `apply`, sont expérimentaux. Sa version est figée par SHA et se teste sur un dépôt séparé avant d'être changée.

## Ce qui reste

- Pipeline `artifact-release` Python : essai complet sur le dépôt séparé (points à vérifier de REF-018), puis un premier projet réel. Installer l'App SONU PR Bot sur chaque dépôt qui l'adopte.
- Pipeline `artifact-release` Zephyr : un premier projet réel, jusqu'à un firmware installé sur une carte (points à vérifier de REF-027).
- Versions de ce dépôt : release-please, tags, environnement de release, ruleset de tags.
- Protection de `main` avec le check `internal` exigé. Jusque-là, les commits directs sur `main` sont acceptés.
- Zephyr : variantes board et shield.
- `pipeline-service-trunk` sans livraison, pour les dépôts qui ne contiennent qu'un chart, avec la vérification du chart (`helm template`) en CI.
- Avant le passage en public : actions en `./`, puis restreindre les runners auto-hébergés ou imposer l'approbation des workflows des contributeurs externes, car une pull request venant d'un fork peut modifier un workflow.
- Migration des projets, par vagues, puis retrait des anciens dépôts.
