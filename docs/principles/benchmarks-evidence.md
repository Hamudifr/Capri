# Benchmarks Evidence — WARM, current principle
Compiled from knowledge-code during the 2026-12-20 repo revamp; general rule canonical, module specifics in git history.

Benchmarks are evidence, not decoration: frozen sets, honest denominators.
Held-out means untouched; tuning on it voids the claim.
Keep the summary and dataset; delete harness code nobody re-runs.

## Observability and metrics
Measure outcomes with denominators and failure inclusion; a metric without its denominator is decoration.
Log decisions and evidence, not secrets; unavailable actuals stay unavailable, never estimated as actuals.

## Compiled evidence (cold numbers, summary canonical)
Four-language Life benchmark: Rust 9.169ms, C 9.707ms, C++ 10ms, Python 2043.594ms, identical checksum — language gap is real for tight loops, irrelevant for orchestration.
CCEL transfer: 10/11 vs 9/11 vs 1/11; the failure mode was ambiguity handling, not raw capability.
Atlas packet v2: recall .9495, precision .7636, MRR .9773, budget 1.0; held-out15 .8667/.5722/.8667 — flag: regression-gate loss on held-out, do not claim improvement from packet v2 alone.
Pilot40: synthetic 40/40, 79.95 estimated tokens/success — synthetic success is not capability evidence.
Persistence + runtime baselines: compiled from the deleted persistence/runtime benchmark docs; SQLite-backed stores met the parity/exact-output contracts, runtime overhead was dominated by orchestration, not storage — re-measure before quoting a number, baselines are dated observations.
Market intelligence design: lag-aware, normalized, held-out compared (see market-signals.md); no live trading claim.
Labs design: authorized-scope security experiments only, receipts required (see security-labs.md).
Tools design: one-off mesh/visual tools are not runtime; delete harness code nobody re-runs, keep the principle.
CI benchmarks memory_retrieval + knowledge_graph moved to https://github.com/Hamudifr/capri-runtime benchmarks/ (pinned 83bb8455); runtime quality workflow runs them, datasets travel with code.
