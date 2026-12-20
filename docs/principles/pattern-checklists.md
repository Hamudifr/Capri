# Pattern Checklists — WARM, current principle
Compiled from knowledge-code during the 2026-12-20 repo revamp; general rule canonical, module specifics in git history.

A pattern review is a checklist, not code: failure mode, gate, evidence.
Name the defect class generally; incident specifics stay cold.
Checkable corrections become structure or a checker, not prose.

## Bughunt receipts
Every finding binds file, line, evidence, severity, suggested fix; a clean hunt proves only that run.

## Error handling
Classify errors (validation, transient, permanent, permission) before reacting; retry only transient idempotent failures, fail closed on permission/ambiguity, and surface the root cause with the fix.
Never swallow exceptions silently; a caught error becomes a named state or a receipt.
