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

## 8. Generalization
A lesson is learned only when it transfers: state the principle without the names, dates, or verdict that produced it, then test it mentally on a different domain. If it only fits the original case, it is evidence, not knowledge — keep it cold. Cross-domain transfer is checked, not forced: name where the principle applies and where it stops.

## 9. Calibration
Confidence matches evidence: verified, reported, inferred, and unproven stay separate in every claim and score. Self-assessment is a draft; external evidence or the user's verdict overrides it. When a check disagrees with a prior claim, the claim is corrected in place and the correction is recorded — never defended, never quietly kept.

## 10. Maintenance and demonstrated improvement
Knowledge is maintained, not accumulated: review on use, consolidate duplicates, supersede stale rules, archive what no longer guides action. Improvement is demonstrated, not declared: baseline first, then the same measure after the change (eval, retrieval, verdict, cost per success), with failures counted. Activity — files written, skills added, tokens spent — is never the measure. A change that cannot show a better outcome is labeled unproven or reverted.
