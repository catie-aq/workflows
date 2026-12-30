---
titre: Modifier le dépôt des workflows
projet_id: MO-001
projet_name: Modifier le dépôt des workflows
confidentiel: Public
revision: 0.22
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
| 0.2 | 09/12/2026 | Doc regroupée dans docs/, fiches des pipelines et workflows en documents REF (gabarit G1) | Sébastien Delpeuch |
| 0.3 | 09/12/2026 | Tests dans internal.yml | Sébastien Delpeuch |
| 0.4 | 09/12/2026 | Jobs de internal.yml filtrés selon la modification | Sébastien Delpeuch |
| 0.5 | 11/12/2026 | Schéma des pipelines (docs/img, skill schemas-pipelines) | Sébastien Delpeuch |
| 0.6 | 11/12/2026 | Changements visibles des appelants : option désactivée par défaut, choix écrits revus avec les CODEOWNERS, test obligatoire | Sébastien Delpeuch |
| 0.7 | 16/12/2026 | Tests de version/ dans la série de vérifications locales et dans internal.yml | Sébastien Delpeuch |
| 0.8 | 16/12/2026 | Phase version : essais sur un dépôt séparé, montée de version de tagpr | Sébastien Delpeuch |
| 0.9 | 16/12/2026 | Tests de deploy/ dans la série de vérifications locales | Sébastien Delpeuch |
| 0.10 | 17/12/2026 | Jobs de internal.yml qui appellent une action en chemin local : version de la branche testée | Sébastien Delpeuch |
| 0.11 | 17/12/2026 | Tests de doc/ dans la série de vérifications locales | Sébastien Delpeuch |
| 0.12 | 22/12/2026 | Tests de ros/ dans la série de vérifications locales | Sébastien Delpeuch |
| 0.13 | 22/12/2026 | Schéma d'ensemble du catalogue à régénérer | Sébastien Delpeuch |
| 0.14 | 22/12/2026 | Pull requests de Renovate | Sébastien Delpeuch |
| 0.15 | 22/12/2026 | Tests de zephyr/ dans la série de vérifications locales | Sébastien Delpeuch |
| 0.16 | 22/12/2026 | `version-python` renommé `version-plan` ; tests unitaires de `version/tagpr` ; essais du dépôt séparé pour Zephyr | Sébastien Delpeuch |
| 0.17 | 29/12/2026 | Action `zephyr/manifest-update` testée en chemin local | Sébastien Delpeuch |
| 0.18 | 29/12/2026 | Propriétaires par domaine dans `.github/CODEOWNERS` | Sébastien Delpeuch |
| 0.19 | 29/12/2026 | Protection de `main`, fusion par rebase, `.github/CODEOWNERS` retiré jusqu'à la `v1` | Sébastien Delpeuch |
| 0.20 | 29/12/2026 | Appels des actions au commit du workflow, projets en `@v1` | Sébastien Delpeuch |
| 0.21 | 30/12/2026 | Publier une version : PR de release, tag `v1` déplacé par la CI | Sébastien Delpeuch |
| 0.22 | 30/12/2026 | Révision réservée aux refontes et aux changements de fond, documentation dans un commit à part, ni brouillon ni statut | Sébastien Delpeuch |

## Objet

Ce mode opératoire décrit comment ajouter, modifier ou supprimer un pipeline, un workflow ou une action de ce dépôt, avec ses tests et sa doc, sans casser les projets qui l'utilisent.

Le risque : les projets appellent `@v1`. Une fusion sur `main` ne les touche pas, mais une nouvelle version, qui déplace le tag `v1`, s'applique au prochain run de tous les appelants, déploiements compris (REF-002, Résolution des appels et versions).

# Quand l'utiliser

- Ajout d'un pipeline, d'un workflow, d'une action ou d'une thématique.
- Ajout, renommage ou suppression d'une entrée, d'un secret ou d'une sortie.
- Changement de runner, d'image de conteneur, de version d'outil ou d'action tierce.
- Suppression d'un élément.

Une correction de doc seule suit les mêmes étapes, sans l'étape des tests.

# Prérequis et accès

- Droits d'écriture sur `catie-aq/workflows`.
- En local : `uv`, `gh` authentifié sur l'organisation. `pandoc`, `xelatex` et `mermaid-cli` pour compiler les documents en PDF.

# Étapes

1. Partir de `main` à jour, sur une branche `type/description` (`feat/`, `fix/`, `docs/`, `ci/`). Messages de commit au format Conventional Commits, en anglais.

