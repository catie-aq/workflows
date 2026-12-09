---
titre: Modèle pipeline, workflow, action
projet_id: REF-002
projet_name: Modèle pipeline, workflow, action
confidentiel: Public
revision: 0.4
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

## Objet

Ce document explique comment le dépôt est construit : les trois niveaux pipeline, workflow et action, les règles qui les séparent, et les raisons de ces règles. Il s'adresse à quelqu'un qui veut comprendre ce qui se passe quand un projet appelle un pipeline, ou qui va modifier le dépôt.

Pour adopter un pipeline dans un projet, lire GU-001. Pour la liste de ce qui existe, lire REF-001. Pour modifier le dépôt, suivre MO-001.

# Trois niveaux

Un projet appelle un pipeline. Le pipeline enchaîne des workflows, un par phase. Chaque workflow assemble des actions.

```mermaid
flowchart LR
  P["Projet<br/>.github/workflows/pipeline.yml"] --> PL["Pipeline<br/>pipeline-python-service-trunk"]
  PL --> W1["Workflow ci<br/>python-ci"]
  PL --> W2["Workflow delivery<br/>delivery-docker"]
  PL --> W3["Workflow deploy<br/>deploy-helm"]
  W1 --> A1["Actions<br/>ci/pre-commit, python/setup, python/test"]
  W2 --> A2["Action<br/>delivery/docker-build"]
  W3 --> A3["Actions<br/>deploy/helm-*"]
```

| Niveau | Technique GitHub | Rôle | Emplacement |
| ------------ | -------------------- | ---------------------------------------- | -------------------- |
| Fichier du projet | workflow déclenché par des événements | déclare les événements et appelle un pipeline | `.github/workflows/pipeline.yml` du projet |
| Pipeline | workflow réutilisable (`workflow_call`) | lit l'événement, décide quelles phases tournent, relie leurs sorties | `.github/workflows/pipeline-*.yml` |
| Workflow | workflow réutilisable (`workflow_call`) | fait une phase (`ci`, `delivery`, `deploy`, plus tard `version`) : runner, conteneur, permissions, enchaînement d'actions | `.github/workflows/<préfixe>-*.yml` |
| Action | action composite | une suite d'étapes réutilisable, sans runner propre | `<domaine>/<action>/action.yml` |

Les projets n'appellent que des pipelines. Un projet qui ne rentre dans aucun pipeline peut assembler lui-même les workflows dans son propre fichier : c'est un pipeline libre, que le dépôt ne maintient pas.

# Types de pipelines et thématiques

Un pipeline se définit par un type, qui dit ce que le projet livre et comment il est versionné, et par une thématique, qui dit comment il est testé.

| Type | Ce que fait le projet | Version | Livraison | Déploiement |
| ------------ | ---------------------------------------- | ------------ | ------------ | ------------ |
| `ci-only` | dépôt de recherche, script, doc, configuration | aucune | aucune | aucun |
| `service-trunk` | service en conteneur déployé en continu | aucune, l'image est identifiée par le sha du commit | à chaque commit de la branche par défaut | un seul environnement, après la livraison |
| `service-release` | service avec versions et plusieurs environnements | release | par version | test, staging, production |
| `artifact-release` | bibliothèque, paquet, binaire, firmware | release | si la version change | aucun |

Thématiques : Python, Zephyr, ROS. Un projet hors de ces trois thématiques prend le pipeline sans thématique, qui lance seulement pre-commit en CI. Un pipeline n'existe que pour les combinaisons réellement utilisées ; REF-001 donne celles qui existent aujourd'hui.

Une thématique peut couvrir des projets de philosophies différentes, testés autrement : en Zephyr, une application a son propre `west.yml` et se compile telle quelle, alors qu'un driver se teste dans un manifeste écrit autour de lui. Ce sont des variantes. Le pipeline reçoit la variante dans l'entrée `kind` et aiguille, avec un job par variante (`if: inputs.kind == '…'`), vers un workflow par variante qui n'a que ses entrées. Le pipeline décide ce qui tourne, le workflow fait la phase : la recette d'une variante ne vit jamais dans un workflow qui aiguille ses propres étapes. Une valeur inconnue appelle `ci-reject`, qui fait échouer le run ; sinon tous les jobs seraient sautés et le run finirait vert sans rien tester.

