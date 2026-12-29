---
titre: Livraison de documents PDF
projet_id: REF-022
projet_name: Livraison de documents PDF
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

Workflow de la phase `delivery`, sans thématique : compile en PDF les documents Markdown d'un dossier du dépôt appelant avec le moteur de documents CATIE, et garde les PDF comme artefact du run. Il n'est pas appelé directement par les projets, mais par `pipeline-doc-artifact-trunk`.

Fichier : `.github/workflows/delivery-doc.yml` · Déclencheur : `workflow_call` · Runner : `sonu-github-arc`

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `source-directory` | string | Dossier des fichiers `.md` à compiler, relatif à la racine du dépôt (les fichiers placés directement dedans, pas ses sous-dossiers) | non | `src` |
| `doc-image` | string | Image du moteur de documents, `ghcr.io/catie-aq/doc_latex-template_config` | non | `ghcr.io/catie-aq/doc_latex-template_config:sha-6d56c414fff4d8801cd7eea2d5d89753d4c1e29b` |

# Secrets

| Nom | Description | Requis |
| ------------ | ---------------------------------------- | ----- |

Aucun.

# Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |
| `artifact` | Nom de l'artefact des PDF, `documents-<dossier>-<commit>` |

# Fonctionnement

Job `documents` (runner `sonu-github-arc`, délai de 30 minutes, conteneur `doc-image`, permission `contents: read`) :

1. `actions/checkout@v4`, sans laisser le jeton dans `.git/config` ;
2. [`doc/build`](../doc/build/README.md) compile les documents et refuse ceux qui sortent cassés ;
3. `actions/upload-artifact@v4` garde les PDF de `out/` sous le nom donné par l'action, remplace l'artefact d'un run relancé et échoue s'il n'y a aucun PDF. L'artefact est conservé 7 jours, car le stockage est partagé par toute l'organisation.

# Dépendances

- `$/doc/build`.
- `actions/checkout@v4` et `actions/upload-artifact@v4`.

# Points d'attention

- Le job tourne dans l'image du moteur : la version du moteur est celle de l'image `doc-image`, pas celle du `.config` du projet, qui est remplacé.
- Les PDF ne sont publiés nulle part : ils se téléchargent depuis la page du run, pendant 7 jours. Au-delà, relancer le run.
- Sur une pull request, le `sha` du nom de l'artefact est celui du commit de fusion d'essai.
- Seuls les `.md` placés directement dans `source-directory` sont compilés.
- Le jeton du checkout n'est pas conservé, mais le moteur exécute LaTeX sur les documents du projet : un document se relit comme le reste du code.
