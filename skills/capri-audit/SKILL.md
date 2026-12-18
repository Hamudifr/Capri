---
name: capri-audit
description: Audit the Capri swarm's own reliability from its real memory — routing concentration, verification coverage, class balance, engine concentration, lexicon health, counterfactual capture. Use when checking the swarm's risk, verifying reliability, or before hardening.
version: "1.0.0"
allowed-tools: Bash, Read, Write
license: MIT
---

# Capri Audit

A read-only reliability audit over the swarm's persisted memory.

## When to use
- Before hardening: find the real flags first.
- To report the swarm's reliability honestly.
- After any memory change: re-measure, never assume.

## How
1. Run the audit over the real memory:
   `python3 audit.py --results audit_results.jsonl`
2. Read the report: routing concentration (single-point-of-failure),
   verification coverage (optimal+verified rate), class balance,
   engine concentration, lexicon health, counterfactual capture.
3. The overall level (LOW/MEDIUM/HIGH) is derived from real flags;
   each flag is listed.

## Honesty rules
- The audit is read-only over memory; it never fabricates a clean
  verdict.
- A green audit is evidence about the memory, not proof of production
  reliability.
- Report flagged risks plainly — never smooth them over.
