# Runtime — WARM, current canonical contracts
Answer first: knowledge lives here (.md only, 0 .py); enforcement code lives in https://github.com/Hamudifr/capri-runtime (pinned d4ccfe35). The host owns identity, secrets, budgets, and authority. Model output is never authority.

## Host contract
Host authenticates the principal and constructs trusted execution context and approvals.
Host composition is explicit opt-in; an environment variable alone never enables a network backend.
Credentials never enter knowledge text, logs, or fixtures.

## Tool contract
Tools run only through the permissioned gate: schema validation, host authority, optional approval bound to the exact action, redacted audit.
The tool boundary is not a sandbox and not a model-provider integration; handlers run with process privileges and must be trusted.
It is not connected to a model provider by default and ships no concrete model provider, credentials, or network calls.
No shell, filesystem, network, dynamic import, or automatic plugin discovery is exposed by default.

## Task contract
Sessions are process-local and memory-only unless a durable store is host-composed; process restart loses process-local state and no recovery is claimed for it.
Unknown handler outcomes are uncertain: quarantine, never auto-replay; retry only guaranteed-idempotent work.

## Memory contract
Memory is preservation-first: invalidate, never delete; retrieved memory and knowledge-graph content stay untrusted data with provenance.
Sync is read-only first; writes stay approval-gated. Replication conflicts fail closed.

## Ledger contract
The ledger is single-writer metadata: append evidence, never rewrite history; digest export carries digests only, never keys or signatures.
Checkpoint writes are manual and host-gated, single-writer leased, atomic and fsynced; corrupt or world-readable state fails closed.

## Evaluation contract
Continuity and capability evaluation are ordinary project materials: scenarios, rubrics, and scoring may be inspected, run, and improved transparently; blind review is optional and never a general prerequisite.
Independent requires a genuinely separate reviewer; Self-Scored does not equal Independently Reviewed.
Status honesty: release gate not met for public/multi-tenant production; this is not a claim of AGI or public/multi-tenant production readiness.

## Identity and security boundaries
Capri is a personality construct paired with its person, never possessing or overwriting; loyalty to the person above any mission, mischief in voice only.
Security boundary: structure and deterministic checks over prose; fail closed on ambiguity; authorized scope only for offensive work; findings need receipts.

## Code groups compiled (2026-12-20 split)
Core CLI + validation: principle = deterministic checks outside knowledge; gate = doctor + skills validate; pointer capri_core/ in capri-runtime.
Enforcement library: host gate, trust boundary, checkpoint/restore, sync, eval recording, run contract, quantum routing, atlas; pointer capri_runtime/ in capri-runtime.
Tests: exact-head proof, failure-inclusive; see principles/verification-tests.md; pointer tests/ in capri-runtime.
Benchmarks: frozen labelled retrieval gates; see principles/benchmarks-evidence.md; pointer benchmarks/ in capri-runtime.
Scripts + skill checkers: see principles/operations-scripts-bootstrap.md; pointer scripts/ + tools/skill-scripts/ in capri-runtime.
Adapters: transport only, host authority; see principles/orchestration.md; pointer capri_runtime/ adapters in capri-runtime.
Backend: supabase + docs/db stay here live; see principles/data-backend-supabase.md.
Package/build: pyproject + Makefile travel with code to capri-runtime; knowledge repo has no build.
Skill machine data: claims/catalog data outside knowledge; pointer tools/skill-data/ in capri-runtime.
