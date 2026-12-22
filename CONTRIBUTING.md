# Contribuer

Toute modification d'un pipeline, d'un workflow ou d'une action suit [MO-001](docs/MO-001_modifier-le-monorepo.md) : branche, run `internal.yml` vert, fiche de doc, catalogue REF-001 et schémas à jour dans la même pull request, revue par les propriétaires de `.github/CODEOWNERS`.

Les règles de structure du dépôt sont décrites dans [REF-002](docs/REF-002_modele-pipelines.md) et vérifiées par `scripts/lint_structure.py`.

Les schémas de `docs/img/` sont générés, jamais retouchés à la main. Leurs scripts et leurs icônes sont dans `.claude/skills/schemas-pipelines/` et se lancent sans Claude : voir [SKILL.md](.claude/skills/schemas-pipelines/SKILL.md).
