# Capri — Architecture Recon (verified 2026-11-29)

A reverse-engineered map of the Capri repository and its execution environment,
captured by inspection. Complements `docs/ENVIRONMENT.md` (sandbox profile).

## Execution environment (summary)

e2b microVM sandbox: Debian 12 bookworm, kernel 6.1.158, x86_64, 2 CPU / 3.8 GiB
/ 21 GiB. Live runtime is **Python 3.11.2** (repo target/CI policy is 3.15).
Egress is allow-listed outside the guest (GitHub/npm/PyPI only). See
`docs/ENVIRONMENT.md` for the full verified profile.

## Two-layer product design

Capri is a dependency-free (stdlib-only) Python package split into two layers:

### `capri_core/` — foundation / contracts (12 modules)

The installable core: provider-neutral contracts, validation, and the
read-only health/doctor tooling.

- `models.py` — core domain models
- `ledger.py` — hash-chained provenance ledger
- `capability.py` — capability registry + `sqlite_json_capability()` (the
  SQLite 3.41+ JSON CHECK-constraint probe the Doctor runs)
- `strategy.py` / `strategy_promotion.py` — strategy model + promotion
- `learning.py` — learning engine
- `validation.py` — shared validation (e.g. `contains_surrogate`)
- `health.py` — dependency-aware component health model (8 components)
- `action_capsule.py` — proof-carrying action capsules
- `skill_validation.py` — skill contract validation
- `__main__.py` — CLI: `doctor` (7 read-only checks) + `skill-validation`

### `capri_runtime/` — agent runtime (70 modules)

The capability surface. Key clusters:

- **Orchestration / tasks**: `agent_pipeline`, `orchestration`, `tasks`,
  `goal_planner`, `goal_coordinator`, `goals`, `goal_reports`
- **Workers / swarm**: `worker_registry`, `worker_protocol`, `swarm`,
  `swarm_learning`, `swarm_eval`, `supervisor_lock`, `sqlite_worker_registry`
- **Memory**: `memory`, `memory_retrieval`, `notion_memory`, `notion_rest`
- **Graph / facts**: `knowledge_graph`, `graph_query`, `graph_context`,
  `fact_extraction`, `fact_consolidation`, `notion_knowledge_graph`
- **Proof / audit**: `proof`, `provenance`, `audit_report`, `audit_checkpoints`,
  `execution_evidence`, `security_store`
- **Authorization**: `authz_matrix`, `auth_review`, `tool_bridge`, `tools`
- **Market research** (composed from `research/market_intelligence`):
  `forecasting`, `model_evaluation`, `positioning_analysis`,
  `event_transmission`, `source_adapters`
- **Robustness / ops**: `adversarial_stress`, `capability_regression`,
  `retry_policy`, `fuzzy_match`, `redaction`, `backup_restore`,
  `capability_registry`, `idempotency`, `atomic_publish`, `pagination`
- **Hosting / integration**: `host`, `host_runtime`, `service`, `runtime`,
  `provider_usage_store`, `openai_responses`, `domain_events`

## Research stacks (`research/`)

Two independent research subsystems:

### `capri_intelligence/` (22 modules)

AI/reasoning research: `attribution`, `audit`, `calibration`, `claims`,
`council`, `ensemble`, `identity`, `improver`, `knowledge_refinery`,
`knowledge_sync`, `memory`, `planning`, `policy`, `reasoning`, `runner`,
`selfcorrect`, `simulation`, `skills`, `state`, `workflows`, `core`.

### `market_intelligence/` (9 modules)

Market data & event research:

- `core.py` — `MarketEvent` (point-in-time report_at/published_at/available_at
  clocks), `Surprise`, `compute_surprise`, `events_as_of`, `expected_return`,
  `abnormal_return`, `simple_return`
- `event_windows.py` — event-study windows, OLS market model, CAR
- `news_signals.py` — event categorization
- `forecasting.py`, `prices.py`, `datasets.py`, `knowledge.py`,
  `reporting.py`, `storage.py`

This is the stack that S20 (model evaluation), S21 (positioning) and S22
(event transmission) compose on.

## Integrations (`integrations/`)

