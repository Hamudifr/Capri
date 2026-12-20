---
name: capri-mutation-testing
description: "Mutation testing: plant small bugs in a copy, check tests actually catch them, triage survivors, write killing tests. Use when green tests are unproven."
license: MIT-pattern
metadata:
  cluster: operations
  depth: workflow
  version: "2"
---
# capri-mutation-testing
**When:** tests are green but unproven; before claiming a guard/test works; after a PR slice lands. Not for: writing first tests, coverage chasing, visual verdicts (Hamudi).
**Idea:** plant small bugs (mutants); a test that still passes is decoration. Killed = suite noticed. Survived = named blind spot. Coverage proves execution, mutation proves verification.
**Workflow:** 1) scope to diff/changed file only, never whole repo (token/time). 2) baseline tests green first, exact command recorded. 3) run `scripts/mutate.py --file <py> --test-cmd '<cmd with {file}>'` — mutates a temp copy, original never touched. 4) triage survivors: real gap -> write killing test; equivalent mutant -> prove equivalence, never exclude silently; noise -> record reason. 5) re-run: survivor must die. Report mutation score killed/total + survivors by name.
**Gates/evidence:** score + survivor list + killing-test diff; no score = no "tests prove it" claim. Fresh judge for claimed-equivalent mutants.
**Failure modes:** mutating original in place; whole-repo runs burning budget; excluding survivors without approval; adding assertion-free tests to raise count; equivalent-mutant hand-waving.
**Eval fixture:** `def adult(a): return a>=18`, test only `adult(20)` -> mutant `>=`->`>` survives (gap found); add `adult(18)` -> killed. Pass = both outcomes.
**Stop rule:** diff-scoped budget declared in run contract; >30 mutants = sample by risk, report sampled honestly.
**Capri:** MD guidance + deterministic script; enforcement stays code. Fitness unproven until real PR use.
DE triggers: mutationstest, tests beweisen, grüne tests prüfen, mutant überlebt, testqualität.
Provenance: adapted pattern dmoka/skills mutation-testing MIT https://github.com/dmoka/skills + lkc-studio/claude-skill-mutants MIT (diff-scope + survivor triage), own words + own script, installed 2026-12-20. Held: Trail of Bits CC-BY-SA (clean-room only), unlicensed packs.
