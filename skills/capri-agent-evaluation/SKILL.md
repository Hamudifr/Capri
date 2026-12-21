---
name: capri-agent-evaluation
description: "Evaluate agents/skills with labelled tasks, recall/precision, tokens per successful task and regression gates. Use before claiming improvement."
---
# Capri Agent Evaluation
- Labelled fixtures with ground truth; held-out set never used for tuning.
- Metrics: success, recall/precision/MRR for retrieval, budget compliance, tokens+cost per successful task, latency.
- Judge outside surface: deterministic checks first, model judge only with rubric + spot audit.
- No invented actuals: unavailable = null, denominators stated, waivers labelled waived.
- Regression gate in CI; thresholds never lowered to pass.
Provenance: adapted pattern from seb1n/awesome-ai-agent-skills agent-evaluation, MIT, https://github.com/seb1n/awesome-ai-agent-skills. Installed , rewritten.

## Full workflow
1. Define claim first (faster/cheaper/better recall) and baseline; no claim without comparator.
2. Labelled fixtures with ground truth, held-out set never used for tuning; label before running; state n and labelling source.
3. Metrics: success, recall/precision/MRR@k, budget compliance, tokens+cost per successful task, latency; denominators explicit, unavailable=null never invented.
4. Deterministic checks first; model judge only with rubric, blinded where possible, spot-audited; judge outside the surface being judged.
5. Run baseline and candidate same budget/inputs; report worse results plainly; thresholds never lowered to pass.
6. Regression gate in CI with fixture version; longitudinal journal actuals only from real runs (EvalRecorder), fixture proves pipeline not improvement.
7. Report: table, causes of misses, fix candidates, what remains unproven.
Example: quantum routing benchmark recall 0.700 vs flat 0.850 — reported worse, not tuned away.

## Reliability gates
pass^k: all k trials succeed (k=3 default gates), single-run success overstates. End-state grading: final repo/ledger/Notion state hashed/checked, not transcript. Every fix FAIL_TO_PASS + PASS_TO_PASS (no regression). Fixture schema: id, claim, input, ground truth, scorer (deterministic first), budget tokens/time/cost, held-out flag, labelling source. Routing metrics precision@1 + confusion pairs. Small-n caveat stated; judge calibrated spot-audit.

## Trace→eval + behavioral micro-checks (ingest 2026-12-20)
Real traces are eval ore: on correction/failed run, extract failure class, write one fixture (input, ground truth, deterministic scorer, budget) labelled from the real case, fix owning layer, re-run FAIL_TO_PASS+PASS_TO_PASS. Fix without fixture = anecdote. Pair macro benchmarks with fast assertions on intermediate actions (tool called, file touched, gate respected); multi-turn behavior via plan+persona simulated user, rigid scripts only for deterministic paths.
Eval fixture: {query:"failed same way twice, prompt tweaked", expect:fixture from trace} · {query:"score dropped, rerun whole suite", expect:micro-checks first}

## Arena lessons (Genesis 2026-12-20, measured)
- Fair ablation: same model/prompt/tasks/conditions/budget both arms or verdict void. Optimize successful completion per token, not mechanism frequency (activation, tool calls).
- Ceiling rule: if baseline and candidate both max the cases, verdict is inconclusive, never promote; refresh/held-out harder cases or change method. Simulated cases presented as a test do not reproduce real momentum/context load (G-004: clean 16/16 and messy 12/12 both arms).
- When simulation cannot discriminate, measure prospectively on real events: freeze criteria first, capture taken+avoided, estimated != actual, unknowns null, decision rules declared before data.
- Drift re-benchmark at sunset review creates a verdict only, never automatic promote/delete/rollback. Shadow/canary for live integrations never bypasses permissions.
- Every Arena verdict logs fitness for skills used, with Hamudi verdicts recorded when given; self-graded success without verdict is weaker evidence and labelled so.

## Scored predictions + blind verification
Before a consequential change or arena, pre-register predicted outcome, top failure modes, and confidence; score calibration at verdict — unscored predictions are theatre. Author never verifies own artifact: verifier gets spec + artifact, not author's reasoning; deterministic checks outrank a second model opinion (same-model agents share blind spots; independence comes from method, not headcount). Irreversible/high-cost decisions need an adversarial pass producing a reproduced counterexample or explicit no-finding; commentary alone does not pass.
