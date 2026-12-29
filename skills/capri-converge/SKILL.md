---
name: capri-converge
license: MIT
description: Iterate hardening until measured convergence. Principle-only skill; canonical detail in docs/principles/. Use when this discipline applies.
---

# Capri Converge — WARM, current principle
Each round audits, hardens the current weakest class, and records the trajectory.
Stop on converged (no flags), stalled (no progress), or budget-exhausted — each verdict named honestly.
Principle: docs/principles/orchestration.md (audit-harden-converge loop).

## Honesty rules
- The verdict reflects the measured final state, not an assumed one.
- A risk that does not converge is reported as not converged.
- Original records stay untouched; rounds accumulate a working snapshot.
