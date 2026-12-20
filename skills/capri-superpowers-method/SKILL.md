---
name: capri-superpowers-method
description: "Spec, plan, subagent-driven TDD and review methodology. Use for substantial coding tasks."
license: MIT
metadata:
  cluster: engineering
  depth: router
  version: "2"
---
# capri-superpowers-method
**When:** substantial coding/feature work where design risk or scope exceeds one sitting; not for one-line fixes.
**Workflow:** 1) Brainstorm in chunks — problem, constraints, 2-3 approaches with tradeoffs; get Hamudi approval on design before code. 2) Written plan: files touched, interfaces, acceptance criteria, test per task. 3) Execute task-by-task (bounded subagents where parallel-safe), TDD red-green per task, review diff between tasks, not only at end. 4) Integrate, run full gates, update docs/ledger.
**Gates/evidence:** exact-head CodeQL + contract CI green, clean vs current main, squash with expected-head guard; skipped trials recorded waived, never verified.
**Anti-patterns:** coding before design on big work; giant unreviewable PR; parallel GitHub writers burning rate budget (one sequential executor).
**Capri:** claim in registry before work, one compact ledger envelope after; token economy via plan-first, hunk/range reads, no whole-ledger fetches.
**Done when:** design approved, plan tasks each closed with test evidence, gates green at exact head.
Provenance: adapted pattern from obra/superpowers, MIT, https://github.com/obra/superpowers. Installed 2026-12-19 from GitHub Trending daily, rewritten for Capri/Hamudi, no copied text.

## Depth 2026-12-20
Failure modes: plan written but tasks too big to review (giant PR returns); TDD skipped under time pressure then claimed; parallel subagents editing same files/GitHub surface; design approval treated as blanket execution approval past a fresh risk notice.
Eval fixture: multi-file feature -> plan with per-task acceptance + test named before code, each task diff reviewed separately; pass = every task closed with test evidence, fail = one unreviewable mega-diff or untested task marked done.
Stop rule: design risk unresolved after 2-3 approaches -> present tradeoffs to Hamudi, do not code; fresh execution-risk notice -> stop, plain go-ahead required.
DE triggers: grosses feature planen, design zuerst, aufgaben zerlegen, tdd workflow, plan schreiben.
