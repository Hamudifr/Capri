# Skill knowledge standard — general .md only

Knowledge is general reasoning, not incident notes. A skill teaches how to think about a topic anywhere: when it applies, principles, workflow, failure signs, evidence check, stop rule. Specific people, characters, projects, dates, and one-off verdicts do NOT belong in a skill; they live in memory/ledger as cold evidence. What transfers is the lesson: "reference first, one defect, verify by eye" — not which character failed.

## Form (AI-readable, no code in knowledge)
- One SKILL.md per skill, plain markdown. Frontmatter is only name + description (what + when + exclusion) — the discovery label.
- skill.yaml is only the host door label (name/title/description/category); never read it as knowledge, never put knowledge in it.
- No scripts, JSON, or YAML config inside skill folders. Deterministic checkers live in ~/workspace/tools/skill-checks/, machine data in ~/workspace/tools/skill-data/. Knowledge says what to check and why; tools only measure.
- References are .md only, general, loaded on demand.

## Updating (never stuck on old information)
- New lesson replaces the old rule in place; do not append chronology. Superseded specifics move to cold evidence with a pointer, or are dropped when the general rule covers them.
- Every rule must be checkable: failure mode + eval fixture + stop rule. Unproven depth is labeled unproven until real use.
- Provenance one line: adapted source + license, or own-authored. License-gated, own words, never bulk copy.

## Proof
Checker: ~/workspace/tools/skill-checks/capri-skill-creator/validate_skills.py — frontmatter name+description only, description sync, provenance, size, cross-refs, catalog sync. Catalog generated, never hand-edited.
