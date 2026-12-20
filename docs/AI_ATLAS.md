# AI Atlas — WARM, current section map
Fetch: AGENTS.md -> docs/README.md (tiered index) -> one section -> stop. This file is the map only; purposes live in docs/README.md.

## Sections
- T1 `AGENTS.md`, `docs/OVERVIEW.md`, `docs/GOLDEN_RULES.md` — start, rules, quality.
- T2 `docs/RUNTIME.md`, `HOST_GATE_WIRING.md`, `RUN_CONTRACT.md`, `EVAL_HARNESS.md`, `QUANTUM_CONTROL.md` — contracts; code in capri-runtime.
- T3 `skills/` (catalog sorted by cluster, one SKILL.md per skill) + `docs/principles/` (18 grouped, index in principles/README.md).
- T4 `supabase/` + `docs/db/` — live backend held here; migrations append-only, two disjoint sets, see docs/README.md.
- T5 `docs/arena/`, `docs/REVAMP_MANIFEST.md` — cold evidence, search only.

## Code pointer
All .py moved 2026-12-20 to https://github.com/Hamudifr/capri-runtime (pinned 83bb8455).
Knowledge proof: knowledge.yml checks out pinned runtime, validates skills, asserts 0 .py here.
