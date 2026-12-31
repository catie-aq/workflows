---
titre: Action version/tagpr
---

# Action version/tagpr

Tient à jour la PR de release d'un projet Python, d'une application Zephyr, d'un dépôt d'actions ou d'une image Docker avec [Songmu/tagpr](https://github.com/Songmu/tagpr) (`plan`), puis pose le tag et crée la release GitHub une fois l'artefact construit (`apply`). Utilisée par les workflows `version-plan` et `version-publish`, et par le job `release` de `internal.yml` pour ce dépôt.

Fichier : `version/tagpr/action.yml` · Type : action composite

## Utilisation

```yaml
steps:
  - uses: actions/checkout@v4
    with:
      ref: ${{ inputs.commit }}
      fetch-depth: 0
      persist-credentials: false
  - id: plan
    uses: catie-aq/workflows/version/tagpr@v1
    with:
      mode: plan
      tool: uv
      default-branch: main
      commit: ${{ inputs.commit }}
      token: ${{ steps.app.outputs.token }}
```

Le job tourne dans un conteneur Python où `git` est disponible, et `pip` pour un projet Python (par exemple `python:3.12`). `token` est le jeton de l'App SONU PR Bot : une PR ouverte avec le `GITHUB_TOKEN` du job ne déclencherait aucun workflow.

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `mode` | string | `plan` ou `apply` | oui | |
| `tool` | string | Gestionnaire du projet Python, `uv` ou `poetry`, `zephyr` pour une application Zephyr, `actions` pour un dépôt d'actions et de workflows, ou `docker` pour une image Docker | oui | |
| `working-directory` | string | Dossier du projet Python ou de l'application Zephyr, relatif à la racine | non | `.` |
| `default-branch` | string | Branche d'où partent les releases | oui | |
| `commit` | string | Commit de cette branche sur lequel porte le run | oui | |
| `plan` | string | Pour `apply` : sortie `plan` du mode `plan` | non | `""` |
| `token` | string | Jeton en écriture sur le contenu et les PR, en lecture sur les issues | oui | |

## Sorties

Remplies par `plan` quand le commit est la fusion de la PR de release, vides sinon.

| Nom | Description |
| ------------ | ---------------------------------------- |
| `version` | Version à construire et à publier |
| `plan` | Plan à rendre à `apply` |

## Fonctionnement

