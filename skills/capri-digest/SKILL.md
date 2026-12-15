---
name: capri-digest
description: Digest the Capri swarm's own memory over the last N days — solves, class activity, risk trajectory, learnings and artifacts — into one structured rollup. Use when the swarm needs a periodic memory review or a "what happened recently" summary.
version: "1.0.0"
allowed-tools: Bash, Read, Write
license: MIT
---

# Capri Digest

A memory rollup over the swarm's own persisted history, adapted from
the last30days pattern: one structured digest of the recent past.

## When to use
- Periodic memory review (default: last 30 days).
- "What did the swarm do recently?" — real numbers, not recall.
- Before planning next work: ground in the actual record.

## How
1. Run the digest:
   `python3 digest.py --days 30 --results digest_results.jsonl`
2. The digest reads the real memory: skill_usage_ledger.jsonl,
   evolving_lexicon.jsonl, audit_results.jsonl, hardening_results.jsonl,
   convergence_results.jsonl, transfer_results.jsonl,
   curriculum_results.jsonl.
3. Read the sections: per-day activity, per-class solves, risk
   trajectory (audit levels over time), learnings (lexicon signals
   adopted), artifacts produced.

## Honesty rules
- Every number comes from the persisted record; nothing is recalled
  or invented.
- Days with no activity are shown as quiet, not filled in.
