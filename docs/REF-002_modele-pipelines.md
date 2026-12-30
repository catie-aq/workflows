---
titre: Modèle pipeline, workflow, action
projet_id: REF-002
projet_name: Modèle pipeline, workflow, action
confidentiel: Public
revision: 0.18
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
| 0.2 | 09/12/2026 | Doc regroupée dans docs/ | Sébastien Delpeuch |
| 0.3 | 09/12/2026 | Variantes d'une thématique : aiguillage par le pipeline, nommage `<thématique>-<variante>-<phase>`, `ci-reject` | Sébastien Delpeuch |
| 0.4 | 09/12/2026 | CI interne : un seul fichier, internal.yml | Sébastien Delpeuch |
| 0.5 | 14/12/2026 | Types décrits par les quatre phases : `ci-only` renommé `ci`, type `artifact-trunk`, livraison facultative des types `service` | Sébastien Delpeuch |
| 0.6 | 16/12/2026 | Phase version construite (PR de release tenue par tagpr), concurrence de `artifact-release`, jeton de l'App SONU PR Bot | Sébastien Delpeuch |
| 0.7 | 16/12/2026 | `service-trunk` : livraison facultative construite, job `chart`, secrets applicatifs | Sébastien Delpeuch |
| 0.8 | 17/12/2026 | Type `artifact-trunk` construit pour les images Docker, concurrence par run | Sébastien Delpeuch |
| 0.9 | 17/12/2026 | Domaine d'actions `doc` | Sébastien Delpeuch |
| 0.10 | 21/12/2026 | Pipeline `pipeline-doc-artifact-trunk` : PDF dans le type `artifact-trunk`, thématique `doc`, concurrence | Sébastien Delpeuch |
| 0.11 | 22/12/2026 | Domaine d'actions `ros` construit | Sébastien Delpeuch |
| 0.12 | 22/12/2026 | PDF gardés 7 jours | Sébastien Delpeuch |
| 0.13 | 22/12/2026 | Pipeline `pipeline-ros-ci` : thématique `ros`, concurrence, jeton `CI_ROS_RO` | Sébastien Delpeuch |
| 0.14 | 22/12/2026 | Variantes Zephyr `board` et `shield` | Sébastien Delpeuch |
| 0.15 | 22/12/2026 | `version-python` renommé `version-plan`, commun à Python et Zephyr ; pipeline `pipeline-zephyr-artifact-release` et ses secrets | Sébastien Delpeuch |
| 0.16 | 29/12/2026 | Préparation de la `v1` | Sébastien Delpeuch |
| 0.17 | 29/12/2026 | Appels des actions au commit du workflow, projets en `@v1` | Sébastien Delpeuch |
| 0.18 | 30/12/2026 | Versions du dépôt tenues par tagpr, runs de `internal.yml` sur `main` l’un après l’autre | Sébastien Delpeuch |

## Objet

Ce document explique comment le dépôt est construit : les trois niveaux pipeline, workflow et action, les règles qui les séparent, et les raisons de ces règles. Il s'adresse à quelqu'un qui veut comprendre ce qui se passe quand un projet appelle un pipeline, ou qui va modifier le dépôt.

Pour adopter un pipeline dans un projet, lire GU-001. Pour la liste de ce qui existe, lire REF-001. Pour modifier le dépôt, suivre MO-001.

# Trois niveaux

Un projet appelle un pipeline. Le pipeline enchaîne des workflows, un par phase. Chaque workflow assemble des actions.

```mermaid
flowchart LR
  P["Projet<br/>.github/workflows/pipeline.yml"] --> PL["Pipeline<br/>pipeline-python-service-trunk"]
  PL --> W1["Workflow ci<br/>python-ci"]
  PL --> WC["Workflow chart<br/>ci-helm-chart"]
  PL --> W2["Workflow delivery<br/>delivery-docker"]
  PL --> W3["Workflow deploy<br/>deploy-helm"]
  W1 --> A1["Actions<br/>ci/pre-commit, python/setup, python/test"]
  WC --> AC["Actions<br/>deploy/helm-setup, deploy/helm-template"]
  W2 --> A2["Action<br/>delivery/docker-build"]
  W3 --> A3["Actions<br/>deploy/helm-*"]
```