- `capri_connectors/` — `CapriConnectorHub` + adapters: `base`, `discord`,
  `linear`, `sheets`, `supabase`, `vercel`, `service`, `hub`. Maps to the
  connected-app surface (Notion, Linear, Supabase, Vercel, Google Sheets,
  Discord).
- `capri_discord_bot/` — `bot`, `commands`, `ai`.

## Hybrid-language strategy

Python is the installable product; C and Rust are reference / parity
implementations:

- `c/` — `capri_core.c`, `capri_session_host.c`, `capri_session_store.c`,
  `ccel.c` + headers and 5 C test files. `make parity` enforces an exact
  C session-store parity contract (4-line stdout).
- `rust/ccel-core/` — Rust reference (`lib.rs`, benches, examples),
  `rust-toolchain.toml` pins stable + clippy + rustfmt.

The shared concept is **CCEL** — **Causal Compression and Experiment Loop**, a
research-only, non-LLM cognitive component (see `docs/CCEL_RESEARCH_PROTOTYPE.md`).
It learns a bounded family of grid-transformation programs from examples,
predicts unseen inputs, and selects an informative supplied probe; it preserves
ambiguity among equally shallow (minimum-depth) consistent programs. The
canonical CCEL computational core is the **Rust** implementation
(`rust/ccel-core` — a bounded program-synthesis DSL over 30×30 integer grids,
integrated via PR #143); Python is for Capri orchestration/integration, not the
canonical CCEL engine. **C** (`c/ccel.c`) is a parity reference, and
`benchmarks/ccel-transfer/` is a held-out transfer pilot. (An earlier version
of this doc mislabeled CCEL as "claim-carrying execution ledger" — corrected.)

## Supabase / skills / CI

- `supabase/functions/` — `capri-ping`, `capri-keepalive` edge functions.
- `skills/` — `capri-github`, `capri-notion` SKILL.md.
- `.github/workflows/` — 10 workflows: quality, runtime/sqlite/four-language
  benchmarks, rust, c-migration, codeql, discord-relay, keep-alive,
  workflow-lint.

## Doctor & health (verified verdict on this sandbox)

`python3 -m capri_core doctor` runs 7 read-only checks. On this sandbox:
**5/7 pass, 2 fail** — both environmental, not code defects:

- `[FAIL] Python version` — requires 3.15; sandbox runs 3.11.2
- `[FAIL] SQLite session schema` — requires 3.41+; sandbox has 3.40.1

The other 5 pass: repository structure, CI workflow readable, CI actions
pinned (full SHAs), CI permissions (contents: read scoped), PR CI coverage.

`capri_core/health.py` models 8 dependency-aware components; the 2 failed
checks propagate to dependents, yielding "5/8 components healthy" (degraded).

## Test surface

- `tests/` — **141 test files**; full suite **2971 tests** (the `Makefile`
  comment's "~1000 tests" is itself stale — corrected here).
- `make check` = compile + lint (pyflakes) + test + doctor (pre-push gate).
- Targeted capability batches (S19–S26) run a 22-module subset (~464 tests)
  green.

### Full-suite profile on this sandbox (verified)

`python3 -m unittest discover -s tests` → **2971 tests, 7 failures + 112
errors**. Every one is environmental, **zero code defects**, and the
fail-closed design is behaving correctly:

- **7 failures** — the Doctor tests assert `python3 -m capri_core doctor`
  exits 0, but it exits 1 because of the two environment gaps (Python 3.11 ≠
  3.15; SQLite 3.40.1 < 3.41).
- **112 errors** — all in the host/worker/session/SQLite-persistence tests
  (`test_host_runtime`, `test_worker_registry`, `test_sqlite_sessions`,
  `test_sqlite_worker_registry`, `test_service`, `test_runtime`, `test_goals`,
  `test_budgets`, etc.). They error in `setUp` because
  `SQLiteSessionStore.__init__` raises `ValidationError`: the sandbox's SQLite
  3.40.1 cannot enforce JSON CHECK constraints under `trusted_schema=OFF`
  (requires 3.41+). The store refuses to construct on an incapable SQLite
  rather than silently misbehaving — fail-closed, as designed.

**Bottom line**: the entire full-suite delta on this sandbox traces to the two
environment mismatches (Python 3.11 vs 3.15 target; SQLite 3.40.1 vs 3.41
requirement). On a 3.15 + SQLite 3.41+ runner, these 119 would not occur.
