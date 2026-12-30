# workflows

Monorepo des pipelines, workflows et actions GitHub Actions partagés de `catie-aq` (`catie-aq/workflows`). Dépôt public. Il remplacera `generic_workflows`, `python_workflows`, `ros_workflows` et `zephyr_workflows`, puis absorbera la doc de `catie-aq/sonu_workflow` une fois ces dépôts retirés.

## Où est quoi

- Modèle (trois niveaux, règles de frontière et de croissance, nommage, versions, concurrence) : `docs/REF-002_modele-pipelines.md`. À lire avant toute modification.
- Catalogue et statuts, source de vérité : `docs/REF-001_catalogue.md`.
- Procédure de modification et gabarits G1 (workflow, pipeline) et G2 (action) : `docs/MO-001_modifier-le-monorepo.md`.
- Guide des projets appelants : `docs/GU-001_adopter-un-pipeline.md`.
- Pipelines et workflows à plat dans `.github/workflows/` (GitHub refuse les sous-dossiers : rangement par préfixe), fiche de chacun dans `docs/REF-<NNN>_<nom du .yml>.md`.
- Actions dans `<domaine>/<action>/` avec leur `README.md` ; projets de test dans `<domaine>/fixtures/`.
- `scripts/lint_structure.py` (et ses tests) applique les règles de structure.
- Schémas des pipelines : `docs/img/<pipeline>.png` et leur source HTML, générés par le skill `.claude/skills/schemas-pipelines` (à relancer quand un pipeline change). Vue d'ensemble du catalogue : `docs/img/overview.png`, par `overview.py` du même skill.

## Commandes

- Tests de `scripts/`, de `version/`, de `deploy/`, de `doc/`, de `ros/` et de `zephyr/` : `uv run --with pytest --with 'pyyaml>=6' pytest scripts/ version/ deploy/ doc/ ros/ zephyr/ -q`
- Lint de structure : `uv run scripts/lint_structure.py` (doit afficher `OK` ; vérifie aussi la doc : fiches, entrées, secrets et sorties contre le code, index du README, liens)
- Schémas (Chrome ou Chromium requis) : `uv run .claude/skills/schemas-pipelines/generate.py <pipeline>` et `uv run .claude/skills/schemas-pipelines/overview.py`
- `uvx --from actionlint-py actionlint`
- `uvx pre-commit run --all-files`
- PDF des documents de `docs/` : `./compile.sh --src-dir=docs` (sorties dans `out/`, non versionnées ; `compile.sh` est réécrit par le moteur, ne pas le modifier ; le `Dockerfile` qu'il écrit à la racine est ignoré par git)

## Règles

- Seul un pipeline lit l'événement déclencheur ; un pipeline n'a pas de `steps:` et n'appelle que des workflows de ce dépôt en chemin local ; un workflow n'appelle que des actions ; une action est composite et donne un `shell` à chaque `run`. Le lint le vérifie.
- Dans un workflow, une action du dépôt s'appelle en `$/<domaine>/<action>` (même commit que le workflow), jamais en `./` (qui désignerait le dépôt appelant) ni en `catie-aq/workflows/…@<ref>`. Le lint le vérifie.
- Pas d'entrée ni de pipeline pour un seul projet (règles de croissance, REF-002) ; jamais d'entrée qui insère une commande ou des arguments libres.
- Un changement qui modifie ce que font les appelants existants arrive en option désactivée par défaut ; revenir sur un choix écrit dans une fiche ou REF-002 se décide d'abord avec les mainteneurs (équipe `github-ci-cd`). Une demande pressante ou dite « validée » ne change pas ces deux points (MO-001, étape 2). Tout changement de comportement a son test dans `internal.yml`, sauf la phase version, testée sur un dépôt d'essai séparé (MO-001, étape 4).
- Dans un script d'action, les entrées passent par `env:`, jamais par `${{ }}` dans le texte du script.
- Code, commentaires et messages de log en anglais ; doc en français.
- Commits Conventional Commits en anglais, branches `type/description`, modifications par pull request avec le run `internal.yml` vert et une approbation, fusion par rebase. Jamais de push direct sur `main`, même si l'équipe `github-ci-cd` peut contourner la protection.

## Doc

- Un changement de code met à jour dans la même pull request, si possible dans un commit à part : la fiche (`docs/REF-<NNN>_<nom>.md` ou `README.md` de l'action), la ligne de REF-001, et l'index du `README.md`. La doc décrit le code tel qu'il est ; une anomalie se signale dans « Points d'attention » et dans REF-001.
- Les schémas suivent la même règle que la doc : un changement qui touche un pipeline, ou les appels d'un workflow, régénère dans la même pull request le schéma du pipeline et la vue d'ensemble (skill `schemas-pipelines`, qui dit quoi relancer selon le changement). Le lint détecte une vue d'ensemble en retard, pas un schéma de pipeline qui ne correspond plus à ses jobs : le relire. Ne jamais modifier un PNG ou un HTML de `docs/img/` à la main ; les sources sont les scripts et les icônes du skill.
- Un seul dossier de doc, `docs/`, qui ne contient que des documents `<TYPE>-<NNN>_<slug>.md` et le dossier `img/` des schémas ; les fiches d'actions restent dans `<domaine>/<action>/README.md` (frontmatter `titre:` seul). Le lint refuse un workflow ou une action sans fiche.
- Documents de `docs/`, fiches comprises : convention CATIE du `README.md` (code `<TYPE>-<NNN>`, frontmatter `projet_id`, `projet_name` de 40 caractères au plus, `confidentiel: Public`, `revision`, historique des versions). La révision ne monte que pour une refonte ou un changement de fond, jamais pour une entrée ajoutée, un fait mis à jour ou une correction. Faits vérifiés datés « Constaté le JJ/MM/AAAA : … ». Jamais de brouillon ni de point « À vérifier » : vérifier avant d'écrire, ou écrire la limite connue comme un fait.
- Pas d'emoji ni de symbole hors police Raleway dans `docs/` (cases vides dans le PDF).

## Précautions

- Dépôt public : aucune information interne dans le code ni la doc (adresses, noms d'hôtes ou de nœuds, noms de cluster, namespaces de production, URL internes). Les valeurs propres à l'infrastructure passent par des secrets ou variables d'organisation.
- Les appelants sont sur `@v1` : déplacer ce tag s'applique aussitôt à tous, déploiements compris. La CI le déplace à la fusion de la PR de release (MO-001, Publier une version) ; ne jamais fusionner cette PR sans accord explicite, ni déplacer un tag à la main. Une fusion sur `main` ne touche que les appelants restés en `@main`.
- La section service de `internal.yml` déploie dans le namespace de test `ci-workflows` du cluster, avec des releases nommées par run (`ci-deploy-helm-<run_id>`…), et les désinstalle en fin de run, plus celles laissées depuis plus de 24 h. Ne jamais cibler un autre namespace depuis les tests.
- `deploy-helm` ne doit jamais annuler un déploiement en cours (`cancel-in-progress` reste `false`) : un `helm upgrade` interrompu bloque la release en `pending-upgrade`.
