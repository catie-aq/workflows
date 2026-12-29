---
titre: Pipeline doc-artifact-trunk
projet_id: REF-021
projet_name: Pipeline doc-artifact-trunk
confidentiel: Public
revision: 0.3
authors:
  - nom: Sébastien Delpeuch
    email: s.delpeuch@catie.fr
date: Décembre 2026
---

# Contexte

## Historique des versions

| Version | Date | Motif | Auteur |
| -------- | ---------------- | ------------------------------------------- | -------------------- |
| 0.1 | 21/12/2026 | Création | Sébastien Delpeuch |
| 0.2 | 22/12/2026 | PDF gardés 7 jours | Sébastien Delpeuch |
| 0.3 | 29/12/2026 | Appels des actions au commit du workflow, projets en `@v1` | Sébastien Delpeuch |

## Objet

Pipeline du type `artifact-trunk` pour un dépôt dont le produit est un ensemble de documents Markdown compilés en PDF avec le moteur de documents CATIE. À chaque pull request et à chaque push, il lance les hooks pre-commit, compile les documents d'un dossier, et garde les PDF comme artefact du run. Rien n'est publié ailleurs : les PDF se téléchargent depuis la page du run.

Fichier : `.github/workflows/pipeline-doc-artifact-trunk.yml` · Déclencheur : `workflow_call`

# Utilisation

Fichier `.github/workflows/pipeline.yml` du projet :

```yaml
name: pipeline
on:
  pull_request:
  push:
    branches: [main]
  workflow_dispatch:
permissions:
  contents: read
jobs:
  pipeline:
    uses: catie-aq/workflows/.github/workflows/pipeline-doc-artifact-trunk.yml@v1
    with:
      source-directory: src
```

Les documents sont les fichiers `.md` placés directement dans `source-directory`, chacun avec le frontmatter du modèle de documents CATIE. Le pas-à-pas est dans [GU-001](GU-001_adopter-un-pipeline.md), « Compiler des documents ».

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `source-directory` | string | Dossier des fichiers `.md` à compiler, relatif à la racine du dépôt (les fichiers placés directement dedans, pas ses sous-dossiers) | non | `src` |
| `doc-image` | string | Image du moteur de documents, `ghcr.io/catie-aq/doc_latex-template_config` | non | `ghcr.io/catie-aq/doc_latex-template_config:sha-6d56c414fff4d8801cd7eea2d5d89753d4c1e29b` |
| `pre-commit-image-tag` | string | Tag de l'image `ghcr.io/catie-aq/pre-commit_docker` | non | `3.14.1` |

# Secrets

| Nom | Description | Requis |
| ------------ | ---------------------------------------- | ----- |

Aucun. Le pipeline ne transmet aucun secret à ses workflows, et le projet n'a pas de ligne `secrets:` à écrire.

# Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

# Fonctionnement

![Schéma du pipeline doc-artifact-trunk](img/pipeline-doc-artifact-trunk.png)

| Job | Appelle | Quand |
| ------------ | -------------------- | ---------------------------------------- |
| `ci` | [`ci-pre-commit`](REF-007_ci-pre-commit.md) | toujours |
| `delivery` | [`delivery-doc`](REF-022_delivery-doc.md) | après `ci` |

Le pipeline fait la même chose sur tous les événements : il ne lit pas l'événement pour décider de ce qui tourne.

| Événement | Ce qui se passe |
| ------------------------------ | ------------------------------------------------------------ |
| Pull request | pre-commit, puis documents compilés ; les PDF sont gardés dans l'artefact du run |
| Push ou lancement manuel | la même chose |
| Autre événement | la même chose |

Concurrence :

- sur une pull request, un nouveau commit annule le run précédent ;
- ailleurs, les runs sont indépendants : aucun commit n'est sauté, et chacun garde son artefact ;
- le groupe contient `source-directory` : un projet qui appelle le pipeline pour deux dossiers ne s'annule pas lui-même.

# Points d'attention

- Les PDF se téléchargent depuis la page du run, dans la section « Artifacts ». Ils disparaissent après 7 jours.
- Sur une pull request, le `sha` du nom de l'artefact est celui du commit de fusion d'essai que GitHub construit, pas celui du dernier commit de la branche.
- Seuls les `.md` placés directement dans `source-directory` sont compilés, pas ceux de ses sous-dossiers.
- Le nom d'artefact remplace chaque `/` du dossier par `-` : deux appels dans un même run sur `a/b` et `a-b` donnent le même nom, et le second remplace les PDF du premier.
- Le poste d'un développeur utilise le dernier moteur (`.config/`), la CI celui de l'image `doc-image`. Un document peut compiler sur le poste et échouer en CI, ou l'inverse, tant que les deux ne sont pas au même commit.
- Un document dont le PDF est absent, un schéma Mermaid qui ne se dessine pas ou une image introuvable font échouer le run ; un symbole absent de la police est seulement signalé (voir [`doc/build`](../doc/build/README.md)).
