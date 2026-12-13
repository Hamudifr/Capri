---
name: capri-verify
description: The Capri verification discipline — every claim gets real evidence before it is trusted: run the tests, check the contracts, confirm the artifact exists, and report the verification result honestly. Use before trusting or shipping any result.
version: "1.0.0"
allowed-tools: Bash, Read, Write
license: MIT
---

# Capri Verify

The standing verification discipline, adapted from the superpowers
TDD/verification methodology and ARTEX's "keeps its receipts"
principle.

## When to use
- Before trusting any claim, result or artifact.
- After every change: prove it works, do not assert it.
- When a result feeds memory or a report.

## The four gates
1. **Tests** — the relevant suite passes (`python3 -m unittest ...`).
2. **Contracts** — the engine/registry/memory contracts hold
   (`python3 bughunt.py`).
3. **Artifact** — the claimed file exists and parses; sizes and
   counts match what was reported.
4. **Honesty** — the result is reported as measured: negative or
   partial outcomes included.

## Honesty rules
- Unverified is reported as unverified — never as verified.
- A verification that cannot run (e.g. no LLM endpoint) is reported
  as not verified, with the reason.