1. Échec avec un message `::error title=version::` si `mode` ou `tool` a une autre valeur, si `working-directory` n'est pas un chemin relatif simple, ou s'il ne contient pas de `pyproject.toml` (`VERSION` avec `zephyr` ; le message montre alors le fichier à créer ; rien n'est exigé avec `actions` ni `docker`).
2. Place la copie de travail sur la branche `default-branch`, au commit `commit`, et installe le gestionnaire avec `pip` (rien avec `zephyr`, `actions` ni `docker`).
3. Lance `Songmu/tagpr` (v1.22.1, figée par SHA) dans le mode demandé.
4. En mode `apply` avec `actions`, déplace le tag majeur (`major_tag.py`).
5. Met en français les phrases fixes des notes de GitHub.
6. Lit la version dans le plan, s'il y en a un.

Réglages de tagpr, communs à tous les projets et passés par des variables d'environnement. Un fichier `.tagpr` du projet est ignoré :

| Réglage | Valeur |
| -------------------- | ---------------------------------------- |
| Branche de release | `default-branch` |
| Fichier de version | `pyproject.toml` de `working-directory` ; aucun (`-`) avec `zephyr`, `actions` et `docker` |
| Préfixe `v` des tags | aucun pour Python et `docker`, un tag `v1.2.0` n'est pas reconnu ; `v` avec `zephyr` et `actions`, où `1.2.0` et `sdk-v0.4.1` ne comptent pas |
| Commande avant la montée | `prepare.sh` : repart de la pointe de la branche, ajoute `.github/release.yml` s'il manque, puis remet dans `pyproject.toml` la version du dernier tag, ou écrit la nouvelle dans `VERSION` avec `zephyr` |
| Commande après la montée | `lock_version.py` avec uv : écrit la version dans `uv.lock` ; aucune avec Poetry, `zephyr`, `actions` ni `docker` |
| Messages de commit | préfixe `chore(release):` |

`prepare.sh` remet la version du dernier tag parce que tagpr la remplace par la suivante. Si le fichier en porte une autre (release fusionnée mais jamais publiée, modification à la main), tagpr ne trouverait rien à remplacer et garderait cette version, quels que soient les labels. Sans aucun tag, le script laisse `pyproject.toml` tel quel : la version du fichier est celle de la première release.

## Application Zephyr

tagpr ne sait pas lire le fichier `VERSION` de Zephyr, qui coupe le numéro en plusieurs lignes : il tourne sans fichier de version et calcule le numéro avec les tags et les labels. `prepare.sh` lance alors `write_version.py`, qui écrit `VERSION_MAJOR`, `VERSION_MINOR` et `PATCHLEVEL`, remet `VERSION_TWEAK` à 0 et vide `EXTRAVERSION` si ces lignes existent, et laisse les autres. Sans aucun tag, la première version est `v0.0.1`, `v0.1.0` avec `minor` ou `v1.0.0` avec `major` : le numéro déjà écrit dans `VERSION` n'est pas repris. Un label `tagpr:minor` ou `tagpr:major` ajouté ou retiré sur la PR de release peut changer le numéro, mais `VERSION` ne suit qu'au run suivant : relancer le workflow avant de fusionner, sinon la release est refusée.

Hors de la PR de release, une modification de `VERSION` à la main est sans effet : le script le réécrit. Sur la PR de release, tagpr garde la modification et la release est refusée.

## Dépôt d'actions

Avec `actions`, la version n'est écrite dans aucun fichier : la PR de release ne contient que la section de `CHANGELOG.md`, et `.github/release.yml` si le dépôt n'en a pas. Après avoir posé `vX.Y.Z`, `major_tag.py` place le tag majeur (`v1` pour `v1.2.3`) sur le même commit, ou le crée pour une nouvelle version majeure. Il ne le déplace pas si une version plus haute de la même majeure existe : relancer une ancienne release ne fait pas reculer les appelants. Si le déplacement échoue, le job échoue et le relancer suffit.

## Image Docker

Avec `docker`, la version n'existe que dans les tags git `X.Y.Z`, sans `v` : aucun fichier de version n'est lu ni écrit, et la PR de release ne contient que la section de `CHANGELOG.md`, et `.github/release.yml` si le dépôt n'en a pas. La description annonce que l'image est construite et testée, puis qu'elle reçoit le numéro une fois le tag et la release GitHub créés. L'action ne construit et ne pousse aucune image.

## PR de release et publication

En mode `plan`, sur un commit ordinaire, tagpr ouvre ou met à jour une PR depuis une branche `tagpr-from-<dernière version>`, avec le label `tagpr`. Elle contient la version dans `pyproject.toml` et `uv.lock` avec uv (dans `VERSION` avec `zephyr`, nulle part avec `actions` et `docker`), et une section de `CHANGELOG.md` à la racine du dépôt. Les notes viennent de GitHub, à partir des titres des PR. Si le dépôt n'a pas de `.github/release.yml`, la PR y ajoute [le nôtre](release.yml) : il range les PR par niveau (changements incompatibles, nouveautés, corrections) et exclut la PR de release. GitHub le lit sur la branche, donc il compte à partir de la release suivante. Le projet peut le modifier.

Le titre de la PR est `Release X.Y.Z` (`Release vX.Y.Z` avec `zephyr` et `actions`). La description, en français, donne la version précédente, la liste des changements, les points à vérifier avant de fusionner, ce qui se passe ensuite et la façon de corriger le numéro. Elle nomme le paquet Python, ou le dépôt avec `zephyr`, `actions` et `docker`. Avec `zephyr`, elle parle du firmware, des fichiers `.hex` et `.bin` et de ne pas modifier `VERSION` à la main. tagpr la réécrit en entier à chaque mise à jour : une modification à la main se perd. GitHub écrit les phrases fixes des notes en anglais (« What's Changed », « Full Changelog ») : `translate.py` les met en français dans la PR et dans la release. Il ne touche pas à `CHANGELOG.md`, où « by » et « in » restent.

En mode `apply`, tagpr vérifie que le plan est toujours valable, pose le tag sur le commit et crée la release GitHub. Un tag déjà posé sur ce commit et une release déjà créée sont acceptés.

## Dépendances

- `Songmu/tagpr`, action tierce figée par SHA (v1.22.1).
- `uv` ou `poetry`, installé par `pip`, pour un projet Python.

## Points d'attention

- Les modes `plan` et `apply` de tagpr sont expérimentaux. Tester toute nouvelle version sur le dépôt d'essai avant de changer le SHA (MO-001).
- `version` doit être statique et placée dans `pyproject.toml` avant les dépendances et `[build-system]` : tagpr remplace la première occurrence de l'ancien numéro, qui peut aussi être celui d'une dépendance.
- tagpr reçoit le jeton de l'App, et les commandes qu'il lance tournent à côté de lui : elles n'exécutent pas de code du projet ni de ses dépendances. C'est pourquoi `uv lock` n'est pas appelé ; il pourrait aussi changer la version d'une dépendance dans la PR de release.
- Une variable vide ferait lire à tagpr le fichier `.tagpr` du projet, qui pourrait lancer une commande à côté du jeton, publier un brouillon ou changer le format des tags. L'entrée `config` de tagpr désigne donc un fichier qui n'existe pas (`/nonexistent/tagpr`), lu comme une configuration sans réglage. tagpr créerait ce fichier si la branche de release, le fichier de version ou le préfixe `v` étaient vides ; ils sont toujours donnés. À revérifier à chaque montée de version.
- Une fusion faite dans les quelques secondes entre la lecture de la branche et l'écriture de la PR de release peut encore y être annulée, jusqu'au run suivant. Attendre la fin du dernier run avant de fusionner cette PR.
- Le SHA fige le code de l'action. Elle télécharge à chaque run le binaire de tagpr v1.22.1 et le contrôle par attestation si `gh` est disponible, sinon avec le fichier `SHA256SUMS` de la même release.
- Une PR sans label de niveau compte comme `patch`. Une PR de Dependabot aussi, quels que soient ses labels.
- Un label `tagpr:minor` ou `tagpr:major` déjà posé sur la PR de release y reste, même si le label de la PR d'origine est corrigé à la baisse. Il faut le retirer aussi.
- Une correction faite à la main dans `CHANGELOG.md` sur la PR de release se perd à la mise à jour suivante. La faire juste avant de fusionner.
- La release d'un paquet qui n'a pas pu être construit laisse sa section dans `CHANGELOG.md`. La PR de release suivante en ajoute une autre : retirer celle en trop.
- La version du gestionnaire n'est pas fixée : `pip` installe la dernière.
- Avec `zephyr`, tagpr rejoue après `prepare.sh` les commits faits à la main sur la PR de release : une modification de `VERSION` y reste si elle ne crée pas de conflit, sans changer le numéro du tag, et la release est refusée.
- Avec `zephyr`, un fichier `VERSION` incomplet (une ligne `VERSION_MAJOR`, `VERSION_MINOR` ou `PATCHLEVEL` manquante ou en double) donne un run rouge, et pourtant une PR de release dont `VERSION` n'a pas le nouveau numéro. Si elle est fusionnée, la livraison refuse la release. Compléter le fichier sur la branche par défaut.
- Avec `actions`, déplacer le tag majeur change aussitôt ce que lancent tous les appelants. Une règle qui protège les tags `v*` doit laisser passer l'App SONU PR Bot.
- Avec `docker`, la « dernière version publiée » de la description ne compte que les tags `X.Y.Z`, alors que tagpr lit aussi les tags sans `v` à un ou deux nombres (`3.14` vaut `3.14.0`). Un tel tag plus haut que la dernière version `X.Y.Z`, ou présent sans aucun tag `X.Y.Z`, sert de base au numéro suivant. Constaté le 31/12/2026 à la lecture du code de tagpr v1.22.1, sans essai.
- Les tests unitaires sont dans `test_action.py`, `test_write_version.py`, `test_lock_version.py`, `test_major_tag.py` et `test_translate.py`.

Constaté le 16/12/2026 sur le dépôt d'essai : releases publiées avec un projet uv et avec un projet Poetry.

Les modes `actions` et `docker` sont couverts par les tests unitaires, sans release complète à ce jour.
