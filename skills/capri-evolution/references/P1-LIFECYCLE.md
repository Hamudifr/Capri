# P1 lifecycle — bounded edits, bi-temporal claims, fitness (2026-12-19)
Tool: scripts/evolution_tools.py, tests tests/test_evolution_tools.py (5 tests).
## Bounded-edit skill lifecycle
Proposal = one skill, <=2000 diff chars, <=3 files, baseline+candidate metrics, held-out pass, zero PASS_TO_PASS regressions, no primary-metric regression. Decision promote/hold with reasons; hold = split or gather evidence, never force. Nightly/autonomous proposals never auto-merge into canonical skills without gate evidence. Rollback = restore prior version (kept retrievable), record verdict.
## Bi-temporal claims
Claim fields: id, text, source, valid_at (world), known_at (learned), invalid_at, superseded_by, evidence label. Supersede invalidates old, preserves row, appends new. Query active_at(when) answers what was true then; known_at answers what we knew then — never conflate. Volatile state (main SHA, PR counts, claims, quotas) always claims, never timeless facts.
## Fitness tracking
Per skill uses/successes/failures/tokens/verdicts. Rank by Wilson lower bound (small samples stay unproven <3 uses), tokens/success only when successes>0 (None otherwise, never invented). Tiers unproven/proven/mixed/revise-or-retire. Fitness informs routing preference, never overrides topic fit or Hamudi taste.
Seed honesty: only verdict-backed uses recorded; absence = unproven, not failure.