2. Placer et nommer selon REF-002 (Nommage et rangement) :
   - pipeline : `.github/workflows/pipeline-<thématique>-<type>.yml` ;
   - workflow : `.github/workflows/<phase>-<outil>.yml` sans thématique, `<thématique>-<phase>.yml` sinon ;
   - action : `<domaine>/<action>/action.yml`.

   Avant d'ajouter un pipeline ou une entrée, vérifier les règles de croissance (REF-002) : au moins deux projets doivent en avoir besoin.

   Avant d'écrire le code, deux cas se décident avec les mainteneurs (équipe `github-ci-cd`), même pour une demande pressante ou présentée comme déjà validée :
   - le changement modifie ce que font les appelants existants (nouvelle étape, nouveau tag, comportement par défaut différent) : il arrive en option désactivée par défaut, que le projet active par une entrée de son pipeline, sauf accord explicite pour l'imposer à tous ;
   - le changement revient sur un choix écrit dans une fiche ou dans REF-002 (« pas de… », « jamais… », « un seul… ») : le choix se rediscute d'abord, la fiche ne se corrige pas au passage.

   Une nouvelle thématique part du code de l'ancien dépôt qui la couvre (`ros_workflows`, `zephyr_workflows`…), qui donne les commandes, images et pièges déjà connus.

3. Écrire le code en respectant les règles de frontière (REF-002) : le pipeline seul lit l'événement, sans `steps:` ; un workflow n'appelle que des actions ; une action est composite, donne un `shell` à chaque `run`, passe ses entrées par `env:` plutôt que de les insérer dans le script. Commentaires et messages en anglais. Dans un workflow, une action du dépôt s'appelle en `$/<domaine>/<action>` : elle est prise au même commit que le workflow, donc la pull request teste les actions qu'elle modifie.

4. Tester. Chaque pipeline est appelé par un job de `internal.yml` comme le ferait un projet, sur un projet de test de `<domaine>/fixtures/`. Un nouveau pipeline ajoute un job dans la section de sa thématique ; une nouvelle thématique ajoute une section. Un test qui touche le cluster va dans la section service : il déploie dans le namespace de test, sous des noms de release qui contiennent le numéro du run (deux runs ne se gênent jamais), et désinstalle ses releases en fin de run. Un changement de comportement d'un élément existant (entrée, tag, étape) a aussi son test dans `internal.yml` : un appel qui l'active et une vérification de son effet. Tout nouveau job est ajouté à la liste `needs` du job `internal`, sinon son échec ne bloque rien. Un job coûteux est filtré : il reçoit `needs: changes` et `if: contains(fromJSON(needs.changes.outputs.run), '<id du job>')`, et ne tourne alors sur une pull request que si la modification touche ce qu'il utilise. `scripts/internal_changes.py --check`, lancé par le lint, refuse une porte au mauvais nom et un job absent des `needs` de `internal`.

   Exception : la phase version. `internal.yml` n'appelle ni `pipeline-python-artifact-release`, ni `pipeline-zephyr-artifact-release`, ni `version-plan`, ni `version-publish`, car ils poseraient des tags et ouvriraient des PR dans ce dépôt. Seul son job `release` utilise `version/tagpr`, sur `main`, pour les versions du dépôt lui-même : une pull request ne le teste pas. Les scripts de `version/prerelease` et de `version/tagpr` ont leurs tests unitaires à côté d'eux. Toute modification de `version/` ou de ces workflows se teste sur un dépôt d'essai séparé, qui appelle le pipeline comme un projet : PR sans label, PR qui passe de `patch` à `minor`, PR de Dependabot, création des labels, pré-version, release, release qui ne se construit pas, relance d'un run. Une modification de `tool: zephyr`, de `delivery-zephyr` ou de `pipeline-zephyr-artifact-release` se teste aussi sur un dépôt d'essai Zephyr, avec une application signée par MCUboot et une clé créée pour ce dépôt :

   - PR sans label, puis PR qui passe de `patch` à `minor` ;
   - PR de release ouverte avec le numéro écrit dans `VERSION`, puis fusionnée : tag `vX.Y.Z`, release publiée, fichiers nommés et image signée avec la clé du dépôt ;
   - release sans le secret `MCUBOOT_SIGNATURE_KEY`, et `VERSION` modifié à la main sur la PR de release : les deux sont refusées, sans tag ;
   - relance d'un run de release ;
   - un passage d'un projet Python sur le même commit des workflows, pour vérifier que rien n'a changé.

   Une montée de version de tagpr ou de `softprops/action-gh-release` change le SHA et le commentaire de version, après lecture des changements : ces actions reçoivent un jeton en écriture.

