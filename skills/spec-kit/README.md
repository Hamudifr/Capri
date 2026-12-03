# Spec Kit — Source Preservation

Verbatim source preserved from [github/spec-kit](https://github.com/github/spec-kit)
(MIT License, Copyright GitHub, Inc.), the specification-driven development (SDD)
toolkit.

## What is preserved

- `SDD-METHODOLOGY.md` — the core `spec-driven.md` methodology document: the
  power inversion (specs as source of truth), the SDD workflow, core principles,
  the three commands (`specify`/`plan`/`tasks`), template-driven quality
  mechanisms, and the constitutional foundation.
- `CONSTITUTION.md` — the concrete Spec Kit constitution (the nine-article
  architectural discipline: Library-First, CLI Mandate, Test-First, Simplicity,
  Anti-Abstraction, Integration-First, plus project-defined articles).
- `templates/` — the five core templates that operationalize the methodology:
  `spec-template.md`, `plan-template.md`, `tasks-template.md`,
  `constitution-template.md`, `checklist-template.md`.

## What is NOT reproduced

The `specify-cli` Python engine (`src/specify_cli/`, ~300k LOC) — the CLI
scaffolding, file helpers, and install machinery. The reusable substance is the
**methodology and template disciplines**, which are adapted into the Capri
pattern module `capri_runtime/spec_kit_patterns.py` (S757). The engine is
external to the adaptation.

## License

MIT — see the upstream [github/spec-kit](https://github.com/github/spec-kit)
repository. This preservation is for attribution and reference; the adapted
pattern module is Capri's own deterministic distillation.