Le nom d'un pipeline suit le motif `pipeline-<thématique>-<type>`, sans thématique pour le cas générique : `pipeline-ci-only`, `pipeline-python-ci-only`, `pipeline-service-trunk`, `pipeline-python-service-trunk`.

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
| `ci-`, `version-`, `delivery-`, `deploy-` | workflows sans thématique, nommés `<phase>-<outil>` (`ci-pre-commit`, `delivery-docker`, `deploy-helm`) |
| `python-`, `zephyr-`, `ros-` | workflows d'une thématique, nommés `<thématique>-<phase>` (`python-ci`), ou `<thématique>-<variante>-<phase>` pour une variante (`zephyr-application-ci`, `zephyr-driver-ci`) |
| `internal.yml` | CI de ce dépôt, jamais appelée par les projets : un seul fichier, une section par partie du dépôt |

Les actions, elles, se rangent librement : un dossier par domaine (`ci`, `version`, `delivery`, `deploy`, `python`, `zephyr`, `ros`), un sous-dossier par action. Les projets de test d'un domaine vont dans `<domaine>/fixtures/`.

# Résolution des appels et versions

Un pipeline appelle ses workflows en chemin local (`uses: ./.github/workflows/<fichier>`). Constaté le 07/12/2026 : depuis un projet, ce chemin désigne ce dépôt, au même commit que le pipeline appelé. Ce qu'un projet exécute est donc exactement ce qui a été testé ensemble.

Les workflows appellent les actions en `catie-aq/workflows/<domaine>/<action>@main` pendant le pilote. Le dépôt est privé, et un projet ne peut pas l'extraire pour utiliser ses actions au même commit (constaté le 08/12/2026). Conséquence : une pull request qui modifie une action est testée avec la version de `main`. Au passage en public, les actions seront appelées en `./<domaine>/<action>` après extraction du dépôt au commit du workflow, et le lint imposera cette forme.

Versions : une seule version pour tout le dépôt, tags `vX.Y.Z` immuables plus un tag `v1` déplacé à chaque version compatible. Les projets appelleront `@v1`. Pendant le pilote, il n'y a pas encore de version et les appelants utilisent `@main` : une fusion sur `main` s'applique aussitôt à eux.

# Concurrence

| Niveau | Groupe | Comportement |
| ------------ | -------------------- | ---------------------------------------- |
| Pipeline, sur une pull request | par workflow appelant, release et PR | un nouveau commit annule le run précédent |
| Pipeline, sur une branche | par workflow appelant, release et branche | `ci` et `delivery` traitent un commit à la fois ; un commit encore en attente quand un plus récent arrive est sauté |
| `deploy-helm` | par namespace et release | un déploiement attend la fin du précédent ; jamais d'annulation d'un déploiement en cours |

Un `helm upgrade` interrompu laisse la release en `pending-upgrade`, et les déploiements suivants échouent jusqu'à un `helm rollback` manuel. C'est pourquoi la protection vit dans `deploy-helm`, quel que soit le pipeline qui l'appelle.

# Secrets et permissions

- Les secrets passent par `secrets: inherit` à chaque niveau (même organisation seulement). Un secret d'infrastructure, comme le kubeconfig, est un secret d'organisation lu par le workflow qui en a besoin ; le projet ne le déclare pas.
- Les permissions du jeton GitHub sont accordées par le fichier du projet et ne peuvent que se réduire en descendant. Un pipeline `service-trunk` demande `contents: read` et `packages: write` ; les workflows de CI se limitent à `contents: read`, si bien que le code d'une pull request ne reçoit jamais le droit d'écrire dans le registre.
- Avec l'entrée `environment` de `deploy-helm`, un secret défini dans cet environment GitHub remplace celui de l'organisation, et ses règles de protection s'appliquent au déploiement.
- Les logs des conteneurs ne sont affichés en cas d'échec de déploiement que si le dépôt appelant est privé, car les logs Actions d'un dépôt public sont publics.
