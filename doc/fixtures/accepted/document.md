---
titre: Document d'essai
projet_id: REF-000
projet_name: Document d'essai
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
| -------- | ---------- | ------------------------------ | ------------------- |
| 0.1 | 17/12/2026 | Création | Sébastien Delpeuch |

## Objet

Ce document sert à tester l'action `doc/build` : il doit compiler sans avertissement.

# Schéma

```mermaid
flowchart LR
  A[Source] --> B[Moteur]
  B --> C[PDF]
```
