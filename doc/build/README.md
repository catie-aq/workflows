---
titre: Action doc/build
---

# Action doc/build

Compile en PDF les documents Markdown d'un dossier avec le moteur de documents CATIE, et refuse ceux qui sortent cassés. Le moteur signale certaines erreurs seulement dans son journal (schéma Mermaid, image absente) : l'action contrôle le PDF de chaque document et lit le journal. Les PDF restent dans `out/` ; les garder (artefact) est l'affaire de l'appelant.

Fichier : `doc/build/action.yml` · Type : action composite

## Utilisation

À lancer dans le conteneur de l'image du moteur, qui contient le moteur dans `/opt/doc-engine` :

```yaml
jobs:
  documents:
    runs-on: ubuntu-latest
    container:
      image: ghcr.io/catie-aq/doc_latex-template_config:sha-6d56c414fff4d8801cd7eea2d5d89753d4c1e29b
    steps:
      - uses: actions/checkout@v4
      - id: build
        uses: catie-aq/workflows/doc/build@main
        with:
          source-directory: docs
      - uses: actions/upload-artifact@v4
        with:
          name: ${{ steps.build.outputs.artifact-name }}
          path: ${{ steps.build.outputs.pdf-directory }}
```

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `source-directory` | string | Dossier des fichiers `.md` à compiler, relatif à la racine du dépôt (les fichiers placés directement dedans, pas ses sous-dossiers) | non | `src` |

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |
| `pdf-directory` | Dossier des PDF, relatif à la racine du dépôt : toujours `out` |
| `artifact-name` | Nom d'artefact `documents-<dossier>-<commit>`, où chaque `/` du dossier devient `-` et le dossier `.` devient `root` (`documents-docs-<commit>`) |

## Fonctionnement

Une étape, `build.sh`, avec `SOURCE_DIRECTORY`, `SHA` (le commit) et `GITHUB_OUTPUT` passés par `env:` :

1. refuse un dossier qui n'est pas un chemin relatif dans le dépôt, un dossier absent, un dossier sans `.md` et une image sans moteur dans `/opt/doc-engine` ;
2. supprime `.config`, `out` et `.mermaid-cache`, puis lie `.config` au moteur de l'image : le moteur du projet, s'il en versionne une copie, est remplacé, et un PDF d'une exécution précédente n'est jamais pris pour un résultat ;
3. lance `bash .config/compile.sh --src-dir=<dossier>`, dont la sortie est affichée et gardée ;
4. contrôle que chaque `.md` a un PDF non vide dans `out/`, puis lit le journal ;
5. affiche tous les problèmes (une annotation `::error title=doc-build::` chacun) avant d'échouer, pour qu'un document cassé ne cache pas une image absente dans un autre ;
6. écrit les deux sorties si tout est bon.

Ce qui fait échouer ou non, par document :

| Cas | Ce que fait le moteur | Ce que fait l'action |
| ------------------------------ | ------------------------------ | -------------------- |
| commande LaTeX inconnue | pas de PDF | échec, `No PDF for: <document>` |
| schéma Mermaid invalide | PDF avec le code du schéma à la place | échec, `A Mermaid diagram could not be drawn` |
| image absente | PDF avec la description à la place | échec, `Image not found: <image>` |
| symbole absent de la police (emoji) | PDF avec une case vide | avertissement `::warning`, sans échec |

Un code de sortie non nul du moteur fait aussi échouer l'action (`The document engine failed (exit code <n>)`), même si tous les PDF existent.

## Dépendances

Aucune.

## Points d'attention

- Le dossier `.config` du projet est remplacé par un lien vers le moteur de l'image : toute modification locale du moteur dans le projet est ignorée en CI.
- Seuls les `.md` placés directement dans `source-directory` sont compilés, comme le fait le moteur.
- Constaté le 17/12/2026 : sur un poste, un document seul compile en une vingtaine de secondes. Prévoir le délai du job en conséquence.
- Aucune entrée n'accepte de commande ou d'arguments libres.
- L'action écrit dans le dépôt (`.config`, `out`, `.mermaid-cache`) : ces dossiers sont des sorties du moteur, normalement ignorées par git.
