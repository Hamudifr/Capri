# Docs index — WARM, current, sorted by tier
Fetch: AGENTS.md -> this index -> one canonical doc/section -> stop. Search before fetch. One home per fact; other files point, never restate.
Precedence: AGENTS.md (operational rules) > GOLDEN_RULES.md (quality) > canonical contracts > principles (detail) > cold evidence.

## T1 Start / rules
- [../AGENTS.md](../AGENTS.md) — agent start, rules, holds, verify
- [OVERVIEW.md](OVERVIEW.md) — what Capri is, architecture, status snapshot
- [GOLDEN_RULES.md](GOLDEN_RULES.md) — quality before implementation
- [AI_ATLAS.md](AI_ATLAS.md) — section map + code pointer

## T2 Runtime / eval contracts (code in capri-runtime)
- [RUNTIME.md](RUNTIME.md) — host/tool/task/memory/ledger/eval contracts + compiled code groups
- [HOST_GATE_WIRING.md](HOST_GATE_WIRING.md) — host gate, supervisor/worker, checkpoint/restore
- [RUN_CONTRACT.md](RUN_CONTRACT.md) — declare goal/budget/stop/evidence, checkpoint-resume
- [EVAL_HARNESS.md](EVAL_HARNESS.md) — measurement, budgets, provider usage, pass^k
- [QUANTUM_CONTROL.md](QUANTUM_CONTROL.md) — routing/control design, honest tiers
- [PYTHON_SUPPORT_POLICY.md](PYTHON_SUPPORT_POLICY.md) — runtime Python version policy

## T3 Principles / skills
- [principles/README.md](principles/README.md) — 18 compiled general principles, grouped index
- [../skills/CATALOG.md](../skills/CATALOG.md) — skills index, sorted by cluster
- [../skills/SPEC.md](../skills/SPEC.md) — skill standard + fast-fetch text form

## T4 Live backend (held, do not delete unverified)
- [FREE_PLAN_OPTIMIZATION.md](FREE_PLAN_OPTIMIZATION.md) — Supabase live keep-alive; Vercel part historical, site paused
- `supabase/` — CLI tree: config, functions (keepalive/ping), migrations (append-only, canonical)
- `docs/db/migrations/` — earlier migration set (2026-11-27), disjoint from supabase/migrations (2026-11-28); both kept, neither deleted without live-project verification

## T5 Cold evidence / archive (search only, never active guidance)
- [arena/README.md](arena/README.md) — compressed branch manifest; arena ended
- [REVAMP_MANIFEST.md](REVAMP_MANIFEST.md) — revamp/split decisions, complete

## Repo plumbing (path-coupled, index don't move)
| Path | Purpose |
|---|---|
| `.github/workflows/knowledge.yml` | 0-.py assert + skills validate via pinned capri-runtime |
| `.github/workflows/keep-alive.yml` | live Supabase probe via pinned runtime helper |
| `.github/workflows/discord-relay.yml` | secret stays here, pinned runtime helper |
| `.github/workflows/codeql.yml` | JS/TS analysis |
| `.github/workflows/workflow-lint.yml` | workflow lint |
| `.editorconfig`, `.gitignore` | root config by name |
