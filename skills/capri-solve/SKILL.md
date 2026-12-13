---
name: capri-solve
description: Run the Capri swarm's real problem solvers across the six classes (clique, coloring, sat, tsp, setcover, knapsack) with real routing, verification and invention. Use when a goal needs an exact solve, a class needs to be solved, or the swarm should route and solve a problem.
version: "1.0.0"
allowed-tools: Bash, Read, Write
license: MIT
---

# Capri Solve

Route a goal to the correct problem class and solve it for real through
the swarm harness.

## When to use
- A user goal names a problem class or an instance size (e.g. "solve
  max-clique n=24", "minimum graph coloring n=40").
- The swarm should solve, verify and record a run.

## How
1. Classify the goal with the harness router (semantic brain, with a
   real LLM when configured):
   `python3 swarm_harness.py --goal "<goal>"`
2. The solver runs the class's exact engine, the validator verifies,
   the inventor composes bounds, and the run is persisted to
   `skill_usage_ledger.jsonl`.
3. Inspect the result: `solve.optimal`, `validate.match`,
   `invent.improvement_pct`.

## Honesty rules
- Report the solve's real optimal flag and verification result.
- If no LLM endpoint is configured, the router says so honestly.
- Never relabel a non-optimal solve as optimal.
