---
name: capri-agent-evaluation
description: "Evaluate agents/skills with labelled tasks, recall/precision, tokens per successful task and regression gates. Use before claiming improvement."
license: MIT
metadata:
  cluster: agent
  depth: workflow
  version: "2"
---
# Capri Agent Evaluation
- Labelled fixtures with ground truth; held-out set never used for tuning.
- Metrics: success, recall/precision/MRR for retrieval, budget compliance, tokens+cost per successful task, latency.
- Judge outside surface: deterministic checks first, model judge only with rubric + spot audit.
- No invented actuals: unavailable = null, denominators stated, waivers labelled waived.
- Regression gate in CI; thresholds never lowered to pass.
Provenance: adapted pattern from seb1n/awesome-ai-agent-skills agent-evaluation, MIT, https://github.com/seb1n/awesome-ai-agent-skills. Installed 2026-12-19, rewritten.

## Full workflow
1. Define claim first (faster/cheaper/better recall) and baseline; no claim without comparator.
2. Labelled fixtures with ground truth, held-out set never used for tuning; label before running; state n and labelling source.
3. Metrics: success, recall/precision/MRR@k, budget compliance, tokens+cost per successful task, latency; denominators explicit, unavailable=null never invented.
4. Deterministic checks first; model judge only with rubric, blinded where possible, spot-audited; judge outside the surface being judged.
5. Run baseline and candidate same budget/inputs; report worse results plainly; thresholds never lowered to pass.
6. Regression gate in CI with fixture version; longitudinal journal actuals only from real runs (EvalRecorder), fixture proves pipeline not improvement.
7. Report: table, causes of misses, fix candidates, what remains unproven.
Example: quantum routing benchmark 2026-12-19 recall 0.700 vs flat 0.850 — reported worse, not tuned away.

## Reliability gates (2026-12-19, tau-bench/SWE-bench-Live patterns MIT adapted)
pass^k: all k trials succeed (k=3 default gates), single-run success overstates. End-state grading: final repo/ledger/Notion state hashed/checked, not transcript. Every fix FAIL_TO_PASS + PASS_TO_PASS (no regression). Fixture schema: id, claim, input, ground truth, scorer (deterministic first), budget tokens/time/cost, held-out flag, labelling source. Routing metrics precision@1 + confusion pairs. Small-n caveat stated; judge calibrated spot-audit.
