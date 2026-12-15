---
name: capri-converge
description: Run Capri's recurrent self-hardening loop — iterate hardening rounds against the current weakest class until the risk converges, stalls, or the budget runs out, with the full per-round trajectory persisted. Use when a risk flag persists after a single hardening round.
version: "1.0.0"
allowed-tools: Bash, Read, Write
license: MIT
---

# Capri Converge

A recurring self-hardening process with a convergence criterion.

## When to use
- A flag persists after one hardening round (the weakest link shifted
  to the next weak class).
- The swarm should iterate until the risk clears or honestly stops.

## How
1. Run the loop:
   `python3 convergence.py --results convergence_results.jsonl`
2. Each round: audit the working memory, harden the CURRENT weakest
   class with real solves, record the round. Round 1 also re-verifies
   every unverified run.
3. Read the verdict and trajectory:
   - converged — final audit reports no flags
   - stalled — a round made no progress (stops early)
   - budget-exhausted — rounds ran out with flags remaining

## Honesty rules
- The verdict reflects the MEASURED final state, not an assumed one.
- A risk that does not converge is reported as not converged.
- The original memory stays untouched; the loop accumulates a working
  snapshot (convergence_ledger.jsonl / convergence_lexicon.jsonl).
