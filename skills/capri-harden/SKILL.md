---
name: capri-harden
description: Harden the Capri swarm against its own audit flags — re-solve unverified runs through the real engines and strengthen the weakest-link class, then re-measure the deltas honestly. Use when an audit flags sub-90% optimal coverage or a fragile class dependency.
version: "1.0.0"
allowed-tools: Bash, Read, Write
license: MIT
---

# Capri Harden

Act on the audit's exact flags with real hardening actions.

## When to use
- The audit flags "sub-90% optimal coverage".
- The audit flags "fragile class dependency".

## How
1. Run the audit first (see capri-audit) — hardening acts only on
   real flags.
2. Run one hardening round:
   `python3 hardening.py --results hardening_results.jsonl`
   - Verification hardening: every run that is not optimal+verified
     is RE-SOLVED through the class's real engine; the hardened run
     supersedes its baseline in the hardened snapshot (baseline
     values preserved on the entry).
   - Class-dependency hardening: the weakest-link class gets real
     solves + an evidence-backed lexicon signal.
3. Read the honest delta: flags cleared, flags persisted, levels
   that moved.

## Honesty rules
- A re-solve that errors or exceeds the time budget keeps its
  baseline; the risk persists, reported.
- The original memory is never mutated — hardening produces a
  separate hardened snapshot.