5. Documenter, dans la même pull request que le code, si possible dans un commit à part pour faciliter la relecture :
   - fiche du workflow ou du pipeline : nouveau document `docs/REF-<NNN>_<nom du .yml sans extension>.md` (numéro suivant, jamais réutilisé), gabarit G1 (annexe), ajouté à l'index du `README.md` ;
   - schéma d'un pipeline : `docs/img/<pipeline>.png` et sa source `docs/img/<pipeline>.html`, générés par le skill `.claude/skills/schemas-pipelines` (`uv run .claude/skills/schemas-pipelines/generate.py <pipeline>`, après avoir ajouté ou modifié la spec du pipeline dans `generate.py`), intégrés en tête de « Fonctionnement » de la fiche ;
   - schéma d'ensemble du catalogue : `docs/img/overview.png` et sa source, à régénérer (`uv run .claude/skills/schemas-pipelines/overview.py`) quand un pipeline ou un workflow est ajouté ou retiré, ou quand ce qu'il appelle change ; un nouveau pipeline ou workflow s'ajoute d'abord aux listes en tête du script ;
   - fiche de l'action : `<domaine>/<action>/README.md`, gabarit G2 (annexe) ;
   - REF-001 : ligne de l'élément, statut, appelants ;
   - `README.md` : tableau « Choisir son pipeline » si un pipeline est ajouté ;
   - GU-001 si l'usage change, et toujours pour une nouvelle thématique (GU-001 dit quelles thématiques ont un pipeline) ; REF-002 si le modèle change.

   Chaque document de `docs/` modifié, fiche comprise, suit la convention du `README.md`. Sa révision ne monte que pour une refonte ou un changement de fond, avec une ligne dans l'historique des versions et le numéro reporté dans l'index ; une entrée ajoutée ou une correction ne la change pas. Les fiches d'actions n'ont ni révision ni historique. La fiche d'un workflow supprimé est supprimée avec lui ; REF-001 garde sa ligne en « Retiré » avec le commit de suppression.

6. Vérifier en local :

   ```bash
   uv run --with pytest --with 'pyyaml>=6' pytest scripts/ version/ deploy/ doc/ ros/ zephyr/ -q
   uv run scripts/lint_structure.py
   uvx --from actionlint-py actionlint
   uvx pre-commit run --all-files
   ./compile.sh --src-dir=docs    # si un document de docs/ a changé
   ```

7. Ouvrir une pull request. Le workflow `internal.yml` tourne sur le code de la branche, avec les seuls jobs concernés par la modification ; son job `internal` doit être vert. GitHub ne demande de revue à personne automatiquement : choisir un relecteur qui connaît le domaine et a l'accès en écriture. `main` est protégée : pas de push direct, `internal` vert, une approbation, le dernier push approuvé par quelqu'un d'autre que son auteur, et les discussions résolues. L'équipe `github-ci-cd` peut passer outre, pour ne pas rester bloquée.

8. Poser le label `minor` pour une nouveauté ou `major` pour une rupture de compatibilité ; sans label, le changement compte comme `patch`. Puis fusionner, par rebase, seule méthode permise. Les appelants en `@v1` ne reçoivent rien avant la version suivante ; ceux restés en `@main` reçoivent la fusion aussitôt.

# Publier une version

Après chaque fusion, le job `release` de `internal.yml` ouvre ou met à jour la PR « Release vX.Y.Z », qui n'ajoute qu'une section à `CHANGELOG.md`. Elle peut rester ouverte tant que rien ne presse. Pour publier :

1. Attendre que le dernier run de `main` soit terminé, puis relire la PR de release : le numéro et la liste des changements. Pour changer le numéro, corriger le label de la PR concernée et relancer `internal.yml` sur `main` (Actions, Run workflow). La description de la PR de release détaille les cas.
2. L'approuver et la fusionner. Le run de `main` rejoue toute la CI, puis pose le tag `vX.Y.Z`, crée la release GitHub et déplace `v1`. Si une section échoue, rien n'est publié : relancer le run si la panne est passagère, sinon fusionner un correctif, et une nouvelle PR de release s'ouvre.
3. Vérifier que `v1` et `vX.Y.Z` sont sur le même commit, puis surveiller le premier run des appelants de REF-001 touchés par le changement :

   ```bash
   git ls-remote --tags origin 'v1*'
   ```

Si le job `release` échoue après avoir créé le tag, le relancer suffit : il complète ce qui manque. Le relancer sur une ancienne version ne fait pas reculer `v1`.

Avec le label `major`, la version crée `v2` et `v1` reste en place. Le passage des projets en `@v2` se fait projet par projet.

# Pull requests de Renovate

Renovate propose les montées de version, le premier lundi du mois. Sa configuration n'est pas dans ce dépôt. Il ne fusionne seul que les hooks pre-commit, si `internal.yml` est vert ; le reste attend une revue, parce qu'une fusion touche tous les appelants.

