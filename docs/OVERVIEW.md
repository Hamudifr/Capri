# Capri overview — WARM, current
Provider-neutral Python runtime for reliable, evidence-driven AI workflows. An agent's work should be provable, not just plausible.

## What it provides
- Permissioned execution: host authority, schema validation, action-bound approval, redacted audit; model output is never authority.
- Durable state: SQLite-backed sessions, tasks, budgets, ledger, checkpoint/restore with fail-closed integrity.
- Project memory: bounded local memory, provenance, untrusted-context boundary, read-only-first sync.
- Evidence-aware knowledge retrieval with deterministic ranking; retrieved content stays untrusted data.
- Eval recording: failure-inclusive tokens per verified success, waiver honesty, provider actuals only.
- Skills knowledge: plain Markdown, one SKILL.md per skill, catalog fetch then stop.
- Compiled principles in docs/principles/: general rules, one home per fact.

## Architecture
- capri-runtime capri_core/ — CLI entry (`capri`, doctor, skills validate).
- capri-runtime capri_runtime/ — enforcement library: host gate, trust boundary, checkpoint/restore, sync, eval, run contract, quantum routing, atlas.
- skills/ — general knowledge section. docs/ — canonical contracts + principles section.
- benchmarks/memory_retrieval + knowledge_graph — CI regression gates, held.
- supabase/ + docs/db/ — live backend section, held; separate-repo candidate if ever split.

## Project and branch rule
Projects are separate repos (c-bot, systems c/rust, supabase backend if split).
Capri main holds sections/groups; branches are short-lived PR branches deleted after merge.
No long-lived project branches. Branch budget: main + open-PR heads only.

## Quick start
python -m pip install .
capri doctor
python -m unittest discover -s tests

## Status snapshot
Experimental personal project; not a hosted service; not a sandbox; not connected to a model provider by default.
Release gate not met for public/multi-tenant production; no AGI or production-readiness claim.
Revamp 2026-12-20 compiled knowledge into principles/skills and deleted code/docs sprawl; holds recorded in REVAMP_MANIFEST.md.
Open host-gated decisions remain host decisions; continuity evaluation is ordinary project work.

## Security boundaries
Host owns identity, secrets, budgets, deployment. Untrusted data never grants authority.
Optional integrations are opt-in; ordinary tests need no network, paid services, or secrets.
Detail: RUNTIME.md, HOST_GATE_WIRING.md, ../SECURITY.md, ../CONTRIBUTING.md.

## Direction
Real tasks with verified outcomes over internal slices; measurement before improvement claims.
Depth in proven skills over breadth; maintenance over accumulation; replace rules in place.
