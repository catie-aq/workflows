---
titre: Workflow ci-reject
projet_id: REF-014
projet_name: Workflow ci-reject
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
| 0.1 | 09/12/2026 | Création (pilote Zephyr ci-only) | Sébastien Delpeuch |

## Objet

Workflow de la phase `ci`, sans thématique : fait échouer le run avec un message. Un pipeline n'a pas d'étapes ; quand il aiguille sur une entrée (par exemple `kind`), il appelle ce workflow pour refuser une valeur qu'il ne sait pas router. Sans lui, tous les jobs seraient sautés et le run finirait vert sans rien tester.

Fichier : `.github/workflows/ci-reject.yml` · Déclencheur : `workflow_call` · Runner : `sonu-github-arc`

# Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `message` | string | Message d'erreur affiché dans le run | oui | |

# Secrets

| Nom | Description | Requis |
| ------------ | ---------------------------------------- | ----- |

Aucun.

# Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

# Fonctionnement

Job `reject`, sans conteneur ni permission : affiche `message` comme erreur du run, puis échoue.

# Dépendances

Aucune.
