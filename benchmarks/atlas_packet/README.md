# Atlas packet benchmark

Labelled regression gate for the Repo Atlas context packet
(`capri_runtime/repo_atlas.py`): 20 labelled task queries plus one
no-match query, scored for recall, precision, MRR, and budget compliance
at the dataset budget. Token costs are chars/4 estimates, never provider
actuals.

Run: `python -m benchmarks.atlas_packet.run` (add `--json` for detail).
The gate also runs in CI via `tests/test_atlas_packet_benchmark.py`
(repository-contract unittest discovery; no workflow edit needed).

Honesty rules: an oversized file is truncated and charged at most the
remaining budget; a no-match packet reports `savings_ratio: null`, never
a near-total saving for returning nothing; `repo_atlas verify` fails on
missing route files and on `docs/atlas.json` / `docs/AI_ATLAS.md` drift.

Baseline: recorded in `dataset.json` (`baseline`) with threshold floors
in `thresholds`. Thresholds are floors from the recorded baseline and
must not be lowered to make a regression pass; improve routing instead,
then record a new baseline with its date and main SHA.
