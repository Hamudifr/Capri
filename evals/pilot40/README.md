# Pilot-40 eval fixtures (v1, 2026-12-19)

40 synthetic tasks, 8 per category — exact retrieval, temporal,
contradiction, execution-recovery, continuity — split dev (20) /
held-out (20), 4+4 per category. Versioned in `fixtures.json`
(`pilot40-v1`); bump the version on any fixture change, never edit
held-out expectations to make a run pass.

Runner: `python3 evals/pilot40/run_pilot.py [--split dev|held_out|all]`
— deterministic, offline, executes against real components (memory
store, composite bridge, replication planner, research-evidence store,
eval harness reliability + failure-inclusive cost accounting).

Honesty limits: synthetic pilot for harness/component regression, not a
capability benchmark and not evidence of improvement. Token figures are
estimates of fixture size; no provider is called, actuals stay `None`.
First run 2026-12-19: 40/40 (dev 20/20, held-out 20/20),
79.95 estimated tokens/verified success overall.