| Niveau | Technique GitHub | Rôle | Emplacement |
| ------------ | -------------------- | ---------------------------------------- | -------------------- |
| Fichier du projet | workflow déclenché par des événements | déclare les événements et appelle un pipeline | `.github/workflows/pipeline.yml` du projet |
| Pipeline | workflow réutilisable (`workflow_call`) | lit l'événement, décide quelles phases tournent, relie leurs sorties | `.github/workflows/pipeline-*.yml` |
| Workflow | workflow réutilisable (`workflow_call`) | fait une phase (`ci`, `version`, `delivery`, `deploy`) : runner, conteneur, permissions, enchaînement d'actions | `.github/workflows/<préfixe>-*.yml` |
| Action | action composite | une suite d'étapes réutilisable, sans runner propre | `<domaine>/<action>/action.yml` |

Les projets n'appellent que des pipelines. Un projet qui ne rentre dans aucun pipeline peut assembler lui-même les workflows dans son propre fichier : c'est un pipeline libre, que le dépôt ne maintient pas.

# Types de pipelines et thématiques

Un pipeline se définit par un type, qui dit ce qu'est le projet, et par une thématique, qui dit comment il est testé.

Un pipeline enchaîne au plus quatre phases : CI, version, livraison, déploiement. Le type dit ce qui sort du projet : rien, un artefact, ou un service qui tourne. Le suffixe dit comment il est versionné : `trunk`, chaque commit de la branche par défaut sort, identifié par son sha ; `release`, seule une version sort.

