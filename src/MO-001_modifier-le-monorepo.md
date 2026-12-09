---
titre: Modifier le dépôt des workflows
projet_id: MO-001
projet_name: Modifier le dépôt des workflows
confidentiel: Public
revision: 0.1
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

## Objet

Ce mode opératoire décrit comment ajouter, modifier ou supprimer un pipeline, un workflow ou une action de ce dépôt, avec ses tests et sa doc, sans casser les projets qui l'utilisent.

Le risque : pendant le pilote, les projets appellent `@main`, et les workflows appellent les actions en `@main`. Une fusion sur `main` s'applique au prochain run de tous les appelants, déploiements compris (REF-002, Résolution des appels et versions).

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

3. Écrire le code en respectant les règles de frontière (REF-002) : le pipeline seul lit l'événement, sans `steps:` ; un workflow n'appelle que des actions ; une action est composite, donne un `shell` à chaque `run`, passe ses entrées par `env:` plutôt que de les insérer dans le script. Commentaires et messages en anglais. Pendant le pilote, une action du dépôt s'appelle en `catie-aq/workflows/<domaine>/<action>@main`.

4. Tester. Chaque pipeline est appelé par un workflow `internal-test-<thématique>` comme le ferait un projet, sur un projet de test de `<domaine>/fixtures/`. Un nouveau pipeline ajoute un job dans le fichier de sa thématique ; une nouvelle thématique ajoute un fichier `internal-test-<thématique>.yml`. Un test qui touche le cluster déploie dans le namespace de test et désinstalle ses releases en fin de run.

5. Documenter, dans le même commit que le code :
   - fiche du workflow ou du pipeline : `docs/<nom du fichier sans extension>.md`, gabarit G1 (annexe) ;
   - fiche de l'action : `<domaine>/<action>/README.md`, gabarit G2 (annexe) ;
   - REF-001 : ligne de l'élément, statut, appelants ;
   - `README.md` : tableau « Choisir son pipeline » si un pipeline est ajouté ;
   - GU-001 ou REF-002 si l'usage ou le modèle change.

   Les fiches n'ont ni révision ni historique : l'historique git suffit. Les documents `src/` suivent la convention du `README.md` (révision, historique des versions, statut).

6. Vérifier en local :

   ```bash
   uv run --with pytest --with 'pyyaml>=6' pytest scripts/ -q
   uv run scripts/lint_structure.py
   uvx --from actionlint-py actionlint
   uvx pre-commit run --all-files
   ./compile.sh    # si un document src/ a changé
   ```

7. Ouvrir une pull request. Les workflows `internal-*` tournent sur le code de la branche ; ils doivent tous être verts. La revue revient aux propriétaires désignés par `.github/CODEOWNERS`.

8. Fusionner. Pendant le pilote, la fusion s'applique aussitôt aux appelants : surveiller le premier run de chaque appelant de REF-001 touché par le changement.

# Vérification

- Les runs `internal-*` du commit de fusion sur `main` sont verts.
- Pour un changement d'action : les runs `internal-*` de `main` après fusion sont verts, puisque la pull request a testé la version précédente de l'action.
- REF-001 et les fiches décrivent le code fusionné ; aucune fiche ne manque (le lint le refuse).

# Retour arrière

- Revenir sur le commit fautif (`git revert`) par une pull request, puis vérifier que les runs `internal-*` repassent au vert.
- Si un déploiement est resté bloqué en `pending-upgrade` ou `pending-rollback` : `helm rollback <release> <révision> -n <namespace>` vers la dernière révision `deployed`.

# Annexe : gabarits des fiches

## G1 : fiche d'un workflow ou d'un pipeline

Fichier `docs/<nom du fichier sans extension>.md`. Les trois sections Entrées, Secrets et Sorties sont obligatoires ; vides, elles gardent leur tableau d'en-tête suivi de « Aucune. » ou « Aucun. ». La première colonne contient le nom exact entre backticks.

````markdown
---
titre: <Titre lisible>
---

# <Titre lisible>

<Une ou deux phrases : ce que fait le workflow et qui l'appelle.>

Fichier : `.github/workflows/<fichier>` · Déclencheur : `workflow_call` · Runner : `<runs-on>`

## Utilisation

<Pour un pipeline : le fichier pipeline.yml du projet.>

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |

## Secrets

| Nom | Description | Requis |
| ------------ | ---------------------------------------- | ----- |

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

## Fonctionnement

<Jobs, conteneurs, étapes et actions appelées.>

## Dépendances

<Actions appelées, avec leur référence.>

## Points d'attention

<Limites et comportements à connaître ; section omise s'il n'y a rien.>
````

## G2 : fiche d'une action

Fichier `<domaine>/<action>/README.md`. Même structure que G1 sans la section Secrets, avec la ligne `Fichier : <domaine>/<action>/action.yml · Type : action composite` et un exemple d'utilisation en `steps:`.