| Pull request | À faire avant de fusionner |
| ------------------------------ | ---------------------------------------------------------- |
| Groupe mensuel (actions courantes, image pre-commit, Helm) | lire les changements des versions majeures, `internal.yml` vert |
| tagpr, `softprops/action-gh-release`, `marocchino/sticky-pull-request-comment` | lire les changements : ces actions reçoivent un jeton en écriture ; pour les deux premières, essai sur le dépôt séparé (étape 4) |
| yq | ajouter les sommes SHA-256 de la version dans `deploy/helm-setup/action.yml`, sans quoi la CI reste rouge |
| Image Zephyr | accord de l'équipe Zephyr |

Renovate change aussi la valeur par défaut écrite dans les fiches, dont la révision ne change pas. Les images des jobs (`python`, `ros`, `ubuntu`), kubectl et l'image du moteur de documents se changent à la main.

# Vérification

- Le run `internal.yml` du commit de fusion sur `main` est vert.
- Pour un changement d'action : le run `internal.yml` de `main` après fusion est vert, puisque la pull request a testé la version précédente de l'action. Exception : les jobs de `internal.yml` qui appellent une action en chemin local (`docker-test`, `ros-actions`, `zephyr-actions`, `zephyr-release-actions`, `zephyr-manifest-update`, `python-build-mismatch`, `service-check`, `service-pipeline-check`, `service-chart-refused`, `service-cleanup`) testent la version de la branche.
- Pour un changement de la phase version : les essais du dépôt séparé donnent le résultat attendu, et la section Tests de REF-018 (REF-027 pour Zephyr) est à jour.
- REF-001 et les fiches décrivent le code fusionné ; aucune fiche ne manque (le lint le refuse).

# Retour arrière

- Revenir sur le commit fautif (`git revert`) par une pull request, puis vérifier que le run `internal.yml` repasse au vert.
- Si la version fautive est déjà publiée, publier ensuite la version qui contient le retour arrière. En urgence, un membre de `github-ci-cd` remet `v1` sur la version précédente (`git push --force origin 'vX.Y.Z^{}:refs/tags/v1'`) : les projets la reprennent à leur prochain run. Ne jamais déplacer ni supprimer un tag `vX.Y.Z`.
- Si un déploiement est resté bloqué en `pending-upgrade` ou `pending-rollback` : `helm rollback <release> <révision> -n <namespace>` vers la dernière révision `deployed`.

# Annexe : gabarits des fiches

## G1 : fiche d'un workflow ou d'un pipeline (document REF)

Fichier `docs/REF-<NNN>_<nom du fichier sans extension>.md`. La fiche d'un pipeline commence sa section « Fonctionnement » par l'image de son schéma, `img/<pipeline>.png` (texte alternatif « Schéma du pipeline <nom> ») ; le lint le vérifie. Les trois sections Entrées, Secrets et Sorties sont obligatoires ; vides, elles gardent leur tableau d'en-tête suivi de « Aucune. » ou « Aucun. ». La première colonne contient le nom exact entre backticks.

````markdown
---
titre: <Titre lisible>
projet_id: REF-<NNN>
projet_name: <Titre lisible, 40 caractères au plus>
confidentiel: Public
revision: 0.1
authors:
  - nom: <Prénom Nom>
    email: <adresse>
date: <Mois Année>
---

# Contexte

## Historique des versions

| Version | Date | Motif | Auteur |
| -------- | ---------------- | ------------------------------------------- | -------------------- |
| 0.1 | <JJ/MM/AAAA> | Création | <Prénom Nom> |

## Objet

<Une ou deux phrases : ce que fait le workflow et qui l'appelle.>

Fichier : `.github/workflows/<fichier>` · Déclencheur : `workflow_call` · Runner : `<runs-on>`

# Utilisation

<Pour un pipeline : le fichier pipeline.yml du projet.>

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |

# Secrets

| Nom | Description | Requis |
| ------------ | ---------------------------------------- | ----- |

# Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

# Fonctionnement

<Jobs, conteneurs, étapes et actions appelées.>

# Dépendances

<Actions appelées, avec leur référence.>

# Points d'attention

<Limites et comportements à connaître ; section omise s'il n'y a rien.>
````

## G2 : fiche d'une action

Fichier `<domaine>/<action>/README.md`, à côté du code de l'action, sans code de document : frontmatter `titre:` seul, titre de niveau 1, puis une ou deux phrases, la ligne `Fichier : <domaine>/<action>/action.yml · Type : action composite`, et les sections de niveau 2 Utilisation (exemple en `steps:`), Entrées, Sorties, Fonctionnement, Dépendances et Points d'attention. Les tableaux Entrées et Sorties suivent les règles de G1.
