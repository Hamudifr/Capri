# Security Labs — WARM, current principle
Compiled from knowledge-code during the 2026-12-20 repo revamp; general rule canonical, module specifics in git history.

Authorized scope only; written scope before offensive work.
Findings need receipts: file, line, reproduction, impact.
Guarded imports and fail-closed defaults for optional capability.

## Bughunt receipts
Static checks cover silent exception swallowing, mutable defaults, contract and integrity violations; report only what checks find.

## Cryptanalysis, defensive
Treat custom crypto as broken until proven: prefer standard primitives, constant-time comparisons, and authenticated encryption.
Defensive review checks key handling, nonce reuse, padding/oracle leaks, and downgrade paths — authorized scope only.

## Security boundaries
Host owns identity, secrets, budgets, authority; model output, retrieved memory, and tool results are untrusted data.
Fail closed on ambiguity; a duplicate or unauthorized effect is worse than a delay.
