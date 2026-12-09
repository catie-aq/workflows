# workflows

Monorepo des pipelines, workflows et actions GitHub Actions partagés de `catie-aq` (`catie-aq/workflows`). Privé pendant le pilote, destiné à devenir public. Il remplacera `generic_workflows`, `python_workflows`, `ros_workflows` et `zephyr_workflows`, puis absorbera la doc de `catie-aq/sonu_workflow` une fois ces dépôts retirés.

## Où est quoi

- Modèle (trois niveaux, règles de frontière et de croissance, nommage, versions, concurrence) : `src/REF-002_modele-pipelines.md`. À lire avant toute modification.
- Catalogue et statuts, source de vérité : `src/REF-001_catalogue.md`.
- Procédure de modification et gabarits G1 (workflow, pipeline) et G2 (action) : `src/MO-001_modifier-le-monorepo.md`.
- Guide des projets appelants : `src/GU-001_adopter-un-pipeline.md`.
- Pipelines et workflows à plat dans `.github/workflows/` (GitHub refuse les sous-dossiers : rangement par préfixe), fiches dans `docs/<nom>.md`.
- Actions dans `<domaine>/<action>/` avec leur `README.md` ; projets de test dans `<domaine>/fixtures/`.
- `scripts/lint_structure.py` (et ses tests) applique les règles de structure.

## Commandes

- Tests du lint : `uv run --with pytest --with 'pyyaml>=6' pytest scripts/ -q`
- Lint de structure : `uv run scripts/lint_structure.py` (doit afficher `OK`)
- `uvx --from actionlint-py actionlint`
- `uvx pre-commit run --all-files`
- Doc des fiches contre le code, depuis un clone de `catie-aq/sonu_workflow` placé à côté : `uv run scripts/check_docs.py workflows`
- PDF des documents `src/` : `./compile.sh` (sorties dans `out/`, non versionnées)

## Règles

- Seul un pipeline lit l'événement déclencheur ; un pipeline n'a pas de `steps:` et n'appelle que des workflows de ce dépôt en chemin local ; un workflow n'appelle que des actions ; une action est composite et donne un `shell` à chaque `run`. Le lint le vérifie.
- Pendant le pilote, les actions du dépôt s'appellent en `catie-aq/workflows/<domaine>/<action>@main`, jamais en `./` (qui désignerait le dépôt appelant). Au passage en public, la règle s'inverse.
- Pas d'entrée ni de pipeline pour un seul projet (règles de croissance, REF-002) ; jamais d'entrée qui insère une commande ou des arguments libres.
- Dans un script d'action, les entrées passent par `env:`, jamais par `${{ }}` dans le texte du script.
- Code, commentaires et messages de log en anglais ; doc en français.
- Commits Conventional Commits en anglais, branches `type/description`, modifications par pull request avec les `internal-*` verts.

## Doc

- Un changement de code met à jour dans le même commit : la fiche (`docs/<nom>.md` ou `README.md` de l'action), la ligne de REF-001, et le `README.md` si un pipeline est ajouté. La doc décrit le code tel qu'il est ; une anomalie se signale dans « Points d'attention » et dans REF-001.
- Fiches : frontmatter `titre:` seul, ni révision ni historique. Le lint refuse un workflow ou une action sans fiche.
- Documents `src/` : convention CATIE du `README.md` (code `<TYPE>-<NNN>`, frontmatter `projet_id`, `projet_name` de 40 caractères au plus, `confidentiel: Public`, `revision`, historique des versions, statut dans l'index). Faits vérifiés datés « Constaté le JJ/MM/AAAA : … » ; ce qui n'est pas vérifié s'écrit `> À vérifier : …`.
- Pas d'emoji ni de symbole hors police Raleway dans `src/` (cases vides dans le PDF).

## Précautions

- Dépôt destiné à être public : aucune information interne dans le code ni la doc (adresses, noms d'hôtes ou de nœuds, noms de cluster, namespaces de production, URL internes). Les valeurs propres à l'infrastructure passent par des secrets ou variables d'organisation.
- Pendant le pilote, les appelants sont sur `@main` : une fusion s'applique aussitôt, déploiements compris.
- `internal-test-service` déploie dans le namespace de test `ci-workflows` du cluster et désinstalle ses releases. Ne jamais cibler un autre namespace depuis les tests.
- `deploy-helm` ne doit jamais annuler un déploiement en cours (`cancel-in-progress` reste `false`) : un `helm upgrade` interrompu bloque la release en `pending-upgrade`.
