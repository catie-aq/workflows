---
titre: Action zephyr/manifest-update
---

# Action zephyr/manifest-update

Met à jour un manifeste west : chaque dépôt de l'organisation passe au dernier commit de sa branche par défaut. À lancer chaque semaine dans un dépôt de manifeste, qui ouvre ensuite une PR avec le résultat.

Fichier : `zephyr/manifest-update/action.yml` · Type : action composite

## Utilisation

```yaml
steps:
  - uses: actions/checkout@v4
  - uses: catie-aq/workflows/zephyr/manifest-update@main
    id: update
    with:
      token: ${{ secrets.CI_6TRON_ZEPHYR_RO }}
```

Le manifeste est modifié sur place. Le résumé des changements, en Markdown, est dans le fichier `${{ steps.update.outputs.summary }}` : il peut servir de description à la PR. L'action ne crée ni commit ni PR.

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `manifest` | string | Chemin du manifeste west, modifié sur place | non | `west.yml` |
| `token` | string | Jeton qui peut lire les dépôts du manifeste | oui | |

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |
| `summary` | Chemin absolu du résumé (Markdown), tel que le job le voit (dans le conteneur) |

## Fonctionnement

Le job doit tourner dans une image avec Python 3. Si PyYAML manque, il est installé à part, dans le dossier temporaire du job.

1. L'adresse de chaque projet vient de `url`, ou de `remote` (à défaut `defaults.remote`) et de `repo-path` (à défaut `name`).
2. Une révision est mise à jour si le dépôt est dans l'organisation qui lance le workflow et si elle est un commit complet. Les tags, les branches, les projets sans `revision` et les dépôts d'autres organisations restent tels quels ; le journal les nomme.
3. L'API de GitHub donne le dernier commit de la branche par défaut. Une erreur de connexion ou du serveur est réessayée deux fois.
4. Seul le texte de la révision change. Les commentaires, la mise en forme et les autres lignes sont gardés.
5. Avant d'écrire, l'action relit le résultat et vérifie que seules les révisions attendues ont changé.
6. Le résumé a une ligne par dépôt modifié, avec un lien vers la comparaison des deux commits, ou « No revision to update. ».

L'action échoue sans modifier le manifeste si un dépôt ne répond pas (ils sont tous nommés dans le message), si une entrée n'a pas de `name` ou de `remote` connu, si aucun projet de l'organisation n'est fixé sur un commit, ou si le jeton est vide. Une révision écrite avec un alias YAML, une clé en double ou une clé de fusion (`<<`) est refusée aussi.

## Dépendances

- PyYAML 6.0.2, pris sur PyPI si l'image ne l'a pas.

## Points d'attention

- Le jeton doit pouvoir lire tous les dépôts de l'organisation cités, privés compris : un seul refus arrête la mise à jour.
- `manifest` est lu tel quel : une variable comme `$GITHUB_WORKSPACE` n'est pas remplacée. Un chemin relatif part de la racine du job.
- Une PR ouverte avec `GITHUB_TOKEN` ne déclenche pas la CI du dépôt : l'ouvrir avec le jeton d'une App.
- Seul le premier fichier est lu : les manifestes importés par `import` ou `self.import` ne sont pas mis à jour.
- Elle remplace `update_manifest` de `zephyr_workflows`, sans ses matrices ni son manifeste de test. Un seul projet s'en sert : elle est partagée par exception, car la mise à jour du manifeste 6TRON en dépend.
