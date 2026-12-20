---
name: capri-run-contract
description: "Persistent run contract: declared goal, token budget, stop rules, evidence gate, effort routing, checkpoint resume for long autonomous runs."
license: own
metadata:
  cluster: operations
  depth: workflow
  version: "2"
---
# capri-run-contract
**When:** any long autonomous run (continue-till-100, speed run, swarm, PR queue) — declare the contract before starting, not after burning budget.
**Contract (all five, before first step):** 1) goal = one-sentence deliverable. 2) budget_tokens = hard ceiling, declared (undeclared fails closed, never unlimited). 3) stop_rules = named honest exits (budget, max_steps, blocker, verdict-needed, gate-fail). 4) evidence_required = artifacts/facts that prove done (tests-pass, pr-merged, verdict). 5) effort by task class: terse/record/audit=low, deepen/research=medium, pr-landing=high, hard=max.
**Workflow:** declare (capri_runtime.run_contract RunContract.declare) -> claim/lease -> steps record actual tokens+evidence only (unknown=None, never invented) -> obey continue/stop decision -> checkpoint atomically, resume only same fingerprint -> complete() only with all evidence; stopped-with-missing-evidence is reported stopped, never done.
**Self-critique loop:** at >=80% budget or step ceiling with evidence missing, warn + narrow scope or stop honestly; two defect-trading iterations = stop and report.
**Failure modes:** padding activity into points; budget declared then ignored; resume with changed goal wearing old progress; completion claimed on waived/not-run checks; effort=max for cheap work (arena/token lesson); contract written in chat only, not checkpointed.
**Eval fixture:** run declares budget 1000, spends 600+400 -> stop:budget; complete() without pr-merged evidence raises; checkpoint/resume same fingerprint restores steps/tokens, different goal refused. Pass = all three, fail = any fake closure.
**Stop rule:** budget/steps/blocker/verdict-needed ends the run with exact remaining inventory; Hamudi decision ends debate, taste never argued.
**Capri:** persistent mode is a harness behavior copy, not Astra weights; metric = unattended completions + tokens/verified-success same class cohort-over-cohort, no improvement claim without it.
DE triggers: laufvertrag, budget festlegen, stoppregel, beweis pflicht, langlauf, autonom weiterarbeiten, checkpoint fortsetzen.
Provenance: own-authored 2026-12-20 for Hamudi (Astra 6.3 behavior-copy plan, workspace/capri-coordination/astra63-plan-2026-12-20/REPORT.md); repo module capri_runtime/run_contract.py + docs/RUN_CONTRACT.md, no copied text.