| Type | Ce qu'est le projet | Phases | Ce qui sort |
| ------------ | ---------------------------------------- | -------------------- | ---------------------------------------- |
| `ci` | dépôt de recherche, script, doc, configuration, ou code vérifié sans rien produire | CI | rien |
| `artifact-trunk` | artefact sans version, désigné par son commit (image Docker utilisée par d'autres projets, image de dev, firmware de banc, PDF de documents) | CI, livraison | un artefact à chaque commit, identifié par le sha ; pour des documents, des PDF gardés comme artefact du run, sans publication |
| `artifact-release` | artefact consommé par d'autres projets : bibliothèque, paquet, binaire, firmware | CI, version, livraison | un artefact par version |
| `service-trunk` | service déployé en continu | CI, livraison facultative, déploiement | chaque commit, identifié par le sha, déployé dans un seul environnement |
| `service-release` | service avec versions et plusieurs environnements | CI, version, livraison facultative, déploiement | chaque version, déployée en test, staging puis production |

La livraison d'un type `service` est vide quand le projet ne construit pas l'image qu'il déploie : un chart qui installe un logiciel tiers est un `service-trunk` sans livraison. Un artefact qu'un autre projet épingle dans un fichier versionné (version dans un manifeste, par exemple) est un `artifact-release` : un sha ne dit pas à celui qui met à jour ce qui a changé. Les images Docker font exception : un seul projet aurait besoin de versions numérotées, et un pipeline en demande deux. Elles sortent donc en `artifact-trunk`, et leurs utilisateurs fixent le tag `sha-<commit>`. Les combinaisons sans CI, et la version sans rien livrer, ne sont pas des types.

`pipeline-service-trunk` sait sauter la livraison : l'entrée `build-image` à `false` déploie un chart sans image construite, local ou distant, et le déploiement part sans elle. `pipeline-python-service-trunk` livre toujours une image. `pipeline-docker-artifact-trunk` est le premier pipeline du type `artifact-trunk` (REF-020). `pipeline-doc-artifact-trunk` (REF-021) en est le second : l'artefact n'est pas publié, c'est un PDF gardé avec le run, que GitHub supprime après 7 jours. Il n'a ni version ni destinataire qui l'épingle, et chaque commit a le sien.

La phase version encadre la livraison : `version-plan` donne le numéro avant, `version-publish` pose le tag après. Un tag n'existe donc que si l'artefact a été construit. Le numéro vient des labels des PR (`patch` par défaut), et une version sort à la fusion d'une PR de release tenue à jour par tagpr, un outil tiers figé par SHA. `pipeline-python-artifact-release` est le premier pipeline qui a cette phase (REF-018), `pipeline-zephyr-artifact-release` le second (REF-027).

Thématiques : Python, Zephyr, ROS, et `doc` pour les dépôts de documents compilés en PDF (`pipeline-doc-artifact-trunk`) : leurs documents sont compilés par le moteur CATIE, ce qui vaut test. `pipeline-ros-ci` (REF-023), du type `ci`, est le pipeline de la thématique `ros` : lint, compilation et tests des paquets ROS 2. Un projet hors de ces thématiques prend le pipeline sans thématique, qui lance seulement pre-commit en CI. Un pipeline n'existe que pour les combinaisons réellement utilisées ; REF-001 donne celles qui existent aujourd'hui.

Une thématique peut couvrir des projets de philosophies différentes, testés autrement : en Zephyr, une application a son propre `west.yml` et se compile telle quelle, alors qu'un driver, une carte ou un shield se teste dans un manifeste écrit autour de lui. Ce sont des variantes. Le pipeline reçoit la variante dans l'entrée `kind` et aiguille, avec un job par variante (`if: inputs.kind == '…'`), vers un workflow par variante qui n'a que ses entrées. Le pipeline décide ce qui tourne, le workflow fait la phase : la recette d'une variante ne vit jamais dans un workflow qui aiguille ses propres étapes. Une valeur inconnue appelle `ci-reject`, qui fait échouer le run ; sinon tous les jobs seraient sautés et le run finirait vert sans rien tester.

Le nom d'un pipeline suit le motif `pipeline-<thématique>-<type>`, sans thématique pour le cas générique : `pipeline-ci`, `pipeline-python-ci`, `pipeline-service-trunk`, `pipeline-python-service-trunk`, `pipeline-python-artifact-release`, `pipeline-zephyr-artifact-release`, `pipeline-doc-artifact-trunk`, `pipeline-ros-ci`. Dans `pipeline-docker-artifact-trunk`, `docker` n'est pas une thématique : il dit quel artefact sort, là où une thématique dit comment le projet est testé. Le préfixe distingue le pipeline `pipeline-python-ci` du workflow `python-ci`, qui fait sa phase CI.

# Règles de frontière

Vérifiées à chaque pull request par `scripts/lint_structure.py` (section lint de `internal.yml`).

| Règle | Raison |
| ---------------------------------------- | ---------------------------------------- |
| Seul le pipeline lit l'événement déclencheur (`github.event_name`, `github.ref`…) ; un workflow et une action prennent tout en entrée. | Un workflow se réutilise tel quel dans un autre pipeline, qui ne réagit pas aux mêmes événements. Exemple : sur une pull request, le pipeline passe `push: false` à `delivery-docker` et ne lance pas `deploy-helm`. |
| Un pipeline n'a pas d'étapes (`steps:`) ; il n'appelle que des workflows de ce dépôt, en chemin local. | Toute logique vit dans un workflow ou une action, où elle est testée et documentée. |
| Un workflow n'appelle que des actions, jamais un autre workflow. | GitHub limite l'imbrication des workflows réutilisables, et une chaîne de workflows cache l'ordre réel des phases. |
| Une action vit dans `<domaine>/<action>/`, est composite, a son `README.md`, donne un `shell` à chaque étape `run`. | Le domaine dit qui la maintient ; GitHub exige le `shell` dans une action composite. |
| Tout fichier partagé a sa fiche de doc ; le lint refuse un workflow ou une action sans elle. | La doc ne peut pas manquer. |

# Règles de croissance

- Un pipeline partagé n'existe que s'il sert tel quel à au moins deux projets.
- Une entrée ne s'ajoute que si au moins deux projets en ont besoin, et jamais sous forme de commande libre à exécuter.
- Un projet qui s'écarte d'un pipeline passe en pipeline libre, plutôt que d'ajouter une option pour lui seul.
- Si beaucoup de projets quittent un même type, c'est le type qui est à revoir.

# Nommage et rangement

GitHub n'accepte les workflows qu'à plat dans `.github/workflows/`. Constaté le 09/12/2026 : un workflow rangé dans un sous-dossier n'est jamais déclenché, et l'appeler en `uses: ./.github/workflows/<sous-dossier>/x.yml` rend l'appelant invalide (« workflows must be defined at the top level of the .github/workflows/ directory »). Les liens symboliques sont refusés aussi. Le rangement passe donc par le préfixe du nom :

| Préfixe | Contenu |
| ------------ | ---------------------------------------- |
| `pipeline-` | pipelines |
| `ci-`, `version-`, `delivery-`, `deploy-` | workflows nommés d'après leur phase : `<phase>-<outil>` (`ci-pre-commit`, `delivery-docker`, `deploy-helm`), `<phase>-<thématique>` (`delivery-python`) ou `<phase>-<rôle>` (`ci-reject`, `version-plan`, `version-publish`) |
| `python-`, `zephyr-`, `ros-` | workflows d'une thématique, nommés `<thématique>-<phase>` (`python-ci`), ou `<thématique>-<variante>-<phase>` pour une variante (`zephyr-application-ci`, `zephyr-board-ci`) |
| `internal.yml` | CI de ce dépôt, jamais appelée par les projets : un seul fichier, une section par partie du dépôt |

Les actions, elles, se rangent librement : un dossier par domaine (`ci`, `version`, `delivery`, `deploy`, `doc`, `python`, `zephyr`, `ros`), un sous-dossier par action. Les projets de test d'un domaine vont dans `<domaine>/fixtures/`. Le domaine `ros` contient les actions `setup`, `lint`, `build` et `test`, qui travaillent dans le même job sur un workspace colcon `ws`.

# Résolution des appels et versions

Un pipeline appelle ses workflows en chemin local (`uses: ./.github/workflows/<fichier>`). Constaté le 07/12/2026 : depuis un projet, ce chemin désigne ce dépôt, au même commit que le pipeline appelé. Ce qu'un projet exécute est donc exactement ce qui a été testé ensemble.

Un workflow appelle les actions en `$/<domaine>/<action>`. Cette forme désigne le dépôt qui contient le workflow, au commit en cours, sans extraction préalable ; `./` désignerait le dépôt du projet. Constaté le 29/12/2026 : dans la CI de ce dépôt, l'action est téléchargée au commit de la pull request, qui teste donc les actions qu'elle modifie. Le lint impose cette forme.

Versions : une seule version pour tout le dépôt, tags `vX.Y.Z` immuables plus un tag `v1` déplacé à chaque version compatible. Les projets appellent `@v1` : une fusion sur `main` ne les touche pas, le déplacement de `v1` si.

Il n'y a pas de fichier de version : le numéro vient du dernier tag et des labels des PR (`patch` par défaut). Le job `release` de `internal.yml` tient une PR de release avec tagpr, comme la phase version des projets ; sa seule modification est `CHANGELOG.md`. À sa fusion, une fois `internal` vert, il pose `vX.Y.Z`, crée la release GitHub et déplace le tag majeur. Une version majeure crée `v2` et laisse `v1` où il est : les projets y passent quand ils le décident.

# Concurrence

| Niveau | Groupe | Comportement |
| ------------ | -------------------- | ---------------------------------------- |
| Pipeline `ci` ou `service-trunk`, sur une pull request | par workflow appelant, release et PR | un nouveau commit annule le run précédent, job `chart` compris |
| Pipeline `docker-artifact-trunk`, sur une pull request | par workflow appelant, `target` et PR | un nouveau commit annule le run précédent |
| Pipeline `docker-artifact-trunk`, hors pull request | par run | les runs sont indépendants, aucun n'est sauté |
| Pipeline `doc-artifact-trunk`, sur une pull request | par workflow appelant, dossier des documents et PR | un nouveau commit annule le run précédent |
| Pipeline `doc-artifact-trunk`, hors pull request | par run | les runs sont indépendants, aucun n'est sauté : chaque commit garde ses PDF |
| Pipeline `ros-ci`, sur une pull request | par workflow appelant, distribution, `working-directory` et PR | un nouveau commit annule le run précédent |
| Pipeline `ros-ci`, hors pull request | par run | les runs sont indépendants, aucun n'est sauté |
| Pipeline `service-trunk`, sur une branche | par workflow appelant, release et branche | `ci`, `chart` et `delivery` traitent un commit à la fois, chacun dans son groupe ; un commit encore en attente quand un plus récent arrive est sauté |
| Pipeline `artifact-release`, sur une pull request | par workflow appelant et PR, pour le seul job `ci` | un nouveau run annule la CI du précédent |
| Pipeline `artifact-release`, sur une branche | par dépôt et branche, pour le run entier | un run à la fois, tous les autres attendent (`queue: max`) |
| `internal.yml`, sur `main` | par branche, pour le run entier | un run à la fois, tous les autres attendent (`queue: max`) ; sur une pull request, les runs sont indépendants |
| `deploy-helm` | par namespace et release | un déploiement attend la fin du précédent ; jamais d'annulation d'un déploiement en cours |

Un `helm upgrade` interrompu laisse la release en `pending-upgrade`, et les déploiements suivants échouent jusqu'à un `helm rollback` manuel. C'est pourquoi la protection vit dans `deploy-helm`, quel que soit le pipeline qui l'appelle.

Sans `queue: max`, GitHub ne garde qu'un run en attente par groupe et l'annule quand un autre arrive. Pour un déploiement, sauter un commit est sans conséquence, puisque le suivant le contient. Une release sautée ne serait jamais publiée. Une image de `docker-artifact-trunk` non plus, alors qu'un autre projet a pu fixer ce commit : ses runs ne partagent aucun groupe, et n'ont pas besoin de s'attendre puisque chacun écrit son propre tag.

# Secrets et permissions

- Les secrets passent par `secrets: inherit` (même organisation seulement). Un secret d'infrastructure, comme le kubeconfig, est un secret d'organisation lu par le workflow qui en a besoin ; le projet ne le déclare pas.
- `pipeline-zephyr-artifact-release` ne construit pas le code d'une pull request avec la clé de production : il nomme les secrets qu'il passe à sa CI (`CI_6TRON_ZEPHYR_RO` seul), à sa livraison (avec `MCUBOOT_SIGNATURE_KEY`) et à sa phase version (`SONU_PR_BOT_PRIVATE_KEY` seul). Cette règle ne vaut que pour lui : `pipeline-zephyr-ci` transmet `MCUBOOT_SIGNATURE_KEY` à sa CI quand le projet a ce secret, sur une pull request aussi.
- `CI_ROS_RO`, secret d'organisation en lecture seule, sert à importer les dépôts privés d'un fichier `.repos`. `pipeline-ros-ci` et `ros-ci` ne demandent que `contents: read`.
- Un projet qui a des secrets applicatifs remplace `secrets: inherit` par une liste explicite : `KUBECONFIG` et `values`, le bloc de values que le chart transforme en `Secret` Kubernetes (GU-001, « Passer des secrets à l'application »). GitHub n'accepte pas `inherit` avec une liste. Entre un pipeline et ses workflows, la règle reste `secrets: inherit` (sauf le cas ci-dessus), et seuls `ci-helm-chart` et `deploy-helm` lisent `values`. `pipeline-docker-artifact-trunk` ne transmet rien : ses workflows ne lisent aucun secret, et il démarre l'image du projet. `pipeline-doc-artifact-trunk` ne transmet rien non plus, et ne demande que `contents: read`.
- Les permissions du jeton GitHub sont accordées par le fichier du projet et ne peuvent que se réduire en descendant. Un pipeline `service-trunk` ou `docker-artifact-trunk` demande `contents: read` et `packages: write` ; les workflows de CI se limitent à `contents: read`, si bien que les hooks et les tests d'une pull request tournent sans le droit d'écrire dans le registre. Le job de livraison garde `packages: write` sur une pull request, alors qu'il construit le Dockerfile du projet et, avec `test-file`, lance son fichier Compose. REF-009 décrit les précautions prises pour ce test et leurs limites.
- La phase version écrit avec le jeton de l'App SONU PR Bot, créé dans le job à partir de la variable `SONU_PR_BOT_CLIENT_ID` et du secret `SONU_PR_BOT_PRIVATE_KEY`, et limité au dépôt appelant. Un pipeline `artifact-release` demande `contents: read`, et `pull-requests: write` pour les labels : il les écrit avec le jeton du workflow, car un label posé par l'App lancerait un second run. Une PR ouverte avec ce jeton déclenche la CI, ce que le `GITHUB_TOKEN` ne permet pas.
- Avec l'entrée `environment` de `deploy-helm`, un secret défini dans cet environment GitHub remplace celui de l'organisation, et ses règles de protection s'appliquent au déploiement.
- Les logs des conteneurs ne sont affichés en cas d'échec de déploiement que si le dépôt appelant est privé, car les logs Actions d'un dépôt public sont publics.
