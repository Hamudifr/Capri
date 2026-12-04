# Agent Intelligence Capabilities

This documents the four capabilities added in this batch, each grounded in a
Notion skill or the Roadmap, composing with the Verified Research Pipeline.

## S15 — Non-destructive audit reports & hostile-input rejection
`capri_runtime/audit_report.py` — implements **Notion skill S15** (Reliability,
locally tested).

* **`HostileInputGuard`** — inspects text and refuses hostile/malformed input
  *without executing it*: oversized payloads, lone surrogates, control
  characters, and injection markers (SQL / template / path-traversal /
  command-substitution). Detection is conservative; the guard only matches.
* **`AuditReporter` / `AuditReport` / `AuditFinding`** — build a
  **non-destructive** snapshot of a subject (any structured mapping). The
  reporter reads the subject and records findings; it **never mutates** it.
  A digest of the subject is recorded so a consumer can detect later
  tampering (`subject_unchanged`). Hostile fields produce findings, never
  execution.

It reports and rejects; it does not grant trust. Tests:
`tests/test_audit_report.py` (22).

## Fast memory retrieval
`capri_runtime/memory_retrieval.py` — the retrieval layer for the agent.

* **`MemoryIndex`** — a bounded **TF-IDF cosine** retriever over knowledge
  documents (facts or graph neurons), stdlib-only and deterministic.
* **`MemoryDoc` / `RetrievalHit`** — one retrievable item and one ranked
  result.
* **`MemoryIndex.from_facts` / `from_neurons`** — build an index directly
  from the knowledge foundation.

It ranks relevance; relevance is not evidence. Incremental document
frequency keeps indexing O(1) amortized per add. Tests:
`tests/test_memory_retrieval.py` (17).

## Forecasting & model comparison
`capri_runtime/forecasting.py` — the Roadmap's "model comparison on real
data", built on the source adapters.

* **Models** — `NaiveModel` (persist last), `MeanModel` (trailing mean),
  `DriftModel` (constant linear drift); all transparent, deterministic
  baselines.
* **`Series` / `Forecast` / `ModelMetrics`** — a labeled series, point
  predictions, and error metrics (MAE, RMSE, MAPE, bounded accuracy).
* **`compare_models`** — splits a series into train/test windows, fits each
  model, scores on held-out data, and returns the **winner** (lowest RMSE,
  deterministic tie-break). **`forecast_all`** — forecasts from every model.

This is model *comparison*, not a trained production forecaster: it measures
which baseline generalizes, with confidence bounded by measured error.
Tests: `tests/test_forecasting.py` (17).

## S14 — Pagination & hydration
`capri_runtime/pagination.py` — implements **Notion skill S14** (APIs,
source-backed).

* **`Paginator` / `Cursor` / `Page`** — page a caller-supplied sequence with
  an exact, opaque cursor. Each cursor is **bound to its paginator** (a
  per-paginator salt), so a cursor from one paginator is never valid for
  another — S14's exact cursor binding.
* **`Hydrator` / `HydratedItem`** — hydrate page items via a caller-supplied
  mapper, recording each source item's id and digest so a consumer can
  verify the hydrated item is bound to the **exact** source item. A mapper
  error is reported, never silently skipped.

It pages and binds; it does not fetch or grant trust — the mapper is
host-supplied. Tests: `tests/test_pagination.py` (24).

## S17 — OAuth redirect, CSRF & authorization-code review
`capri_runtime/auth_review.py` — implements **Notion skill S17** (Security,
source-backed, RFC 9700).

* **`OAuthReviewer`** — reviews a *declared* OAuth configuration against
  RFC 9700 rules and reports violations. It makes **no network calls, stores
  no secrets, and changes no live config**: it reviews a declaration.
* **Rules** — redirect matching (exact scheme/host/path; open redirectors
  flagged), CSRF (state binding), PKCE (challenge + method for the
  authorization-code flow), issuer binding (multi-issuer mix-up), and code
  binding (injected/reused codes).
* **`AuthReviewReport` / `ReviewFinding`** — the result with per-rule
  severities; `passed` is False if any critical violation is found.

It reviews; it does not grant or execute authorization. Tests:
`tests/test_auth_review.py` (18).

## Knowledge-graph query engine
`capri_runtime/graph_query.py` — the query layer over the knowledge graph.

* **`KnowledgeGraphIndex`** — build from the `(neurons, synapses)` tuple
  (`from_graph`) or by adding nodes/edges. Symmetric adjacency for
  traversal.
* **Queries** — `get`, `by_tag`, `by_kind`, `by_evidence_state`,
  `neighbors`, `find_path` (BFS shortest path, bounded depth),
  `connected`, `components`, `stats`.
* **`GraphPath`** — a node-id path plus the edge relationships crossed.

It answers structural queries; a path existing is a structural fact, not an
endorsement of the connected claims. Tests: `tests/test_graph_query.py` (20).

## Goal planner
`capri_runtime/goal_planner.py` — decompose a goal into a bounded,
provenance-tagged plan that feeds the swarm.

* **`GoalDecomposer`** — plans a goal using a **host-supplied strategy**
  `(goal_id, context) -> steps` (planning logic stays with the host, same
  trust model as the swarm/pipeline); the planner owns the bounded contract,
  validation and provenance.
* **`GoalPlan` / `PlanStep`** — an ordered, validated plan. Each step carries
  a description, required capability, and dependencies. The **dependency
  graph is validated**: every dependency must reference an *earlier* step (no
  forward/self/dangling references) — a bad plan is rejected, never repaired.
* A **provenance chain** (via :mod:`.provenance`) is built over the steps, so
  the plan's derivation is auditable and tamper-evident.

It plans and validates; it does not execute (execution is the swarm's job).
Tests: `tests/test_goal_planner.py` (17).

## S06 — Backup & isolated-restore acceptance
`capri_runtime/backup_restore.py` — implements **Notion skill S06**
(Reliability, source-backed).

* **`BackupPlan` / `RestoreResult`** — a declared backup plan (sources,
  targets, retention, RPO, exclusions) and a declared restore outcome.
* **`validate_restore`** — checks the plan is coherent and the restore meets
  the declared recovery targets: completeness (every in-scope source
  restored), recovery-point acceptance (within RPO), exclusion enforcement
  (no excluded item restored), and isolation (a non-isolated/live restore is
  rejected).
* **`BackupAcceptance` / `RestoreCheck`** — per-check results; `passed` is
  True only if every check passes.

It validates a declaration; it does not perform backups or restores. Tests:
`tests/test_backup_restore.py` (16).

## Capability registry
`capri_runtime/capability_registry.py` — the stack's self-description.

* **`Capability`** — name, module, domain, the skill/roadmap item it
  implements, description, maturity, and a stable digest.
* **`CapabilityRegistry`** — bounded, queryable by name, domain, or skill;
  `summary()` returns the whole-stack overview.
* **`default_registry()`** — populates the registry with the current Capri
  capability stack (19 capabilities across 7 domains).

It describes the stack; it does not execute capabilities. Tests:
`tests/test_capability_registry.py` (17).

## Adversarial stress-test harness
`capri_runtime/adversarial_stress.py` — measures the stack's resilience.

* **`AttackScenario`** — one adversarial scenario (id, target capability,
  description, payload).
* **`AdversarialStressTester`** — applies each scenario to its target and
  classifies the outcome: **rejected** (the capability refused the hostile
  input), **contained** (processed but flagged, never executed/trusted), or
  **leaked** (accepted unsafely — reported, never hidden).
* **`default_scenarios()`** — the standard set: hostile-input injection
  (S15), provenance tampering (S18), authorization denial (S03),
  dependency-graph corruption (goal planner), cursor spoofing (S14), OAuth
  config mismatch (S17), and non-isolated restore (S06).
* **`StressReport`** — aggregate; `resilient` is True when no scenario
  leaked.

It measures resilience; it does not perform real attacks against external
systems. Tests: `tests/test_adversarial_stress.py` (16).

## Combined suite

All ten compose with the Verified Research Pipeline and the prior stack.
Combined suite (this batch + prior capability modules): **389 tests green**.
The standard adversarial scenario set runs the whole stack with **0 leaks**.

Run: `python -m unittest tests.test_adversarial_stress tests.test_backup_restore
tests.test_capability_registry tests.test_auth_review tests.test_goal_planner
tests.test_graph_query tests.test_audit_report tests.test_memory_retrieval
tests.test_forecasting tests.test_pagination tests.test_agent_pipeline
tests.test_provenance tests.test_proof tests.test_swarm tests.test_swarm_learning
tests.test_swarm_eval tests.test_source_adapters tests.test_authz_matrix`

## S19 — Bounded Graph Context Builder (`graph_context.py`)

Satisfies the **bounded traversal / context builder** gap on the Graph Retrieval
roadmap. `GraphContextBuilder(graph, max_hops=2, max_seeds=10).build(query, top_k=10)`
turns a natural-language query into a **bounded, verified** knowledge-graph context:

- **Relevance seeding** — builds a `MemoryIndex` over neuron title/notes/tags and
  selects seed neurons via TF-IDF retrieval, so the context starts from the graph
  content most relevant to the query.
- **Bounded expansion** — expands a synapse neighborhood to at most `max_hops`
  from each seed, capped at `max_seeds` seeds and `_MAX_CONTEXT_NODES` (100)
  total nodes, so context stays bounded regardless of graph size.
- **Contradiction surfacing** — flags synapses labelled `Contradicts` whose
  endpoints are both in-context, exposing conflicting evidence to the caller.
- **Provenance chain** — the selection is chained as a `ProvenanceChain`; the
  result is `verified` when every step verifies.
- **Empty-relevance fallback** — a query with no relevant neurons yields an empty,
  verified context rather than an error.

`GraphContext` exposes `.neurons` (`ContextNeuron` with `hop`/`confidence`),
`.contradictions`, `.chain`, `.verified`, and `.has_contradictions`.
`KnowledgeGraphIndex` now retains synapses so structural queries (contradiction
lookup) work without a separate store.

## S20 — Empirical Model Evaluation Harness (`model_evaluation.py`)

Satisfies the Roadmap **High** item "Model comparison on real data —
forecasting/scorecard primitives already exist, await empirical evaluation"
(Module: Validation). The forecasting primitives (`Series`, `compare_models`,
`ModelComparison`) already existed; this module adds the **empirical evaluation**
that turns them into a scored, ranked, regression-gated report across a
collection of series.

- **`evaluate_models(series, models=DEFAULT_MODELS, test_size=0)`** runs
  `compare_models` over each series and aggregates the per-model metrics into
  `ModelAggregate` entries (mean RMSE/MAE/MAPE/accuracy, win count, series
  count). The lowest-mean-RMSE model is named the overall winner.
- **`ModelEvaluationReport`** carries the aggregates, per-series comparisons,
  winner, and series count, with **regression gates**: every aggregate
  references a model present in comparisons, series_count matches, and win
  counts are consistent with per-series winners. The winner must match the
  lowest-RMSE aggregate.
- **`deterministic_series(series_id, seed, pattern, ...)`** builds reproducible,
  realistic series (trend, mean-revert, noise, seasonal) via a seeded PRNG so
  the evaluation runs offline and deterministically; `default_evaluation_series()`
  provides a ready-made collection. Callers may also pass real `Series`.
- The harness is stdlib-only, offline, and deterministic — no network, no
  unseeded randomness.

Integration demo (default series): naive wins (rmse=1.4373) over drift
(1.5802) and mean (4.8249) across 6 series.

## S21 — Positioning & Positioning-Change Analysis (`positioning_analysis.py`)

Satisfies the Roadmap **Medium** item "Positioning and positioning-change
analysis using publication lags" (Module: Event study), depending on the CFTC
COT and FINRA short-interest adapters and the point-in-time event clocks in
`research/market_intelligence/core.py`.

Positioning data is reported with a **publication lag**: the positioning existed
at a report date but the public only learns it at `available_at`. This module
keeps `report_at` / `published_at` / `available_at` separate to prevent temporal
leakage.

- **`PositioningRecord`** — one point-in-time observation with separate clocks,
  `long`/`short`/`open_interest` levels, a `net` (long − short) property, and a
  `publication_lag` (seconds from report to availability).
- **`PositioningChange`** — the change between two consecutive observations
  (delta long/short/open_interest/net) with an `expanding`/`contracting`
  direction.
- **`PositioningAnalysis`** — aggregated analysis for one instrument: record
  count, change count, latest net, latest publication lag, and `concentration`
  (share of latest open interest held net-long, 0..1).
- **`analyze_positioning(records, instrument=None, as_of=None)`** sorts records
  by `report_at`, dedupes by report date (keeping the latest availability on
  ties), computes consecutive changes, and **filters to a decision time**: with
  `as_of`, only records `available_at <= as_of` are used (point-in-time — a
  decision maker could not have seen later positioning).
- **`net_positioning_series(records, as_of=None)`** returns the net-positioning
  time series.

Integration demo (3 COT records, 48h lag): latest_net=80000, lag=48h,
concentration=0.659; two changes expanding then contracting.

## S22 — Cross-Asset Event Transmission Modelling (`event_transmission.py`)

Completes the Roadmap **Medium** item "Event categories and cross-asset
transmission modelling with publication-lag handling" (Module: Event study).
Event categorization is provided by `research/market_intelligence/news_signals.py`
(`classify_event`); this module adds the **transmission** half, composing the
event-study primitives in `event_windows.py` (market model, abnormal returns,
CAR) and the point-in-time clocks in `core.py`.

When an event hits a source asset, its abnormal return can transmit to a related
target asset. But the target can only react **after the event is publicly
available** (`available_at`), not at the moment the event occurred
(`event_at`). This module anchors the target's reaction window at
`available_at` so the model never assumes the target reacted to information that
was not yet public.

- **`TransmissionSource`** — the source event's clocks (`event_at`,
  `available_at`) plus the source asset's abnormal returns around the event;
  exposes `publication_lag` (seconds from event to availability).
- **`transmission_window(source, before, after)`** — builds the target reaction
  window centered on `available_at` (the publication-lag adjustment), not
  `event_at`.
- **`CrossAssetTransmission`** — the result: source CAR, target abnormal
  returns/CAR over the lag-adjusted window, the transmission beta (zero-
  intercept OLS of target abnormal on source abnormal), its R², and the
  publication lag applied.
- **`model_transmission(source, target_abnormal_returns, before, after)`** —
  fits the transmission beta and assembles the result, failing closed on
  malformed inputs, length mismatches, or degenerate (zero-variance) sources.

Integration demo (AAPL→MSFT, 18h lag): source_car=0.060, target_car=0.090,
beta=1.500, R²=1.000, window anchored at `available_at`.

## S23 — Capability Regression Harness (`capability_regression.py`)

Grounded in the Notion "Capability Growth & Benchmarking" direction, which
states future tasks should be assessed by "task accuracy, and regressions" and
that Capri should "track a small regression set for autonomy adherence, correct
tool discovery, recovery after blockers, artifact production, verification
honesty and continuity."

A runnable, inspectable capability check (not a test runner) that exercises
Capri's real capabilities end-to-end and reports whether each scenario passes.

- **`run_regression(scenarios=DEFAULT_SCENARIOS)`** runs the default set of 10
  scenarios, each a self-contained function returning `(passed, detail)`. A
  scenario that raises is recorded as a failure with the exception message
  rather than aborting the whole run, so one broken capability does not hide the
  state of the others.
- **`RegressionReport`** aggregates the results with `total`, `passed`,
  `failed`, `all_passed` (the regression gate), and `failures`.
- **`RegressionResult`** is one scenario's `scenario` / `passed` / `detail`.
- The default scenarios exercise the real stack: fact_extraction,
  graph_consolidation, graph_context (contradiction surfacing), provenance
  (chain verification), model_evaluation (winner correctness), positioning
  (net/changes), event_transmission (beta/lag), capability_registry,
  adversarial_stress (0 leaks), and backup_restore (acceptance).

Integration demo: 10/10 passed — every Capri capability verified end-to-end
in one deterministic, offline run.

## S24 — Bounded Retry Policy (`retry_policy.py`)

Grounded in the Notion "AI Capability & Repository Radar" signal that the most
useful transfers from sampled repositories include "explicit bounded retries."
The source adapters hit rate-limited external APIs (FRED, BLS, FINRA, ...);
this module provides a deterministic, bounded, inspectable retry policy so a
transient failure does not become an unbounded loop.

- **`RetryPolicy`** — a bounded policy: `max_attempts`, exponential
  `base_delay`/`max_delay`, optional deterministic `jitter`, and a `retryable`
  predicate classifying which exceptions are worth retrying. `delay_for(attempt)`
  computes the capped exponential backoff; `is_retryable(exc)` applies the
  predicate (default: retry everything).
- **`retry_call(func, policy, clock=None, rng=None)`** — invoke a callable under
  the policy, returning `(result, RetryOutcome)`. Non-retryable exceptions
  propagate immediately; if attempts are exhausted, the last exception is
  re-raised. The `clock` callable observes each backoff delay without sleeping,
  and a seeded `rng` makes jitter reproducible.
- **`RetryOutcome`** — records `succeeded`, `attempts`, `total_delay`, and
  `last_exception`.
- **`retryable_exceptions(types)`** — build a predicate that retries only the
  given exception types; **`default_retryable`** — a heuristic that retries
  transient-looking exceptions (timeout/connection/rate-limit/unavailable/...).

Integration demo: a flaky backend succeeding on the 3rd attempt yields
attempts=3, total_delay=1.5s (backoff 0.5s + 1.0s).

## S25 — Fuzzy Name Matching (`fuzzy_match.py`)

Grounded in the Notion "AI Capability & Repository Radar" adoption candidate
"trgm/unaccent for fuzzy name matching." Market-intelligence and graph layers
deal with instrument/entity names in many forms ("Apple Inc.", "apple",
"APPLE.", "Appl e"); this module normalizes and fuzzy-matches them so the same
entity reconciles across sources without brittle exact-string comparison.

- **`normalize_name(name)`** — NFKD-strip accents, lowercase, collapse
  non-alphanumeric characters. The unaccent + normalization step.
- **`trigram_similarity(a, b)`** — Jaccard overlap of character trigrams (à la
  PostgreSQL ``pg_trgm``), robust to typos and word-order variation.
- **`edit_similarity(a, b)`** — normalized Levenshtein similarity in [0, 1].
- **`FuzzyMatcher(catalog, threshold=0.6, method="trigram")`** — matches a
  query to the best catalog entry above `threshold`; `method` selects
  trigram/edit/combined scoring. `best_match` returns `FuzzyMatch | None`,
  `match` raises `FuzzyMatchError` when nothing meets the threshold, and
  `score_all` returns every entry scored, sorted descending.
- **`reconcile(names, threshold=0.6, method="trigram")`** — groups names with
  union-find (a name links to a *different* name scoring >= threshold, never to
  itself) and maps each to its group's canonical (first name in order), so
  variants collapse to one canonical while distinct names stay distinct.

Integration demo: catalog Apple/Microsoft/Samsung/Alphabet; "apple inc." →
Apple Inc (1.00), "Appl e Inc" → Apple Inc (0.62), "goog" → None; reconcile
collapses Apple variants to "Apple Inc" while keeping Microsoft distinct.

## S26 — Sensitive-Data Redaction (`redaction.py`)

Grounded in the Notion "AI Capability & Repository Radar" signal "metadata
identity protection" and the "Capability Growth & Benchmarking" emphasis on
verification honesty. Capri logs work to Notion and GitHub and holds audit
reports; before any of that, secrets, credentials and personal data must be
scrubbed so no key material or identity metadata leaks into durable records.

- **`RedactionRule(name, pattern, replacement, category)`** — one deterministic
  `re` rule; the pattern is compiled at construction so a bad regex fails fast.
  `category` groups matches (secret / pii / identity).
- **`Redactor(rules)`** — applies ordered rules via `redact(text)`, returning
  `(redacted_text, RedactionReport)`. Each match is replaced with its label.
- **`RedactionReport`** — `redactions` (per-rule counts), `categories`
  (aggregated by category), `changed`, and `total`; `has(category)` checks
  whether any rule in a category fired.
- **`DEFAULT_RULES`** — cloud access keys (AWS/GCP/hex tokens), assigned
  secrets (`api_key=...`, `password=...`), bearer tokens, JWTs, private-key
  blocks, US SSNs, credit cards, emails and IPv4 addresses.
- **`assert_no_secret(text, must_not_appear)`** — fail-closed guard that raises
  if a forbidden literal survives redaction, guaranteeing a secret did not leak.

Integration demo: a log line carrying an API key, AWS key, bearer token,
email, IP and SSN is scrubbed to six `[REDACTED:*]` tokens (secret=3,
pii=1, identity=2); the fail-closed guard confirms no forbidden value survived.

## S27 — Bounded Metrics Collector (`metrics.py`)

Grounded in the Notion "AI Capability & Repository Radar" signal "host-owned
observability." Capri runs long-lived host processes (worker supervision,
session stores, connector hubs); observing them is necessary, but unbounded
telemetry would grow without limit. A **host-owned** metrics collector that
records counters, gauges and timers with **bounded** sample retention and a
deterministic, inspectable snapshot.

- **`MetricsCollector(collector_id, max_samples=1000, clock=None)`** — owned by
  the host, not the observed operations, so telemetry cannot be inflated or
  tampered with by the code being observed. Thread-safe via a lock.
- **Three metric kinds** (`MetricKind`): **counter** (monotonic running total;
  `tick()` adds 1, `record()` adds a value), **gauge** (last recorded value),
  **timer** (duration samples with count/min/max/mean/sum).
- **Bounded retention**: each metric keeps a `deque` capped at `max_samples`;
  eviction is counted and reported, so the collector never grows past its
  budget. `snapshot()` returns a frozen `MetricsReport` (collector_id,
  generated_at, total_recorded, total_evicted, per-metric `MetricSnapshot`).
- **Deterministic**: an injected `clock` (default a monotonic sequence counter)
  orders snapshots reproducibly in tests; `reset(name)` clears one metric or
  all.

Integration demo: a host collector with counter `requests`, gauge `load`, and
timer `latency_ms` (max_samples=3) records 13 observations and evicts 4,
reporting per-metric stats (e.g. latency mean 21.33 over the 3 retained
samples).

## S28 — SQLite Online-Backup Primitive (`sqlite_backup.py`)

`backup_sqlite_database` is the shared, security-conscious SQLite online-backup
primitive used by five Capri stores (agent_forum, budgets, goals, memory,
tasks). It produced a consistent private snapshot via SQLite's online backup
API (which includes committed WAL content), validated it with
`integrity_check` + `foreign_key_check`, and published it with
`publish_no_replace` — but had **no direct test coverage**.

**Added `tests/test_sqlite_backup.py` (16 tests)** pinning the primitive:

- **Happy path**: publishes a consistent snapshot; returns the absolute
  destination path; copies committed WAL content; source remains usable after.
- **Validation/rejection**: empty/whitespace destination, destination == source
  (including after abspath), missing parent, existing destination, symlink
  parent, non-directory parent.
- **Failure semantics**: validator failure raises the configured error type and
  leaves no destination or temp artifacts; custom error type propagates; no
  temp files after success.
- **File modes**: published backup is owner-only (0600).

## S29 — Module-Coverage Audit (`coverage_audit.py`)

Motivated by learning **LL-08**: "no same-named test file" is not a reliable
coverage signal. This deterministic, stdlib-only (``ast`` + ``re``) audit tool
mechanically maps every runtime module to the test files that reference it (by
dotted import path or public symbol), so a false "untested" list cannot recur.

- **`audit_coverage(packages_dir, tests_dir)`** → frozen `CoverageReport` of
  `ModuleCoverage` entries (module, path, public symbols, sorted covering test
  files). A module is *covered* if any test references its dotted path or any
  public symbol (whole-word match, so substrings don't false-positive).
- **`render_report(report)`** → human-readable `[covered]/[UNCOVERED]` listing.
- Public symbols derived from `__all__`, else top-level defs/classes (via `ast`);
  `__init__.py` and `__pycache__` skipped; output sorted and stable.

**Verified on the live repo: 71/71 `capri_runtime` modules are referenced by
tests** — definitively refuting the prior "untested modules" note. `orchestration`
is covered by 14 test files, `tools` by 30, `tool_bridge` by 18; the only module
that previously lacked direct coverage was `sqlite_backup` (now covered by S28).

## S30 — Integration Coverage + Coverage Gate

Closed the only two genuine coverage gaps the S29 audit found, and turned the
audit into a CI gate.

- **`integrations/capri_connectors/service.py`** (HTTP service + CLI) —
  previously skipped as "needing live services". In credential-free mode the
  hub wires no adapters, so the whole service is testable offline. New
  `tests/test_connector_service.py` (10 tests) runs a real `ThreadingHTTPServer`
  on an ephemeral port and exercises every route over HTTP: `/`, `/health`,
  `/audit`, `/delivery` (honest 400 when unconfigured), `POST /record` (200
  with a mock linear adapter, 400 on invalid JSON / missing title), 404s, and
  the `_demo` offline path.
- **`integrations/capri_discord_bot/bot.py`** (gateway runner) — previously
  skipped as "needing a live connection". New
  `tests/test_discord_bot_runner.py` (5 tests) covers the offline guard paths:
  missing `discord.py` → returns 1, missing/whitespace `DISCORD_BOT_TOKEN` →
  returns 1, plus the `SYSTEM_PROMPT`/`MAX_HISTORY` constants.
- **`capri_runtime/coverage_audit_cli.py`** + `tests/test_coverage_audit_cli.py`
  (4 tests) — CLI that audits all four packages and exits non-zero on any
  uncovered module. Wired as **`make coverage`** (added to `.PHONY`), a
  pre-push/CI gate. **Verified: 154/154 modules covered** across
  `capri_core` (11), `capri_runtime` (72), `research` (60), `integrations` (11);
  `make coverage` exits 0.

## S31 — Shared Canonical JSON Primitive (`capri_core/canonical_json.py`)

Grounded in learning **LL-10**. Eight Capri integrity modules (ledger, action
capsule, execution evidence, provider usage, worker registry, strategy evidence,
provenance, tools) each reimplemented the same canonical JSON serialization but
with undocumented divergences — differing return types, error handling, and
`provenance.py` serializing scalars via `str(value)` (so `True` → `"True"`
instead of canonical `"true"`). Two modules hashing the same payload could
produce different digests, silently breaking cross-module integrity.

- **`canonical_json(value, *, as_bytes=False)`** — the single canonical
  reference: deterministic (sorted keys, compact separators, non-ASCII
  preserved, NaN/Infinity rejected), correct scalar handling via `json.dumps`
  (so `True`/`None` serialize as `true`/`null` everywhere), returns `str` or
  `bytes`. Raises a dedicated `CanonicalJsonError` (a `ValueError` subclass) for
  non-serializable / non-finite / lone-surrogate input.
- **`canonical_json_bytes(value)`** — convenience wrapper returning UTF-8 bytes.
- Reuses the existing shared `contains_surrogate` helper (no duplication).
- Wired into `capri_core/__init__.py`. 26 tests pin determinism, scalar
  handling (the divergence fix), return types, rejections, and cross-module
  consistency.

Adoption of the per-module call sites is a deliberate, test-verified follow-up
(error-type contracts differ per module), not a blind bulk replace.

## S32 — Content-Addressing Digest (`content_digest`)

Companion to S31. Capri integrity modules repeatedly compute
``hashlib.sha256(_canonical(value)).hexdigest()`` (action capsule, ledger,
execution evidence, ...). ``content_digest(value)`` is the single
content-addressing primitive: the SHA-256 hex digest of the value's canonical
JSON form, built on ``canonical_json``.

- Guarantees one digest per value everywhere; raises ``CanonicalJsonError`` for
  non-serializable / non-finite input.
- **Backward-compatible**: verified to produce the exact same digest as
  ``action_capsule``'s existing ``hashlib.sha256(_canonical(...)).hexdigest()``
  pattern for an identical payload, so existing call sites can adopt it as a
  safe drop-in.
- Wired into ``capri_core/__init__.py``. 34 total tests in
  ``tests/test_canonical_json.py`` cover determinism, scalar handling, return
  types, rejections, cross-module consistency, and digest correctness.

## S33 — Adopt Shared Canonical Primitives in `action_capsule`

First production adoption of S31/S32. `capri_core/action_capsule.py` removed its
private `_canonical` (which reimplemented canonical JSON with its own error
handling) and its four `hashlib.sha256(_canonical(...)).hexdigest()` call sites.
It now delegates to the shared `content_digest`, wrapped in a new
`_content_digest` helper that preserves the module's `ActionCapsuleError`
contract. The now-dead `_canonical` was removed; the `hashlib` and `json`
imports were dropped. Verified digest-identical and `ActionCapsuleError`
contract-preserving: all 20 `test_action_capsule` tests pass.

## S34 — Adopt Shared Canonical Primitive in `ledger`

`capri_core/ledger.py`'s `_canonical` now delegates to the shared
`canonical_json_bytes` (byte-identical to the previous inline
`json.dumps(...)` form). The `json` import is retained (still used for
`json.loads` / a separate `json.dumps` at line 467). All 37 ledger tests
(`LedgerTests` + `LedgerPathSafetyTests`) pass.

`tests/test_canonical_json.py` gained `TestAdoptionConsistency` cases pinning
that both adopted modules agree with the shared primitive (36 tests total).

## S33 — Layered Duplicate Detector (`capri_runtime/duplicate_detector.py`)

Grounded in learning **LL-11**. Uploads keyed by raw filename silently discard
same-named duplicates (a documented bug class confirmed across multiple
independent reports: bank-statement uploads, multi-file result uploads sharing
a basename, concurrent uploads racing on `File.create()`). The failure is
silent and count-dishonest — all requests return success, yet fewer files land
on disk than were uploaded.

- **`unique_name(index, filename)`** — the LL-11 fix: generates a collision-proof
  on-disk name (zero-padded index prefix) so same-named files never collapse to
  one physical file. Strips directory components (basename only), closing a
  path-traversal gap on the same line. Storage identity is a generated unique
  name, never the raw client-supplied filename.
- **Layered content hashing** (detects duplicates by content, not by name):
  - Layer 1 — `sha256_file`: byte-identical copies (instant, exact).
  - Layer 2 — `ahash`, `dhash`, `phash`: resized/recompressed/lightly-edited
    copies via Hamming distance (≤5 ≈ duplicate, ≤10 ≈ near-duplicate).
  - Layer 3 (documented, not implemented) — AI embeddings for crops/filters/
    watermarks; out of scope for a dependency-free module.
- **`detect_duplicates(paths)`** — union-find clustering over layered hashes;
  reports `DuplicateGroup`s with exact/perceptual method and a `DuplicateReport`
  (scanned/unique/groups). Dependency-free: pure-Python DCT for pHash, with a
  PIL fast path and a built-in PGM fallback for grayscale fixtures.
- Wired into `capri_runtime/__init__.py`. 12 tests in
  `tests/test_duplicate_detector.py` cover exact grouping, two-duplicate-pair
  clustering (the LL-11 scenario), no-duplicate and empty input, perceptual
  hash invariance, and the `unique_name` collision-proofing.

## S34 — Content-Addressed Upload Ingestion (`capri_runtime/upload_ingest.py`)

Evolution of **LL-11** (recorded as **LL-12**). LL-11's on-disk detector could
not find duplicates that a filename collision had already destroyed before
detection ran. The user asked for a way to find duplicates *without renaming
files* — which requires moving detection to the boundary.

- **`IncomingFile(name, data)`** — a file as it arrives at the upload boundary,
  before any storage (name may collide; bytes are intact).
- **`ContentAddressedIngest`** / **`ingest_files(store_dir, files)`** — ingests
  incoming files with **content-addressed storage**:
  1. Every file is written to a generated unique on-disk name (index prefix),
     so filename collisions are impossible — nothing is overwritten.
  2. Content identity (SHA-256 of bytes) is computed in memory.
  3. Duplicates are grouped **during ingestion** via layered hashing
     (Layer 1 exact SHA-256; Layer 2 perceptual aHash/dHash/pHash), reusing
     S33's union-find clustering.
- **`IngestReport`** — `ingested` paths, `duplicate_groups` (found at the
  boundary), `collisions_resolved` (proof no file was lost), `scanned`, and
  `unique_count`.
- **Guarantee:** duplicates are found with **zero renaming** — colliding
  duplicates are matched by content, not by filename. Verified on real JPEGs:
  a 5-file set (3 uniques + 2 colliding duplicates) yields the 2 duplicate
  duos, with 2 collisions resolved and all 5 files preserved.
- Wired into `capri_runtime/__init__.py`. 7 tests in
  `tests/test_upload_ingest.py` cover colliding-filename duplicate detection,
  collision preservation (no overwrite), exact grouping, no-duplicate, empty,
  store-dir creation, and collision-proof generated names.

## S36 — Networking Fundamentals (`capri_runtime/net_core.py`)

A dependency-free reference model of the network layer, encoded as tested
primitives (pure computation, no sockets). Part of the cybersecurity learning
arc (LL-14).

- **IPv4/IPv6** — `parse_ipv4` / `format_ipv4` (dotted-quad ↔ 32-bit int),
  `parse_ipv6` with `::` compression (8 16-bit groups).
- **CIDR math** — `parse_cidr`, `cidr_network_address`, `cidr_broadcast_address`,
  `cidr_host_count`, `cidr_contains` (bitmask containment).
- **IP classification** — `is_private_ip` (RFC 1918 + CGNAT + link-local),
  `is_loopback_ip`, `is_multicast_ip`, `ip_class` (private / loopback /
  multicast / reserved / public).
- **Ports and protocols** — `port_class` (well-known / registered / dynamic),
  `COMMON_PORTS` registry, `service_for_port`, `protocol_characteristics`
  (TCP/UDP/ICMP).
- **TCP** — `decode_tcp_flags` (FIN/SYN/RST/PSH/ACK/URG/ECE/CWR), the full
  RFC 793 state machine via `tcp_state_transition` (11 states).
- Wired into `capri_runtime/__init__.py`. 22 tests in `tests/test_net_core.py`.

## S37 — Cryptography Fundamentals (`capri_runtime/crypto_core.py`)

A dependency-free reference model of the cryptographic layer (stdlib
hashlib/hmac/secrets only). Part of the cybersecurity learning arc (LL-14).

- **Hashing** — `hash_bytes` / `hash_hex` / `verify_digest` over SHA-2 and
  SHA-3; `digest_bits` sizes.
- **HMAC** — `hmac_bytes` / `hmac_hex` / `verify_hmac` (constant-time).
- **Key derivation** — `derive_key_pbkdf2` (600k iterations, OWASP 2023),
  `derive_key_scrypt` (memory-hard, n=2^14).
- **Password hashing** — `hash_password` (random 16-byte salt) and
  `verify_password` (constant-time); identical passwords hash differently.
- **Cipher modes** — `CIPHER_MODES` registry (ECB/CBC/CTR/GCM/OAEP),
  `cipher_mode_requirements`, `is_secure_mode` (ECB flagged as training-only).
- **Randomness** — `secure_token` (CSPRNG URL-safe tokens), `secure_bytes`,
  `xor_bytes` (one-time-pad construction).
- Wired into `capri_runtime/__init__.py`. 18 tests in
  `tests/test_crypto_core.py`.

## S38 — Web/Application Security (`capri_runtime/web_security.py`)

A dependency-free reference model of the application-security layer. Part of
the cybersecurity learning arc (LL-14).

- **OWASP Top 10** — `OWASP_TOP_10` registry (A01–A10), `owasp_category`.
- **Injection detection** — `detect_injection` / `is_injection_risk` over
  SQL, command-substitution, LDAP and NoSQL signatures.
- **XSS detection** — `detect_xss` / `is_xss_risk` over script tags, event
  handlers, `javascript:`/`data:` URIs, svg-onload.
- **Path traversal** — `detect_path_traversal` / `is_traversal_risk` over
  `../`, `..\`, URL-encoded variants.
- **CSRF** — `generate_csrf_token` (CSPRNG) and `validate_csrf_token`
  (constant-time compare).
- **Security headers** — `SECURITY_HEADERS` registry (CSP, HSTS,
  X-Content-Type-Options, X-Frame-Options, Referrer-Policy,
  Permissions-Policy), `security_headers_report`, `is_hardened`.
- **URL safety** — `is_safe_url` / `safe_url_or_error` (http/https allowlist;
  blocks javascript:, data:, file:, vbscript:, blob:).
- Wired into `capri_runtime/__init__.py`. 20 tests in
  `tests/test_web_security.py`.

## S39 — Threat Modeling (`capri_runtime/threat_model.py`)

A dependency-free reference model of the security-analysis layer (STRIDE).
Part of the cybersecurity learning arc (LL-14).

- **STRIDE** — `STRIDE_CATEGORIES` (Spoofing, Tampering, Repudiation,
  Information disclosure, DoS, Elevation of privilege).
- **Assets** — `Asset` with sensitivity levels (public/internal/confidential/
  restricted) and weight scoring.
- **Threats** — `Threat` with likelihood × impact priority (0..9), STRIDE
  category, mitigations.
- **Model** — `ThreatModel` with assets, trust boundaries, data flows and
  threats; `unprotected_flows()` finds boundary-crossing flows with no
  recorded threat (defense-in-depth gap); `risks_by_priority()` and
  `highest_risk()`.
- **Attack trees** — `AttackNode` (goal/or/and), `min_attack_cost` (or =
  cheapest child, and = sum of children), `is_attack_feasible` (budget test).
- Wired into `capri_runtime/__init__.py`. 17 tests in
  `tests/test_threat_model.py`.

## S40 — Network Defense (`capri_runtime/net_defense.py`)

A dependency-free reference model of the network-defense layer. Part of the
cybersecurity learning arc (LL-14).

- **Stateless firewall** — `FirewallRule` (action + optional source/dest
  CIDR + port), `StatelessFirewall.evaluate` (first-match wins, implicit
  deny-all, `FirewallVerdict`).
- **SSRF guard** — `check_ssrf_target` / `is_ssrf_safe`: blocks loopback,
  RFC 1918 private, link-local, multicast, reserved ranges, and cloud
  metadata endpoints (169.254.169.254 etc.).
- **Port-scan detection** — `PortScanDetector` counting distinct attempted
  ports per host with a threshold; `alerts()` reports flagged hosts.
- **Segmentation** — `SegmentationZone` with explicit allowed peers
  (deny-by-default), `SegmentationPolicy.can_communicate`, `violations()`
  lists the denied pairs.
- Wired into `capri_runtime/__init__.py`. 21 tests in
  `tests/test_net_defense.py`.

## S41 — Security Training Corpus (`tests/test_security_training.py`)

Executable encoding of **LL-14** (the cybersecurity meta-learning), in the
same form as the LL-13 identity training corpus: 15 tests across 4 principle
classes exercising the full pipeline end-to-end.

- **Principle1DefenseInDepth** — a malicious request is caught at every
  layer it touches; layers are independent (XSS vs injection); cheapest
  checks run first.
- **Principle2LeastPrivilegeFailClosed** — firewall implicit deny, segmentation
  deny-by-default, SSRF fails closed on every special range.
- **Principle3VerifyNeverTrust** — HMAC integrity, password verification,
  CSRF token comparison, CSPRNG unpredictability.
- **Principle4ModelTheAttackThenDefend** — threat-model gaps surface
  unprotected flows, attack trees rank feasibility, priority = likelihood ×
  impact.
- Verified: 236 tests across 13 suites pass (security training, net_core,
  crypto_core, web_security, threat_model, net_defense, identity training,
  upload_ingest, duplicate_detector, canonical_json, metrics, sqlite_backup,
  coverage_audit, coverage_audit_cli).

## S42 — Authentication & Session Security (`capri_runtime/auth_session.py`)

A dependency-free reference model of the identity layer. Part of the
cybersecurity learning arc (LL-15).

- **Password policy** — `PasswordPolicy` (length/complexity/breach-words),
  `evaluate_password` returns a `PasswordReport` with every failure listed
  and a strength score.
- **Brute-force protection** — `BruteForceGuard`: per-account failure
  tracking within a window, lockout with expiry, attempt counting; success
  clears history.
- **Sessions** — `SessionManager`: CSPRNG tokens, TTL expiry, revocation,
  regeneration on login (anti-fixation), per-user session limits with
  oldest-evicted.
- **TOTP (RFC 6238)** — `totp_code` / `verify_totp` with verification
  window for clock skew (HMAC-SHA1 dynamic truncation).
- **Login flow** — `login()` composes lockout -> password -> TOTP ->
  session, failing closed at each stage; `CredentialStore` persists
  PBKDF2 hashes only (constant-time verification).
- Wired into `capri_runtime/__init__.py`. 22 tests in
  `tests/test_auth_session.py`.

## S43 — Cryptographic Protocols (`capri_runtime/crypto_protocols.py`)

A dependency-free reference model of the protocol layer. Part of the
cybersecurity learning arc (LL-15).

- **TLS handshake** — `TLS_HANDSHAKE_PHASES`, `tls_phase_transition`,
  `handshake_complete` validate the phase sequence (order is security).
- **Diffie-Hellman** — `DiffieHellman` / `make_diffie_hellman` /
  `dh_shared_secret`: real modular exponentiation; both parties derive the
  same secret independently (eavesdropper cannot).
- **Certificates & PKI** — `Certificate`, `sign_certificate` /
  `verify_certificate` (HMAC model), `CertificateChain.validate` walks
  leaf -> root checking signatures, issuer links, validity windows and
  root trust.
- **Signatures** — `sign_message` / `verify_signature` (constant-time).
- **Cipher suites** — `CIPHER_SUITES` registry (secure/legacy/insecure),
  `negotiate_cipher_suite` picks the strongest common suite (server
  preference).
- Wired into `capri_runtime/__init__.py`. 19 tests in
  `tests/test_crypto_protocols.py`.

## S44 — Incident Response & Forensics (`capri_runtime/incident_response.py`)

A dependency-free reference model of the response layer. Part of the
cybersecurity learning arc (LL-15).

- **Severity & SLAs** — `INCIDENT_SEVERITIES` (P1–P4) with response SLAs;
  `severity_sla`, `severity_rank`.
- **Lifecycle** — `Incident` with the ordered state machine
  (NEW -> TRIAGED -> CONTAINED -> ERADICATED -> RECOVERED -> CLOSED ->
  LESSONS_LEARNED); `incident_transition` enforces legal moves.
- **Playbooks** — `PLAYBOOKS` registry (data_breach, phishing, intrusion,
  ddos, insider_threat) with ordered response steps.
- **Forensics** — `ForensicTimeline` with hash-chained events: each event's
  hash links to the previous, so tampering with any event breaks the chain
  (`chain_valid`).
- **Containment** — `ContainmentAction` / `ContainmentLog` record
  quarantine/revoke/block/isolate actions.
- Wired into `capri_runtime/__init__.py`. 16 tests in
  `tests/test_incident_response.py`.

## S45 — Network Protocol Security (`capri_runtime/network_protocols.py`)

A dependency-free reference model of protocol-level security. Part of the
cybersecurity learning arc (LL-15).

- **DNS** — `DNSRecord` / `DNSMessage` with validation;
  `is_response_spoofed` detects cache-poisoning (ID/question mismatch);
  `validate_dnssec` models data-origin authentication.
- **HTTP methods** — `HTTP_METHOD_SECURITY` (safe/unsafe),
  `is_safe_method`, `requires_csrf_protection`, `is_cache_safe`.
- **Protocol risk registry** — `PROTOCOL_PROFILES` (encrypts /
  carries_credentials / risk level); `is_credential_safe` flags
  cleartext-credential protocols (FTP, Telnet); `high_risk_protocols`.
- **URL validation** — `is_valid_http_url` rejects control characters and
  non-http(s) schemes.
- Wired into `capri_runtime/__init__.py`. 17 tests in
  `tests/test_network_protocols.py`.

## S46 — Security Operations (`capri_runtime/security_ops.py`)

A dependency-free reference model of the operations layer. Part of the
cybersecurity learning arc (LL-15).

- **Log events** — `LogEvent` with severity ranking.
- **Correlation rules (SIEM-style)** — `CorrelationRule` base;
  `BruteForceRule`, `PortScanRule`, `PrivilegeEscalationRule`;
  `evaluate_rules` runs the rule set over an event stream.
- **Anomaly detection** — `Baseline` (mean/stddev) with z-score
  thresholding; `build_baseline` from historical values.
- **Metrics** — MTTD / MTTC / MTTR computed from `IncidentTiming`.
- **Alert pipeline** — `AlertPipeline` correlates events into alerts,
  dedupes by fingerprint (rule + source + window), and prioritizes by
  severity.
- Wired into `capri_runtime/__init__.py`. 16 tests in
  `tests/test_security_ops.py`.

## S47 — Security Operations Training Corpus (`tests/test_security_ops_training.py`)

Executable encoding of **LL-15** (the second-wave meta-learning), in the
same form as the LL-13/LL-14 corpora: 12 tests across 4 principle classes.

- **Principle1IdentityIsALifecycle** — the full login flow
  (lockout -> password -> TOTP -> session) in order; lockout precedes all
  work; weak passwords blocked by policy.
- **Principle2CryptoIsAProtocol** — handshake phase order is enforced;
  DH key exchange agrees on both sides; negotiation picks the strongest
  common cipher suite.
- **Principle3DetectionIsAPipeline** — brute-force detection end-to-end
  (events -> alert), dedupe in the same window, injection guard as the
  first pipeline stage.
- **Principle4ResponseIsALifecycle** — incident advances through ordered
  phases while hash-chained evidence stays tamper-evident; tampering breaks
  the chain; illegal incident skips are rejected.
- Verified: 338 tests across 20 suites pass (security ops training,
  security training, auth_session, crypto_protocols, incident_response,
  network_protocols, security_ops, net_core, crypto_core, web_security,
  threat_model, net_defense, identity training, upload_ingest,
  duplicate_detector, canonical_json, metrics, sqlite_backup,
  coverage_audit, coverage_audit_cli).

## S48 — Threat Intelligence (`capri_runtime/threat_intel.py`)

Dependency-free threat-intelligence reference model:

- **Indicators & IOCs** — `IOC_TYPES`; `Indicator(type, value, confidence,
  source)` with validation; `matches_indicators` matches hashes exactly,
  IPs via `net_core.cidr_contains`, domains by suffix, URLs/file names by
  substring, emails exactly.
- **Threat feeds** — `ThreatFeed(name)` with `add/merge/check/count`,
  deduped by `(type, value)` so merged reports do not double-count.
- **Malware classification** — `MALWARE_BEHAVIORS`;
  `MalwareProfile`/`classify_malware` with behavior and severity validation.
- **CVSS scoring** — `cvss_base_score(vector)` implementing the CVSS
  3.1-style formula (ISC, exploitability, scope-changed multiplier,
  roundup) + `cvss_rating` (critical/high/medium/low).
- **Pattern rules** — YARA-like `PatternRule.add_pattern/match` with
  descriptions + `scan_with_rules`; `file_hash(path)` streaming SHA-256.
- `ThreatIntelError`.

## S49 — Attack Methodology (`capri_runtime/attack_methodology.py`)

Dependency-free attack-methodology reference model (ATT&CK-inspired):

- **Kill chain** — `KILL_CHAIN_PHASES` (RECON, INITIAL_ACCESS, EXECUTION,
  PERSISTENCE, PRIVILEGE_ESCALATION, DEFENSE_EVASION, CREDENTIAL_ACCESS,
  COLLECTION, COMMAND_AND_CONTROL, EXFILTRATION, IMPACT);
  `TECHNIQUES` registry mapping techniques to phases.
- **Scenarios** — `AttackStep`/`AttackScenario.add_step` with
  `phases_covered`, `first_phase`, and `is_coherent` (steps must follow
  kill-chain order).
- **Coverage** — `Detection(phase, name, description)`;
  `coverage_for_scenario` → `CoverageReport(covered_phases,
  uncovered_phases, coverage_ratio, gaps)` — coverage measured over the
  phases the attack actually uses; `best_detection_for_phase`.
- `AttackMethodologyError`.

## S50 — Secure Coding (`capri_runtime/secure_coding.py`)

Dependency-free secure-coding reference model:

- **Output encoding** — `encode_html`, `encode_js`, `encode_url`,
  `encode_sql_literal`.
- **Parameterized queries** — `detect_raw_query` flags string
  concatenation, f-strings, %-format and `.format` in execute calls;
  `is_parameterized` checks for placeholder usage.
- **Access control** — `Role`/`AccessPolicy` (deny-by-default),
  `Resource(id, owner)` with `can_access_resource` ownership checks
  (IDOR defense) and share grants.
- **Dependency safety** — `KnownVulnerability`,
  `scan_dependencies` → `DependencyScan.vulnerable_packages/is_clean`,
  `generate_sbom`.
- `SecureCodingError`.

## S51 — Cloud Security (`capri_runtime/cloud_security.py`)

Dependency-free cloud-security reference model:

- **IAM** — `IAMStatement(effect, actions, resources, conditions)`;
  `IAMPolicy.evaluate` with deny-overrides, wildcard-action and
  prefix-wildcard (`s3:*`) matching, default deny.
- **Resources** — `ResourcePolicy` (public, encryption at rest/in
  transit, versioning) with `is_secure`; `audit_resource` misconfiguration
  detection.
- **Audit** — `find_wildcard_statements` (`*` and `s3:*` prefix);
  `CloudAudit.findings/is_clean` across policies and resources.
- **Encryption context** — `EncryptionContext.matches` on purpose, tenant,
  key scope.
- `CloudSecurityError`.

## S52 — Email Security (`capri_runtime/email_security.py`)

Dependency-free email-security reference model:

- **Authentication** — `AuthResult(protocol, status, detail)`;
  `evaluate_auth` → `EmailAuthReport.is_authenticated` (SPF+DKIM pass)
  and `risk_score` (fail=40, softfail=20, neutral=10).
- **Phishing heuristics** — `analyze_url`/`is_phishing_url`: suspicious
  TLDs, IP-hosted URLs, cleartext HTTP, embedded credentials, punycode
  homographs.
- **Reputation** — `DomainReputation` with score-based classification
  (trusted/neutral/suspicious/malicious), `is_blocked`;
  `ReputationRegistry` with block lookup (unknown = allow).
- `EmailSecurityError`.

## S53 — Zero Trust Architecture (`capri_runtime/zero_trust.py`)

Dependency-free zero-trust reference model:

- **Workloads** — `Workload(name, namespace, identity, posture_ok,
  last_verified)`; `AccessRequest`.
- **Micro-segmentation** — `WorkloadPolicy` with deny-overrides rule
  evaluation (default deny).
- **Device posture** — `DevicePosture.compliant`; `PosturePolicy.check`.
- **Continuous verification** — `VerificationState.needs_verification`
  (re-verify intervals) and `verify` (posture re-check, revokes on
  non-compliance).
- **Zero-trust gate** — `ZeroTrustGate.evaluate` verifies workload
  identity, device posture, session freshness, and policy for every
  request; `Verdict(allowed, reason)`.
- `ZeroTrustError`.

## S54 — Security Training Corpus (`tests/test_security_training.py`)

Third security training corpus in the same form as LL-13/LL-14/LL-15:
13 tests across 5 principle classes tying S48–S53 together.

- **Principle1TriageRequiresMatchability** — full IOC triage flow
  (feed ingest → artifact check → malware classification → CVSS
  severity); cross-report dedupe on merge.
- **Principle2CoverageMeasuredOverPresentStructure** — investment
  targeting via kill-chain coverage gaps; full detection has no gaps.
- **Principle3DenyByDefaultEverywhere** — vulnerability scan
  prioritization, raw-query code-review flagging, IDOR denied by
  ownership.
- **Principle4CloudAndEmailPillars** — least-privilege IAM audit and
  fix; email-auth failure scoring with phishing URLs; reputation
  blocking.
- **Principle5VerificationIsContinuous** — zero-trust end-to-end:
  legitimate requests pass, compromised devices and stale sessions are
  denied.
- Verified: 98 tests across the 7 S48–S54 suites pass
  (threat_intel, attack_methodology, secure_coding, cloud_security,
  email_security, zero_trust, security_training).

## S55 — Malware Analysis (`capri_runtime/malware_analysis.py`)

Dependency-free malware-analysis reference model:

- **Static analysis** — `PEHeader`/`analyze_header`;
  `extract_strings` (printable strings ≥4); `extract_suspicious_imports`
  (CreateProcess, ShellExecute, VirtualAlloc, …); `packer_heuristics`
  (small-file, header entropy).
- **Behavioral analysis** — `BEHAVIOR_KINDS`; `BehaviorEvent`/
  `BehaviorReport` with `kinds()` and weighted `severity_score()`.
- **Classification** — `infer_family` (ransomware/worm/banking_trojan/
  spyware/downloader/rootkit rules, subset matching); `analyze_sample`
  → `AnalysisResult.verdict` (malicious/suspicious/benign).
- `MalwareAnalysisError`.

## S56 — Digital Forensics (`capri_runtime/digital_forensics.py`)

Dependency-free digital-forensics reference model:

- **Evidence** — `EvidenceArtifact(name, source, timestamp, content)`
  with `digest` (SHA-256 integrity).
- **Timeline** — `Timeline`/`reconstruct_timeline`: chronological
  sorting, `gaps()` (windows longer than max_gap), `anomalies()`
  (isolated events vs local density).
- **Chain of custody** — `CustodyTransfer`; `ChainOfCustody` with
  `is_tampered`, `is_complete`, `holder_at`; `verify_chain`.
- **Correlation** — `correlate_events` matches disk/log artifacts by
  timestamp proximity and shared detail.
- `ForensicsError`.

## S57 — Security Metrics & Risk (`capri_runtime/security_metrics.py`)

Dependency-free metrics and quantitative-risk reference model:

- **Metrics** — `mean_time`/`median_time`; `compute_metrics` →
  `MetricsSnapshot` (MTTD/MTTC/MTTR, alert volume, slack).
- **Quantitative risk** — `Asset`; `Risk` with `sle`, `ale`,
  `apply_controls`, `residual_ale`, `treatment`
  (mitigate/accept_with_monitoring/accept).
- **Heat map** — `heat_map_band` (1..5 likelihood x impact →
  critical/high/medium/low).
- **Register** — `RiskRegister.total_ale`, `top_risks`, `band_counts`.
- `MetricsError`.

## S58 — API Security (`capri_runtime/api_security.py`)

Dependency-free API-security reference model:

- **API keys** — `APIKey`/`APIKeyStore.authenticate` (scope check,
  revocation), `APIKeyStore.revoke`.
- **Tokens** — `TokenAuthority` client-credentials issuance with
  scopes and expiry; `validate` (present, unexpired, scoped).
- **Request signing** — `canonical_request`, `sign_request` (HMAC-SHA256);
  `RequestVerifier.verify` with timestamp window and nonce replay
  prevention.
- **Rate limiting** — `RateLimiter` token-bucket admission control.
- **Mass assignment** — `sanitize_body` field allow-listing.
- `APISecurityError`.

## S59 — Supply-Chain Security (`capri_runtime/supply_chain.py`)

Dependency-free supply-chain-security reference model:

- **Provenance** — `PROVENANCE_LEVELS` (SLSA-style 0..3);
  `ArtifactProvenance.accepted` (level ≥2).
- **Pinning** — `DependencySpec`/`is_pinned` (`==x.y.z`);
  `validate_pins`.
- **Signatures** — `sign_artifact`/`verify_signature` (SHA-256 digest +
  HMAC).
- **SBOM** — `SBOMEntry`/`SBOMScan.unpinned/is_clean`.
- **Vendors** — `Vendor` (risk classification, SOC2, provenance,
  `acceptable`); `VendorRegister.unacceptable`.
- `SupplyChainError`.

## S60 — Social Engineering Defense (`capri_runtime/social_engineering.py`)

Dependency-free social-engineering-defense reference model:

- **Pretext analysis** — `Pretext`/`analyze_pretext` → `PretextReport`
  with red flags (unknown domain, urgency, threats, authority
  impersonation, vagueness) and `suspicious`/`risk_score`.
- **BEC detection** — `BECSignals`/`detect_bec` (bec_likely/suspicious/
  benign); `bec_signals_from_message` derives signals from content.
- **Awareness training** — `StaffProfile.susceptibility`;
  `TrainingProgram.train`, `high_risk_staff`, `average_susceptibility`.
- `SocialEngineeringError`.

## S61 — Security & Forensics Training Corpus (`tests/test_security_forensics_training.py`)

Fourth security training corpus in the same form as LL-13/LL-14/
LL-15/LL-16: 16 tests across 5 principle classes tying S55–S60
together.

- **Principle1VerdictNeedsEvidence** — full malware triage (header
  triage → sandbox behavior → family inference → verdict); static
  import/string hints.
- **Principle2IntegrityIsHashingPlusCustody** — reconstructed
  timeline with tamper-evident chain of custody; tampering breaks
  integrity.
- **Principle3RiskIsAPriceNotAFeeling** — SLE/ALE treatment flow with
  control reduction; register prioritization; metrics snapshot; heat
  map ranking.
- **Principle4TrustIsScopedSignedAndTimeLimited** — signed API
  requests with replay prevention; scoped keys; mass-assignment
  defense; pinning, SBOM scans, artifact signatures, provenance,
  vendor acceptance.
- **Principle5PeopleAreATrainableControl** — pretext scoring, BEC
  detection, and training-driven susceptibility reduction.
- Verified: 86 tests across the 7 S55–S61 suites pass
  (malware_analysis, digital_forensics, security_metrics, api_security,
  supply_chain, social_engineering, security_forensics_training).

## S62 — Identity Federation & SSO (`capri_runtime/identity_federation.py`)

Dependency-free identity-federation reference model:

- **Providers & trust** — `Provider(entity_id, realm, kind)`;
  `TrustRegistry.add_trust/is_trusted` (IdP↔SP trust gate).
- **Assertions** — `Assertion(issuer, subject, audience, issued_at,
  expires_at, signature)`; `issue_assertion` (HMAC-signed);
  `validate_assertion` checks signature, trust, audience, and validity
  window (returns subject or raises).
- **SSO** — `SSOService.login/propagate/sp_subject/single_logout` —
  IdP-side sessions propagated to SPs, single logout ends all.
- `FederationError`.

## S63 — Threat Hunting (`capri_runtime/threat_hunting.py`)

Dependency-free threat-hunting reference model:

- **Telemetry** — `TelemetryEvent`/`TelemetryCorpus` with `by_source`.
- **Hypotheses** — `Hypothesis(title, behavior, source)`;
  `hunt_hypothesis` → `Finding(evidence, confidence)`.
- **Behavioral analytics** — `build_profile` (mean/stdev baseline);
  `score_anomaly` (z-score deviation, `AnomalyReport`).
- **IOC hunting** — `hunt_iocs` reuses threat_intel matching.
- `ThreatHuntingError`.

## S64 — Post-Quantum Cryptography (`capri_runtime/post_quantum.py`)

Dependency-free post-quantum crypto reference model:

- **KEM** — `kem_keygen`/`kem_encaps`/`kem_decaps` over a
  deterministic expansion function.
- **Signatures** — `sig_keygen`/`sig_sign`/`sig_verify` (HMAC
  hash-and-sign).
- **Hybrid exchange** — `HybridPeer`, `hybrid_initiator`,
  `hybrid_responder` — classical ECDH contribution + PQ KEM
  contribution combined into `HybridKeyExchange.shared_secret`.
- **Classical** — `classical_keygen`; commutative `derive_shared`
  (both sides agree).
- `PostQuantumError`.

## S65 — Reverse Engineering (`capri_runtime/reverse_engineering.py`)

Dependency-free reverse-engineering reference model:

- **Disassembly** — `Instruction`/`Disassembly`; `disassemble` parses
  text lines.
- **Control flow** — `Block`; `ControlFlowGraph` with
  `successors/predecessors/reachable/is_cyclic`.
- **Call graph** — `Function`/`CallGraph` with transitive
  `all_callees`.
- **IR heuristics** — `extract_constants`, `find_call_targets`,
  `detect_anti_analysis` (self-checks, delays, comparison density).
- `ReverseEngineeringError`.

## S66 — DevSecOps (`capri_runtime/devsecops.py`)

Dependency-free DevSecOps reference model:

- **Pipeline gates** — `Gate(name, blocking)`; `Pipeline.evaluate` +
  `status`; `run_pipeline`.
- **Secrets detection** — `scan_secrets` (AWS keys, GitHub/Slack
  tokens, private keys, password assignments).
- **IaC scanning** — `scan_iac` (public exposure, encryption disabled,
  wildcard principals, open CIDRs).
- **Deployment approval** — `Change`/`DeploymentGate`
  (classification-based approval policy).
- `DevSecOpsError`.

## S67 — Attack-Technique Modeling (`capri_runtime/attack_techniques.py`)

Dependency-free defensive attack-technique reference model:

- **Scan detection** — `PortProbe`/`ScanDetector.scan_sources`,
  `scanned_ports`.
- **Injection classification** — `classify_input` → `InjectionVerdict`
  (sql/command/ldap/clean).
- **Escalation** — `Principal`/`find_escalation_paths`/
  `can_escalate`.
- **MITM detection** — `Session`/`MITMDetector.verify`
  (ok/tampered/unknown).
- **Evasion** — `EVASION_TECHNIQUES`, `EvasionProfile`,
  `classify_evasion`.
- `AttackTechniqueError`.

## S68 — Security Advanced Training Corpus (`tests/test_security_advanced_training.py`)

Fifth security training corpus in the same form as LL-13…LL-17: 18
tests across 6 principle classes tying S62–S67 together.

- **Principle1TrustIsValidatedAtTheConsumer** — full SSO flow with
  assertion validation; rogue issuer rejected.
- **Principle2HuntingIsEvidenceAgainstABaseline** — hypothesis hunts,
  baseline-deviation anomaly scoring, IOC hunts.
- **Principle3QuantumResistanceIsAdditive** — hybrid key exchange
  agreement; classical agreement; PQ signatures.
- **Principle4StructureProvesBehavior** — CFG cycle/reachability;
  anti-analysis flags; constant extraction.
- **Principle5DeliveryIsAGateSequence** — pipeline gates, secrets
  detection, IaC scanning, deployment approvals.
- **Principle6AttackModelsAreDetectors** — scan detection, injection
  classification, escalation paths, MITM tamper detection.
- Verified: 73 tests across the 7 S62–S68 suites pass
  (identity_federation, threat_hunting, post_quantum, reverse_engineering,
  devsecops, attack_techniques, security_advanced_training).

## S69 — Cryptanalysis (`capri_runtime/cryptanalysis.py`)

Dependency-free statistical cryptanalysis toolkit:

- **Frequency analysis** — `ENGLISH_FREQUENCY`, `letter_frequencies`,
  `frequency_score` (Pearson correlation vs English letter
  distribution, 0..1).
- **Cipher classification** — `classify_cipher` → `CipherVerdict`
  (substitution/transposition/stream/unknown from frequency
  signature).
- **Padding-oracle detection** — `OracleResponse`,
  `PaddingOracleDetector.observe` (vulnerable when both accepted and
  rejected outcomes are observed).
- **Randomness testing** — `chi_square` (uniformity), `runs_test`
  (long-run detection), `test_randomness` → `RandomnessReport`
  (looks_random when chi < 500 and long runs ≤ 5).
- **Linear cryptanalysis** — `ApproximationTable.add`,
  `best_linear_approximation`, `trail_strength`.
- `CryptanalysisError`.

## S70 — Network Forensics (`capri_runtime/network_forensics.py`)

Dependency-free packet-capture forensics toolkit:

- **Capture model** — `Packet` (bidirectional `flow` key),
  `PacketCapture.add/by_protocol/payloads`.
- **Layered decoding** — `decode_packet` → `DecodedLayer` list
  (link/network/transport, plus DNS and HTTP application layers).
- **Flow statistics** — `build_flow_stats` → `FlowStats`
  (packets, bytes, duration, rate).
- **Traffic anomaly analysis** — `analyze_traffic` →
  `AnomalyReport` (beaconing via interval-spread, scan-like sources
  via destination-port breadth).
- **Flow reconstruction** — `reconstruct_flows` → `FlowTimeline`
  with `summary`.
- `NetworkForensicsError`.

## S71 — Compliance Frameworks (`capri_runtime/compliance.py`)

Dependency-free control-catalog gap-analysis toolkit:

- **Control catalogs** — `Control` (status implemented/partial/
  missing, fractional coverage weight 1.0/0.5/0.0), `ControlCatalog`
  (`coverage_ratio`, `gaps`, `implemented`).
- **Frameworks** — `Framework`/`FRAMEWORKS` (NIST-800-53, ISO-27001,
  SOC2).
- **Cross-framework mapping** — `FrameworkMap.add_mapping(source_id,
  framework, target_id)` / `map(source_id, framework)`.
- **Gap analysis** — `analyze_gaps` → `GapReport` (status verdicts
  compliant/substantially_compliant/partial/non_compliant,
  `prioritized_gaps` missing-first).
- **Family coverage** — `coverage_by_family`.
- `ComplianceError`.

## S72 — Privacy Engineering (`capri_runtime/privacy_engineering.py`)

Dependency-free k-anonymity and DPIA toolkit:

- **Data classification** — `DataField`, `SENSITIVITY_LEVELS`,
  `classification_policy` (per-sensitivity handling rules).
- **k-anonymity** — `Record`, `AnonymizedSet` (`k`, `is_k_anonymous`),
  `generalize`, `k_anonymize`.
- **Reidentification risk** — `reidentification_risk` →
  `ReidentificationRisk` (low k ≥ 10, medium k ≥ 3, else high).
- **DPIA** — `ProcessingActivity`, `DPIAReport` (score from
  sensitivity × scale × personal-data factor, `requires_mitigation`
  at score ≥ 12, `mitigations`).
- `PrivacyError`.

## S73 — Wireless Security (`capri_runtime/wireless_security.py`)

Dependency-free Wi-Fi security analysis toolkit:

- **Access points** — `AccessPoint` (`secured`, `strong_encryption` =
  WPA2/WPA3 + CCMP), `NetworkInventory.known`.
- **Handshake capture** — `HandshakeMessage`, `HandshakeTrace`
  (`complete` when all four EAPOL phases appear in order),
  `HANDSHAKE_PHASES`.
- **Rogue AP detection** — `RogueDetector.observe`, `rogue_aps`,
  `open_rogue_aps` (unknown BSSID or SSID mismatch).
- **Deauthentication DoS** — `ManagementFrame`,
  `detect_deauth_storm` → `DosReport` (storm, frames, target).
- `ssid_sanitize`, `WirelessSecurityError`.

## S74 — Hardware & Firmware Security (`capri_runtime/hardware_security.py`)

Dependency-free hardware-attestation toolkit:

- **Secure boot** — `BootStage`, `SecureBootChain.add_stage` /
  `verify(keys)` (HMAC-signed stage chain from root key; returns
  failed stages).
- **TPM** — `TPMState.extend_pcr` (hash-chain PCR extension),
  `add_key`, `sign_with_key`.
- **Attestation quotes** — `AttestationQuote`, `make_quote` /
  `verify_quote` (PCR snapshot + nonce + signature).
- **Firmware rollback protection** — `FirmwareImage` (digest +
  signature), `FirmwareStore.add_image` (HMAC verification,
  minimum-version rollback rejection), `accepts_update`.
- `HardwareSecurityError`.

**Principles (LL-19):** Distributions are fingerprints; forensics is
reconstruction before interpretation; coverage is fractional and
summed; reidentification risk is group-size driven; wireless trust is
phase and origin bound; attestation is a chain of proof.

- Verified: 60 tests across the 6 S69–S74 suites pass
  (cryptanalysis, network_forensics, compliance, privacy_engineering,
  wireless_security, hardware_security).

## S75 — Mobile Security (`capri_runtime/mobile_security.py`)

Dependency-free mobile-security toolkit:

- **Permissions** — `DANGEROUS_PERMISSIONS`/`BENIGN_PERMISSIONS`,
  `classify_permission` → `PermissionRisk`, `Permission`.
- **App review** — `AppManifest` (permissions, signature, network
  capability), `review_app` → `RiskAssessment`.
- **Permission policy** — `PermissionPolicy.allows/violations`.
- **Device risk** — `DeviceSignal`, `assess_device_risk`
  (jailbreak/root → critical, encryption, patches, screen lock).
- **Mobile threat defense** — `MobileThreatDefense.assess_device/
  assess_app/flagged_apps`.
- **BYOD** — `BYODProfile.compliant`, `BYODPolicy.evaluate`.
- **Malicious-app detection** — `SUSPICIOUS_COMBOS`,
  `detect_malicious_app` → `MaliciousAppVerdict`.

## S76 — OT/ICS Security (`capri_runtime/ot_security.py`)

Dependency-free operational-technology security toolkit:

- **Devices & protocols** — `OTDevice` (PLC/RTU/DCS/HMI),
  `OTFunctionCode` (read/write/admin), `OTMessage`.
- **Segmentation** — `Zone`, `Conduit`, `SegmentationModel`
  (zone lookup, cross-zone violations, Purdue levels).
- **Command enforcement** — `OTPolicy` (function allowlists,
  read-only mode, per-device rate limits), `enforce_command` →
  `OTVerdict`.
- **Traffic anomalies** — `analyze_ot_traffic` → `OTAnomalyReport`
  (write bursts, segmentation violations, policy failures).
- `OTSecurityError`.

## S77 — AI/ML Security (`capri_runtime/ai_security.py`)

Dependency-free AI/ML security toolkit:

- **Prompt injection** — `detect_prompt_injection` →
  `InjectionVerdict` (override phrasing, role tags, tag smuggling).
- **Sanitization** — `sanitize_prompt` (delimiter stripping).
- **Output filtering** — `check_output` → `OutputVerdict` (attack
  instructions, exploit snippets, leaked secrets).
- **Request abuse** — `AbuseCategory`, `classify_request`
  (recon/weaponization/exploitation/exfil/disinformation).
- **Data poisoning** — `detect_poisoning` → `PoisoningVerdict`
  (label flips, unknown labels, injection markers).
- **Model supply chain** — `ModelProvenance`,
  `check_model_provenance` (signed + version-pinned).
- `AISecurityError`.

## S78 — Container & Kubernetes Security (`capri_runtime/container_security.py`)

Dependency-free cloud-native security toolkit:

- **Image inspection** — `ContainerImage`, `inspect_image` →
  `ImageVerdict` (mutable tags, digests, root, capabilities, secrets).
- **Runtime inspection** — `PodSpec`, `inspect_runtime` →
  `RuntimeVerdict` (privileged, host namespaces, host-path mounts).
- **RBAC** — `RBACRole`, `RoleBinding`, `Subject`, `RBACModel.can`.
- **Network policy** — `NetworkPolicyRule`, `NetworkPolicyModel`,
  `check_network` → `NetworkVerdict`.
- **Pod posture** — `score_pod` → `PodPosture`.
- `ContainerSecurityError`.

## S79 — GRC Workflows (`capri_runtime/grc.py`)

Dependency-free governance/risk/compliance workflow toolkit:

- **Risk register** — `risk_score` (likelihood × impact), `Risk`,
  `Treatment` (accept/mitigate/transfer/avoid), `RiskRegister`
  (`highest`, `by_level`, `summary`).
- **Control testing** — `ControlTest`, `ControlTesting` (coverage,
  `failing_controls`).
- **Audit calendar** — `AuditEvent`, `AuditCalendar` (overdue,
  evidence-due, `completion_rate`).
- **Policy registry** — `Policy` (review cycle), `PolicyRegistry`
  (`due_for_review`).
- **Issue tracker** — `Issue`, `IssueTracker` (open, overdue,
  `resolution_rate`).
- `GRCError`.

**Principles (LL-20):** Trust surfaces are classified then enforced;
posture is the sum of signals; allowlists beat default-open; abuse is
pattern-classified; governance is measurable lifecycle.

- Verified: 64 tests across the 5 S75–S79 suites pass
  (mobile_security, ot_security, ai_security, container_security,
  grc).

## S80 — Detection Engineering / SIEM (`capri_runtime/detection_engineering.py`)

Dependency-free detection-engineering toolkit:

- **Log model** — `LogEvent`, `LogSource`, `extract_field` (dotted paths).
- **Detection rules** — `DetectionRule` (pattern/threshold kinds),
  `RuleVerdict`, `DetectionError`.
- **Correlation** — `CorrelationRule` (ordered sequence within a
  window), `CorrelationMatch`.
- **Alerts** — `Alert`, `AlertTriage` (raise/triage, pending,
  false-positive rate).
- **Engine** — `DetectionEngine` (process, threshold_check,
  correlation_check, coverage).

## S81 — Privacy-Enhancing Technologies (`capri_runtime/pets.py`)

Dependency-free PET toolkit:

- **Differential privacy** — `PrivacyBudget` (spend/compose),
  `LaplaceMechanism` (scaled noise), `DPQuery`/`DPResult`.
- **Federated learning** — `FederatedClient`, `FederatedAggregator`
  (trimmed-mean robust aggregation), `UpdateReport`.
- **Membership inference** — `check_membership_inference` →
  `MembershipVerdict`.
- **Trade-off** — `anonymization_tradeoff` → `AnonymizationReport`
  (privacy gain vs utility loss).
- `PETError`, `stable_hash`.

## S82 — Blockchain Security (`capri_runtime/blockchain_security.py`)

Dependency-free blockchain-security toolkit:

- **Wallets** — `Wallet` (deterministic address derivation, signing).
- **Transactions** — `Transaction`, `check_transaction` →
  `TransactionVerdict` (nonce replay, signature, fee).
- **Smart contracts** — `SmartContract`, `audit_contract` →
  `ContractVerdict` (reentrancy, overflow, access control).
- **Consensus** — `ConsensusState`, `evaluate_consensus` →
  `ConsensusVerdict` (51%, selfish mining).
- **Address risk** — `AddressRiskModel`, `score_address` →
  `AddressRisk`.
- `BlockchainError`.

## S83 — Biometric Security (`capri_runtime/biometric_security.py`)

Dependency-free biometric-security toolkit:

- **Templates** — `BiometricTemplate` (salted hash, revocable),
  `match_biometric` → `MatchVerdict`.
- **Systems** — `BiometricSystem` (enroll, authenticate, revoke).
- **Presentation attacks** — `detect_presentation_attack` →
  `PresentationAttackVerdict` (liveness signals).
- **MFA risk** — `MFASignal`, `score_mfa_risk` → `MFARisk`
  (channel trust + context signals).
- `BiometricError`.

## S84 — Quantum Key Distribution (`capri_runtime/qkd_security.py`)

Dependency-free QKD toolkit:

- **BB84** — `BB84Round`, `run_bb84` → `BB84Result` (sifting, key,
  QBER).
- **QBER** — `evaluate_qber` → `QBERReport` (secure/warning/insecure
  thresholds).
- **Eavesdropper** — `Eavesdropper` (intercept-resend model).
- **Distillation** — `KeyDistillation`, `distill` → `DistilledKey`
  (error correction + privacy amplification).
- `QKDError`.

## S85 — Vulnerability Management (`capri_runtime/vuln_management.py`)

Dependency-free vulnerability-management toolkit:

- **CVSS** — `CVSSVector`, `parse_cvss`, `cvss_score` (CVSS 3.1
  base formula), `severity_for`, `Severity`.
- **Vulnerabilities** — `Vulnerability` (score/severity properties).
- **Exposure** — `Asset`, `Exposure` (risk score/level from CVSS ×
  asset exposure).
- **Remediation** — `RemediationSLA`, `RemediationVerdict`
  (compliance, breach), `VulnManager` (register, assign, prioritize,
  check_sla, resolve, breach_report, remediation_rate).
- `VulnError`.

**Principles (LL-21):** Detection is a pipeline of classified signals;
privacy is a budgeted resource; crypto-economic trust is layered;
identity is template-bound and revocable; quantum security is measured
by error statistics; risk is quantified before it is managed.

- Verified: 75 tests across the 6 S80–S85 suites pass
  (detection_engineering, pets, blockchain_security,
  biometric_security, qkd_security, vuln_management).

## S86 — DNS Security (`capri_runtime/dns_security.py`)

Dependency-free DNS-security toolkit:

- **Zone model** — `DNSRecord` (A/AAAA/CNAME/MX/TXT/NS/SOA/PTR/SRV/
  DNSKEY/RRSIG/DS), `DNSZone` (by_type, find).
- **DNSSEC** — `validate_dnssec` → `DNSSECVerdict`
  (secure/insecure/bogus via DNSKEY + RRSIG chain and trust anchor).
- **Traffic analysis** — `DNSQuery`, `QueryLog`,
  `analyze_dns_traffic` → `DNSAnomalyReport` (high-entropy subdomain,
  encoded subdomain, NXDOMAIN flood, suspicious query type).
- **Zone transfer** — `check_zone_transfer` → `ZoneTransferVerdict`
  (allowlist / wildcard / requester checks).
- `DNSSecurityError`.

## S87 — PKI & Certificate Management (`capri_runtime/pki_security.py`)

Dependency-free PKI toolkit:

- **Certificates** — `Certificate` (subject/issuer/validity/key usage/
  signature, validity checks).
- **Chains** — `build_chain` (leaf → anchor assembly),
  `validate_chain` → `ChainVerdict` (anchor trust, signature
  verification, validity, revocation).
- **Trust** — `TrustAnchor`, `TrustStore`.
- **Revocation** — `RevocationChecker` (CRL / OCSP-style),
  `RevocationStatus`.
- **Pinning** — `check_pinning` → `PinVerdict` (SPKI-style pins).
- `PKIError`.

## S88 — Secure Messaging (`capri_runtime/secure_messaging.py`)

Dependency-free secure-messaging toolkit:

- **Key agreement** — `IdentityKey`, `PreKey`, `X3DHAgreement` →
  `DHResult` (signed/one-time prekey handling, signature checks).
- **Ratchet** — `RatchetChain` (root → chain → message keys with
  rotation), `MessageKey`.
- **Messages** — `encrypt_message` / `decrypt_message` →
  `EncryptedMessage`, `MessageVerdict` (HMAC tags, counter checks).
- **Sender keys** — `SenderKeyState`, `SenderKeyDistribution`
  (re-keying, group coverage).
- `SecureMessagingError`.

## S89 — Endpoint Security / EDR (`capri_runtime/endpoint_security.py`)

Dependency-free endpoint-security toolkit:

- **Process model** — `Process`, `ProcessTree` (path, children).
- **Persistence** — `PersistenceItem`, `PersistenceMechanism`,
  `PersistenceDetector` (registry/scheduled-task/service/startup/
  cron).
- **Behavior** — `BehaviorEvent`, `analyze_behavior` →
  `BehaviorVerdict` (injection, credential access, suspicious
  parents, defense evasion, lateral movement).
- **Hooking** — `HookingSignal`, `detect_hooking` → `HookingVerdict`
  (API-hook, DLL-injection, inline-patch detection).
- **Assessment** — `EndpointAssessment`, `score_endpoint`.
- `EndpointError`.

## S90 — Fuzzing & Security Testing (`capri_runtime/fuzzing_security.py`)

Dependency-free fuzzing toolkit:

- **Mutation** — `mutate`, `MutationEngine` (bit/byte flips,
  inserts, deletes, boundary values).
- **Coverage** — `CoverageTracker` (hits, coverage ratio,
  interesting locations).
- **Campaign** — `FuzzingCampaign` (seeds, runs, crash detection,
  corpus growth, `campaign_report`), `FuzzResult`.
- **Triage** — `CrashVerdict` (reproducible, crash/hang/timeout).
- `FuzzingError`.

## S91 — Secrets Management & Privileged Access (`capri_runtime/secrets_management.py`)

Dependency-free secrets/PAM toolkit:

- **Vault** — `Vault` (encryption at rest, store/retrieve/rotate/
  revoke/destroy, access logging, audit findings), `Secret`,
  `SecretStatus`.
- **JIT access** — `JITPolicy`, `JITGrant`, `AccessRequest`,
  `evaluate_request` → `AccessRequestVerdict`,
  `AccessRequestTracker` (request/approve/grant/expiry).
- **Exposure** — `detect_exposed_secret` → `ExposureVerdict`
  (AWS keys, API keys, GitHub tokens, passwords, private keys).
- `SecretsError`, `AccessLogEntry`.

**Principles (LL-22):** DNS is a trust chain, not a lookup; PKI is
chain composition plus policy; secure messaging is key agreement plus
ratcheting; endpoint security is behavior over state; fuzzing is a
coverage-guided search; secrets and privilege are time-boxed,
auditable grants.

- Verified: 70 tests across the 6 S86–S91 suites pass
  (dns_security, pki_security, secure_messaging, endpoint_security,
  fuzzing_security, secrets_management).

## S92 — Risk Quantification (`capri_runtime/risk_quantification.py`)

Dependency-free quantitative-risk toolkit:

- **Distributions** — `Distribution` (expected value, tail
  probability).
- **Loss events** — `LossEvent` (frequency × magnitude × exposure
  factor → annualized loss), `LossMagnitude` (direct/indirect).
- **Quantification** — `RiskQuantifier` (aggregate annual loss,
  correlated aggregation, top events).
- **Appetite** — `RiskAppetite` (threshold, breach amount),
  `RiskPool`, `evaluate_risk` → `RiskDecision`.
- `RiskQuantError`.

## S93 — Data Loss Prevention (`capri_runtime/data_loss_prevention.py`)

Dependency-free DLP toolkit:

- **Classification** — `classify_text` → `DataClass` (PII, PCI,
  secrets via pattern detection).
- **Policies** — `DLPPolicy`, `DLPRule` (channel + data class +
  action), `PolicyEngine` → `PolicyVerdict` (block/encrypt/warn/
  log, channel-scoped, strongest action wins).
- **Exfiltration** — `ExfiltrationEvent`, `ExfiltrationDetector`
  (volume-threshold detection, totals).
- **Incidents** — `DLPIncident`, `DLPIncidentTracker` (report,
  severity, resolve, verdict-to-incident).
- `DLPError`.

## S94 — Policy as Code (`capri_runtime/policy_as_code.py`)

Dependency-free policy-as-code toolkit:

- **Policy model** — `Rule` (allow/deny/warn, resource pattern,
  conditions), `PolicyStatement`, `PolicyDocument` (versioned),
  `PolicySet`.
- **Evaluation** — `PolicyEngine` → `PolicyVerdict` (deny-first
  evaluation, no-match fallback), `EvaluationContext`.
- **Drift** — `DriftDetector` → `PolicyDrift` (rule-added/
  rule-removed between expected and effective sets).
- **Coverage** — `CoverageAnalyzer` → `CoverageReport` (covered/
  uncovered resources, ratio).
- `PolicyError`.

## S95 — Insider Threat (`capri_runtime/insider_threat.py`)

Dependency-free insider-threat toolkit:

- **Baselines** — `UserBaseline` (hours, volume, access scope).
- **Detection** — `ActivityEvent`, `InsiderThreatAnalyzer` →
  `BehaviorAnomaly` (off-hours, volume-spike, mass-download,
  sensitive-access).
- **Risk** — `RiskFactor`, `risk_score`, `risk_level` (low/medium/
  high/critical), `assess_insider` → `InsiderRiskAssessment`.
- **Profiles** — `InsiderProfile` (anomalies, factors, persona).
- `InsiderError`, `InsiderRiskLevel`.

## S96 — Business Continuity & Disaster Recovery (`capri_runtime/business_continuity.py`)

Dependency-free BCP/DR toolkit:

- **Services** — `Service` (criticality, RTO/RPO).
- **Dependencies** — `DependencyGraph` (add_dependency,
  topological_order with cycle detection, dependents).
- **Plans** — `RecoveryStep`, `RecoveryPlan` (ordered steps),
  `RecoveryPlanSet` (plans + objectives + graph).
- **Validation** — `validate_plans` → `PlanValidation` (missing
  plans, RTO breaches, cycles).
- **Simulation** — `RecoverySimulation` (dependency-ordered
  stepping, per-service recovery times), `simulate_recovery` →
  `SimulationResult` (meets-objectives report).
- `BCError`, `Objective`.

## S97 — Client-Side / Browser Security (`capri_runtime/client_side_security.py`)

Dependency-free client-side-security toolkit:

- **CSP** — `CSPDirective`, `CSPPolicy`, `evaluate_csp` →
  `CSPVerdict` (directive resolution, self/inline/wildcard checks).
- **Sandbox** — `SandboxFlags`, `check_sandbox` → `SandboxVerdict`
  (fully-sandboxed, escape-risk combination).
- **Storage** — `WebStorage`, `evaluate_storage` → `StorageVerdict`
  (localStorage persistence risk).
- **Framing** — `FramingPolicy`, `check_framing` → `FramingVerdict`
  (X-Frame-Options, origin allowlist).
- **DOM** — `analyze_dom` → `DomAnalysis` (dangerous sink +
  untrusted source flow detection).
- **Scripts** — `ScriptTrust`, `evaluate_scripts` → `ScriptVerdict`
  (origin allowlist + SRI verification).
- `ClientSideError`.

**Principles (LL-23):** Quantified risk is loss events times
exposure; DLP is classification plus channel control; policy as code
is rules plus evaluation plus drift; insider threat is baseline
deviation; business continuity is dependencies plus objectives;
client-side security is content policy plus trust boundaries.

- Verified: 71 tests across the 6 S92–S97 suites pass
  (risk_quantification, data_loss_prevention, policy_as_code,
  insider_threat, business_continuity, client_side_security).

## S98 — Network Access Control (`capri_runtime/network_access_control.py`)

Dependency-free NAC toolkit:

- **Posture** — `PostureSignal`, `DevicePosture` (weighted posture
  score, failed signals).
- **Decisions** — `NACEngine` → `NACDecision` (allow/deny/quarantine
  from posture vs segment policy).
- **Segments** — `Segment`, `SegmentPolicy` (min posture, allowed
  device types).
- **Sessions** — `AccessSession`, `NACSessionManager` (admit,
  revoke, revoke-device).
- `NACError`.

## S99 — Web Application Firewall (`capri_runtime/web_application_firewall.py`)

Dependency-free WAF toolkit:

- **Requests** — `HTTPRequest` (method/path/query/headers/body,
  concatenated for matching).
- **Rules** — `WAFRule` (signature + action), `WAFRuleSet`,
  `default_rule_set` (SQLi, XSS, traversal, injection, scanners).
- **Evaluation** — `WAFEngine` → `WAFVerdict` (block/log/allow,
  matched rules, attack classes).
- **Bypass** — `detect_bypass` → `BypassVerdict` (double-encoding,
  case-variation, encoding-variant signals).
- `WAFError`.

## S100 — Breach & Attack Simulation (`capri_runtime/attack_simulation.py`)

Dependency-free BAS toolkit:

- **Models** — `AttackTechnique` (prerequisites, impact),
  `AttackStep`, `Control` (detects/prevents technique classes).
- **Simulation** — `AttackSimulation` (step execution, detection/
  prevention attribution, success, detection coverage).
- **Campaigns** — `Campaign`, `SimulationReport` (control efficacy,
  validated controls, summary).
- `AttackSimulationError`, `StepResult`.

## S101 — Identity Governance (`capri_runtime/identity_governance.py`)

Dependency-free IGA toolkit:

- **Entitlements** — `Entitlement`, `Role`, `RoleMiner` (shared
  pattern mining, candidate roles).
- **Certifications** — `AccessCertification`, `CertificationItem`,
  `CertificationCampaign` (approve/revoke items, verdicts).
- **SoD** — `SodRule`, `SodChecker` → `SodViolation` (conflicting
  permission pairs).
- **Analysis** — `OrphanAccount`, `IGAAnalyzer` → `IGAFinding`
  (orphan/excessive-access detection, findings).
- `IGAError`.

## S102 — Threat Surface Management (`capri_runtime/threat_surface.py`)

Dependency-free TSM toolkit:

- **Inventory** — `Asset`, `AssetInventory` (dedup, merge, by-kind).
- **Exposure** — `ExposureFactor`, `ExposureAssessor` →
  `AssetExposure` (weighted factor scoring, levels).
- **Reduction** — `RemediationAction`, `SurfaceReduction` (before/
  after measurement, percent).
- **Management** — `ThreatSurfaceManager` (discover, total exposure,
  top exposed, apply_remediation, surface_delta).
- `TSMError`.

## S103 — Attack Path Analysis (`capri_runtime/attack_path.py`)

Dependency-free attack-path toolkit:

- **Graphs** — `AttackNode` (value, compromise cost), `AttackGraph`
  (nodes + edges).
- **Reachability** — `is_reachable`, `all_paths` (BFS reachability,
  simple-path enumeration), `PathVerdict`.
- **Blast radius** — `blast_radius` → `BlastRadius` (downstream
  affected set, total value).
- **Critical paths** — `AttackPath` (risk = value weight / cost),
  `CriticalPathFinder` (shortest cost-weighted paths, ranked
  critical paths).
- `AttackPathError`.

**Principles (LL-24):** NAC is posture plus policy; a WAF is a
signature engine plus a bypass detector; attack simulation validates
controls, not just configs; identity governance is entitlements plus
review; threat surface is inventory plus exposure plus reduction;
attack paths are reachability plus value.

- Verified: 60 tests across the 6 S98–S103 suites pass
  (network_access_control, web_application_firewall,
  attack_simulation, identity_governance, threat_surface,
  attack_path).

## S104 — Security Awareness & Human Factors (`capri_runtime/security_awareness.py`)

Dependency-free awareness toolkit:

- **Susceptibility** — `UserSusceptibility` (click/report rates,
  training state).
- **Training** — `TrainingModule`, `TrainingAssignment`,
  `TrainingCampaign` (completion, overdue tracking).
- **Reinforcement** — `ReinforcementSchedule` (spaced reinforcement).
- **Human risk** — `HumanRiskScorer` → `HumanRiskAssessment`
  (click/report/training/recency scoring, levels).
- **Cohorts** — `CohortMetrics`, `cohort_metrics`.
- `AwarenessError`.

## S105 — Crypto Agility & Algorithm Lifecycle (`capri_runtime/crypto_agility.py`)

Dependency-free crypto-agility toolkit:

- **Registry** — `Algorithm`, `AlgorithmStatus`, `AlgorithmRegistry`,
  `default_registry` (approved/transitional/deprecated/forbidden).
- **Usage** — `AlgorithmUsage`, `UsageScan` (forbidden/deprecated/
  unknown classification).
- **Migration** — `MigrationAssessor` → `MigrationScore` (penalty
  scoring, levels).
- **Policy** — `evaluate_policy` → `PolicyVerdict`, `HybridMode`.
- `CryptoAgilityError`.

## S106 — SOAR / Security Orchestration (`capri_runtime/soar_playbooks.py`)

Dependency-free SOAR toolkit:

- **Playbooks** — `Task` (action, dependencies), `Playbook`
  (versioned, dependency-ordered task graphs).
- **Triggers** — `PlaybookTrigger` (event/schedule).
- **Execution** — `PlaybookExecutor` → `PlaybookRun` (ordered
  execution, state tracking, failure handling), `TaskState`.
- **Summaries** — `RunResult`, `summarize_run`.
- `SOARError`.

## S107 — Third-Party / Vendor Risk (`capri_runtime/vendor_risk.py`)

Dependency-free vendor-risk toolkit:

- **Vendors** — `Vendor` (criticality, data access).
- **Assessments** — `AssessmentQuestion`, `VendorAssessment`,
  `score_assessment` → `AssessmentVerdict` (weighted scoring,
  missing-required penalty).
- **Questionnaires** — `QuestionnaireTemplate`,
  `QuestionnaireResponse` (completion).
- **Contracts** — `ContractClause`, `ContractCheck`.
- **Composite** — `VendorRiskManager` → `VendorRiskScore` (assessment
  + criticality + contract clauses).
- `VendorRiskError`.

## S108 — Cyber Insurance & Risk Transfer (`capri_runtime/cyber_insurance.py`)

Dependency-free cyber-insurance toolkit:

- **Policies** — `CoveragePart` (limit, sublimit), `CyberPolicy`
  (aggregate limit, deductible, retention, parts, erosion).
- **Claims** — `ClaimType`, `ClaimScenario`, `PolicyEvaluator` →
  `ClaimPayout` (sublimit caps, deductible, aggregate bounds).
- **Aggregation** — `AggregateLimit` (erosion tracking).
- **Gaps** — `GapAnalysis`, `analyze_gaps` (exposure vs coverage).
- `InsuranceError`.

## S109 — Serverless / Cloud-Function Security (`capri_runtime/serverless_security.py`)

Dependency-free serverless-security toolkit:

- **Functions** — `ServerlessFunction` (runtime, timeout, exposure
  flags, permissions, triggers, image size).
- **Permissions** — `FunctionPermission` (read/write actions).
- **Triggers** — `EventTrigger`, `evaluate_trigger` →
  `TriggerVerdict` (source trust, payload validation).
- **Risk** — `score_function` → `FunctionRisk` (config-factor
  scoring, levels).
- **Hardening** — `HardeningAction`, `HardeningPlan`
  (factor-derived recommendations).
- `ServerlessError`.

**Principles (LL-25):** Human risk is measurable behavior; crypto
agility is lifecycle management; SOAR playbooks are dependency-
ordered task graphs; vendor risk is composite scoring; cyber
insurance is coverage arithmetic; serverless risk is configuration
surface.

- Verified: 54 tests across the 6 S104–S109 suites pass
  (security_awareness, crypto_agility, soar_playbooks, vendor_risk,
  cyber_insurance, serverless_security).

## S110 — Physical Security (`capri_runtime/physical_security.py`)

Dependency-free physical-security toolkit:

- **Zones & badges** — `AccessZone`, `Badge` (permissions, expiry),
  `ZoneGuard` → `AccessDecision`.
- **Events** — `AccessEvent` (door events).
- **Tailgating** — `detect_tailgating` → `TailgatingVerdict`.
- **Environment** — `EnvironmentalSensor`,
  `EnvironmentalMonitor` (threshold alerts).
- **Risk** — `score_physical_risk` → `PhysicalRiskAssessment`.
- `PhysicalSecurityError`.

## S111 — Secure SDLC (`capri_runtime/secure_sdlc.py`)

Dependency-free secure-SDLC toolkit:

- **Phases & gates** — `SDLCPhase`, `SecurityCheck`, `PhaseGate`
  (required-check gating).
- **Projects** — `SDLCProject` (gates, reviews, vulns, completed
  checks).
- **Reviews** — `SecurityReview`, `ReviewFinding` (open findings).
- **Vulnerabilities** — `VulnerabilityRecord` (resolve states).
- **Release** — `evaluate_release` → `ReleaseReadiness` (gates,
  critical findings, open vulns).
- `SDLCError`.

## S112 — Data Tokenization (`capri_runtime/tokenization.py`)

Dependency-free tokenization toolkit:

- **Vault** — `TokenVault` (master-keyed token↔hash mappings,
  revoke, rotate).
- **Engine** — `TokenizationEngine` (tokenize/detokenize), `Token`.
- **Format-preserving** — `FormatSpec`,
  `format_preserving_token` (length/pattern-preserving tokens).
- **Masking** — `MaskPolicy`, `mask_value`.
- **Re-identification** — `evaluate_reidentification` →
  `ReidentificationRisk`.
- `TokenizationError`.

## S113 — Log Integrity & Tamper-Evident Audit (`capri_runtime/log_integrity.py`)

Dependency-free log-integrity toolkit:

- **Chains** — `LogEntry`, `HashChainLog`, `verify_chain` →
  `ChainVerdict` (tamper/insert detection).
- **Merkle** — `MerkleTree`, `verify_merkle` → `MerkleVerdict`.
- **Retention** — `RetentionPolicy`, `LogStore` (pruning).
- **Replay** — `detect_replay` → `ReplayVerdict`.
- `LogIntegrityError`.

## S114 — Network Traffic Analysis (`capri_runtime/traffic_analysis.py`)

Dependency-free NTA toolkit:

- **Flows** — `Flow`, `FlowLog` (bidirectional flow records).
- **Beaconing** — `detect_beaconing` → `BeaconingVerdict`
  (regular-interval C2 signaling).
- **Volume** — `detect_volume_anomalies` → `VolumeAnomaly`.
- **Protocol** — `detect_protocol_anomalies` → `ProtocolAnomaly`.
- **Risk** — `score_flow_risk` → `FlowRiskAssessment`.
- `TrafficAnalysisError`.

## S115 — SOC Modeling & Escalation (`capri_runtime/soc_modeling.py`)

Dependency-free SOC-operations toolkit:

- **Schedules** — `Analyst`, `Shift`, `SOCSchedule` (coverage
  windows).
- **Coverage** — `analyze_coverage` → `CoverageGap`.
- **Escalation** — `Alert`, `EscalationTier`, `EscalationPolicy`
  (tiered severity handling).
- **Routing** — `route_alert` → `RoutingVerdict` (skill + tier
  matching).
- **Metrics** — `compute_metrics` → `SOCMetrics` (coverage,
  escalations, load).
- `SOCModelingError`.

**Principles (LL-26):** Physical security is access control at the
door; secure SDLC is phase-gated risk; tokenization is substitution
with control; log integrity is verifiable history; traffic analysis
is behavioral pattern-matching; SOC modeling is resource-constrained
coverage.

- Verified: 75 tests across the 6 S110–S115 suites pass
  (physical_security, secure_sdlc, tokenization, log_integrity,
  traffic_analysis, soc_modeling).


## S116 — Database Security (`capri_runtime/database_security.py`)

Dependency-free database-security toolkit:

- **Privileges** — `Privilege`, `DatabaseRole`, `Grant`, `Database`
  (privilege checks via grants).
- **Injection** — `check_injection` → `InjectionVerdict` (keyword
  and construct detection).
- **Sensitive columns** — `SensitiveColumn`, `DatabaseGuard` →
  `AccessVerdict` (masking, access logging).
- **Query risk** — `score_query` → `QueryRisk`.
- `DatabaseSecurityError`.

## S117 — IoT Security (`capri_runtime/iot_security.py`)

Dependency-free IoT-security toolkit:

- **Devices** — `IoTDevice`, `DeviceRegistry` (inventory).
- **Updates** — `FirmwareImage`, `UpdatePolicy`,
  `evaluate_update` → `UpdateVerdict` (signature, downgrade,
  minimum-version checks).
- **Protocol** — `ProtocolProfile`, `check_protocol` →
  `ProtocolVerdict` (TLS, topic allowlist).
- **Risk** — `DeviceTelemetry`, `score_device_risk` → `DeviceRisk`.
- `IoTSecurityError`.

## S118 — Cloud Posture Management (`capri_runtime/cloud_posture.py`)

Dependency-free CSPM toolkit:

- **Resources & baselines** — `CloudResource`, `Baseline`
  (required/forbidden config).
- **Drift** — `evaluate_resource` → `PostureFinding` (severity-
  weighted drift).
- **Manager** — `CloudPostureManager` → `PostureScore` (aggregate
  posture, compliant/drifted counts).
- **Exceptions** — `apply_exception` (accepted-risk suppression).
- `CloudPostureError`.

## S119 — Credential Security (`capri_runtime/credential_security.py`)

Dependency-free credential-security toolkit:

- **Strength** — `estimate_strength` → `StrengthAssessment`
  (entropy + composition).
- **Hashes** — `HashPolicy`, `evaluate_hash_policy` → `HashStrength`.
- **Crack time** — `estimate_crack_time` → `CrackTimeEstimate`
  (offline-cracking resistance).
- **Stuffing** — `detect_credential_stuffing` →
  `CredentialStuffingVerdict`.
- **Policy** — `CredentialPolicy`, `enforce_credential_policy` →
  `CredentialVerdict`.
- `CredentialSecurityError`.

## S120 — Security Exercises (`capri_runtime/security_exercises.py`)

Dependency-free exercise-modeling toolkit:

- **Exercises** — `Exercise` (kind, objectives, scenario events),
  `ExerciseObjective`, `ScenarioEvent`.
- **Participation** — `ExerciseParticipant`, `ResponseAction`.
- **Scoring** — `score_exercise` → `ExerciseReport` (objective
  achievement, response latency, after-action findings).
- `ExerciseError`.

## S121 — Secure Web Gateway (`capri_runtime/web_gateway.py`)

Dependency-free SWG toolkit:

- **URLs** — `URL` (domain/path parsing), `URLCategory`.
- **Categorization** — `UrlCategorizer`.
- **Filtering** — `CategoryPolicy`, `UrlFilter` → `FilterVerdict`.
- **Malicious detection** — `detect_malicious_url` →
  `MaliciousUrlVerdict` (phishing, malware, risky TLD,
  typosquatting).
- **Content inspection** — `ContentInspector` → `InspectionVerdict`.
- **Gateway** — `Gateway.check` (filter + malicious + inspection).
- `WebGatewayError`.

**Principles (LL-27):** Database security is privilege and
injection control; IoT security is device lifecycle control; cloud
posture is baseline drift; credential security is cracking
resistance; security exercises are objective measurement; web
gateways are category-driven filtering.

- Verified: 80 tests across the 6 S116–S121 suites pass
  (database_security, iot_security, cloud_posture, credential_security,
  security_exercises, web_gateway).


## S122 — Automotive Security (`capri_runtime/automotive_security.py`)

Dependency-free automotive-security toolkit:

- **Architecture** — `ECU`, `VehicleDomain`, `Vehicle` (domains and
  known CAN IDs).
- **CAN bus** — `CanMessage`, `check_can_message` →
  `MessageVerdict` (ID, DLC, injection checks).
- **Diagnostics** — `DiagnosticService`,
  `check_diagnostic_access` → `DiagnosticAccessVerdict` (security
  access levels).
- **OTA** — `OtaUpdate`, `evaluate_ota_update` → `UpdateVerdict`
  (signature, rollback, rollout gates).
- **Risk** — `score_vehicle_risk` → `VehicleRisk`.
- `AutomotiveSecurityError`.

## S123 — Telecom & 5G Security (`capri_runtime/telecom_security.py`)

Dependency-free telecom-security toolkit:

- **Network** — `NetworkElement`, `TelecomNetwork`.
- **Signaling** — `SignalingMessage`, `check_signaling` →
  `SignalingVerdict` (authentication, integrity, trust).
- **Privacy** — `SubscriberIdentifier`,
  `check_subscriber_privacy` → `PrivacyVerdict`.
- **Roaming** — `RoamingPartner`, `check_roaming` → `RoamingVerdict`.
- **Risk** — `score_network_risk` → `NetworkRisk`.
- `TelecomSecurityError`.

## S124 — Healthcare Security (`capri_runtime/healthcare_security.py`)

Dependency-free healthcare-security toolkit:

- **Devices** — `MedicalDevice`, `DeviceRegistry`.
- **PHI** — `PHIRecord`, `PHIAccessPolicy`,
  `check_phi_access` → `AccessVerdict` (break-glass support).
- **Breach** — `estimate_breach_impact` → `BreachImpact`.
- **Device risk** — `score_device_risk` → `DeviceRisk`.
- **Healthcare risk** — `score_healthcare_risk` → `HealthcareRisk`.
- `HealthcareSecurityError`.

## S125 — Payment Security (`capri_runtime/payment_security.py`)

Dependency-free payment-security toolkit:

- **Instruments** — `PaymentInstrument` (Luhn-validated PAN),
  `PaymentEnvironment`.
- **Card data** — `check_card_data` → `CardDataCheck`.
- **PCI-DSS** — `PciControlArea`, `evaluate_pci_posture` →
  `PciPosture`.
- **Transactions** — `PaymentTransaction`,
  `authorize_transaction` → `AuthorizationVerdict`.
- **Tokenization** — `PaymentToken`, `PaymentTokenVault`.
- **Fraud** — `detect_fraud` → `FraudVerdict`.
- `PaymentSecurityError`.

## S126 — Satellite & Space Security (`capri_runtime/satellite_security.py`)

Dependency-free satellite-security toolkit:

- **Spacecraft** — `Spacecraft` (link/command posture).
- **Links** — `LinkProfile`, `check_link` → `LinkVerdict`.
- **Commands** — `Telecommand`, `check_telecommand` →
  `CommandVerdict` (authentication, anti-replay).
- **Ground access** — `GroundAccess`,
  `check_ground_access` → `AccessVerdict`.
- **Risk** — `score_spacecraft_risk` → `SpacecraftRisk`.
- `SatelliteSecurityError`.

## S127 — Media & Content Security (`capri_runtime/media_security.py`)

Dependency-free media-security toolkit:

- **Assets** — `MediaAsset`.
- **DRM** — `DrmLicense`, `check_media_access` → `AccessVerdict`.
- **Watermarks** — `Watermark`, `check_watermark` →
  `WatermarkVerdict`.
- **Piracy** — `detect_piracy` → `PiracyVerdict`.
- **Risk** — `score_media_risk` → `MediaRisk`.
- `MediaSecurityError`.

**Principles (LL-28):** Automotive security is vehicle-network
control; telecom security is signaling and subscriber protection;
healthcare security is PHI and device safety; payment security is
card-data and fraud control; satellite security is command and link
integrity; media security is licensing and watermark integrity.

- Verified: 85 tests across the 6 S122–S127 suites pass
  (automotive_security, telecom_security, healthcare_security,
  payment_security, satellite_security, media_security).


## S128 — Directory Security (`capri_runtime/directory_security.py`)

Dependency-free directory-security toolkit:

- **Objects** — `DirectoryObject`, `DirectoryService` (nested group
  membership resolution).
- **Tickets** — `KerberosTicket` (key validation).
- **Delegation** — `check_delegation` → `DelegationVerdict`.
- **Paths** — `find_privilege_paths` → `PrivilegePath` (reachability
  via groups).
- **Risk** — `score_directory_risk` → `DirectoryRisk`.
- `DirectorySecurityError`.

## S129 — SaaS Security (`capri_runtime/saas_security.py`)

Dependency-free SaaS-security toolkit:

- **Apps** — `SaaSApp`, `SaaSInventory`.
- **Isolation** — `check_tenant_isolation` → `TenantVerdict`.
- **Posture** — `evaluate_app_posture` → `AppPosture` (MFA,
  encryption, certification).
- **Residency** — `check_residency` → `ResidencyVerdict`.
- **Shadow SaaS** — `detect_shadow_saas` → `ShadowSaaSVerdict`.
- **Risk** — `score_saas_risk` → `SaaSRisk`.
- `SaaSSecurityError`.

## S130 — Cyber Deception (`capri_runtime/deception_security.py`)

Dependency-free deception toolkit:

- **Decoys** — `DecoyAsset`, `DeceptionGrid`, `Interaction`.
- **Honeytokens** — `check_honeytoken` → `HoneytokenVerdict`.
- **Exposure** — `exposure_report` → `DecoyExposure`.
- **Coverage** — `coverage_report` → `DeceptionCoverage`.
- **Efficacy** — `score_deception` → `DeceptionEfficacy`.
- `DeceptionSecurityError`.

## S131 — GNSS & Time Security (`capri_runtime/gnss_security.py`)

Dependency-free GNSS/time-security toolkit:

- **Time** — `TimeSource`, `check_time_sync` → `TimeSyncVerdict`
  (stratum, offset, authenticity).
- **Signals** — `GnssSignal` (position, quality, satellites).
- **Spoofing** — `detect_spoofing` → `SpoofingVerdict` (position
  jumps, time reversal).
- **Jamming** — `detect_jamming` → `JammingVerdict`.
- **Risk** — `score_gnss_risk` → `GnssRisk`.
- `GNSSSecurityError`.

## S132 — Routing Security (`capri_runtime/routing_security.py`)

Dependency-free routing-security toolkit:

- **Routes** — `RouteAnnouncement` (prefix, origin AS, path).
- **Registry** — `PrefixRegistry` (expected owners).
- **Validation** — `validate_route` → `ValidationVerdict`.
- **Hijack** — `detect_hijack` → `HijackVerdict`.
- **Rogue** — `detect_rogue` → `RogueVerdict`.
- **Risk** — `score_routing_risk` → `RoutingRisk`.
- `RoutingSecurityError`.

## S133 — UAV / Drone Security (`capri_runtime/uav_security.py`)

Dependency-free UAV-security toolkit:

- **Fleet** — `UAV`, `UAVFleet`.
- **Geofencing** — `Geofence`, `check_geofence` → `GeofenceVerdict`.
- **Links** — `CommandLink`, `check_link` → `LinkVerdict`.
- **Flight** — `FlightTelemetry`,
  `detect_flight_anomalies` → `FlightVerdict`.
- **Rogue** — `detect_rogue` → `RogueVerdict`.
- **Risk** — `score_uav_risk` → `UAVRisk`.
- `UAVSecurityError`.

**Principles (LL-29):** Directory security is trust-path analysis;
SaaS security is tenant and posture control; deception security is
exposure measurement; GNSS/time security is source and signal
integrity; routing security is origin validation; UAV security is
authorization and flight control.

- Verified: 87 tests across the 6 S128–S133 suites pass
  (directory_security, saas_security, deception_security,
  gnss_security, routing_security, uav_security).


## S134 — SASE / SD-WAN Security (`capri_runtime/sase_security.py`)

Modeling of secure-access edge posture, policy enforcement, and
WAN-tunnel security for SASE/SD-WAN networks.

- **Sites** — `SASESite(name, kind=branch/datacenter/remote,
  authorized)`; `SASENetwork` with `add`.
- **Access** — `AccessPolicy(name, site, required_posture,
  allow_remote)`, `check_access` → `AccessVerdict` (site-unauthorized,
  posture-below-required, remote-not-allowed, access-granted).
- **Posture** — `EdgePosture(site, posture_score, encryption_enabled,
  patch_level)`, `evaluate_edge_posture` → `PostureVerdict`
  (encryption-disabled, patch-below-minimum, weak-posture-score).
- **Tunnels** — `TunnelProfile(tunnel_id, encrypted, mutual_auth,
  lifetime_hours)`, `check_tunnel` → `TunnelVerdict` (no-encryption,
  no-mutual-auth, lifetime-too-long >168h).
- **Risk** — `score_sase_risk` → `SASERisk` (unauthorized-sites
  cap 40 @25, weak-edge-posture cap 40 @20, unsafe-tunnels cap 20
  @10; low<20/medium<40/high<70/critical).
- `SASESecurityError`.

## S135 — Deepfake & Disinformation Security (`capri_runtime/deepfake_security.py`)

Authenticity, provenance, source-credibility, and spread modeling for
deepfake and disinformation threats.

- **Media** — `MediaItem(content_id, kind=video/audio/image/text,
  deepfake_score 0–1, has_provenance, source)`,
  `detect_deepfake(threshold=0.6)` → `DeepfakeVerdict`.
- **Provenance** — `ProvenanceRecord(content_id, signer, signed)`,
  `check_provenance` → `ProvenanceVerdict` (no-record,
  record-unsigned, provenance-verified).
- **Source** — `SourceCredibility(source, trust_score,
  verified_account, history_incidents)`,
  `evaluate_source` → `CredibilityVerdict` (unverified-account,
  incident-history >2, low-trust-score <0.3).
- **Spread** — `DisinformationCascade.reach_after(step)` (exponential
  reach), `model_spread(viral_threshold=100k)` → `CascadeVerdict`.
- **Risk** — `score_disinformation_risk` → `DisinformationRisk`
  (deepfake 40, uncredible source 30, viral spread 30).
- `DeepfakeSecurityError`.

## S136 — Bot & Automation Defense (`capri_runtime/bot_defense.py`)

Bot detection, challenge escalation, scraping detection, and
bot-risk scoring.

- **Profiles** — `BotProfile(source, bot_class=unknown/scraper/
  credential-stuff/scanner/crawler, confidence 0–1)`.
- **Detection** — `BotDetector(requests, headers)` with
  `add_request`/`request_rate`; `detect_bot(rate_threshold=120)` →
  `DetectionVerdict` (high-request-rate, bot-user-agent,
  missing-language-header).
- **Challenge** — `ChallengePolicy(name, threshold,
  challenge_type)`, `apply_challenge` → `ChallengeVerdict`.
- **Scraping** — `detect_scraping(paths, min_paths=20)` →
  `ScrapingVerdict` (repeated-path-access, high-path-volume).
- **Risk** — `score_bot_risk(verdict, scraping, confidence)` →
  `BotRisk` (detection 40, scraping 30, confidence 30).
- `BotDefenseError`.

## S137 — Synthetic Data Security (`capri_runtime/synthetic_data.py`)

Privacy-leakage checks, utility evaluation, drift detection, and
synthetic-data risk scoring.

- **Datasets** — `SyntheticDataset(name, records, source_name,
  generated_by)`.
- **Config** — `GenerationConfig(method=gan/diffusion/parametric,
  privacy_budget, max_records)`.
- **Leakage** — `check_leakage(dataset, unique_ratio=0.9)` →
  `LeakageVerdict` (near-identical-records, unattributed-generation).
- **Utility** — `evaluate_utility(synthetic, source,
  min_similarity=0.6)` → `UtilityVerdict` (distribution-mismatch);
  `detect_drift(threshold=0.5)` → `DriftVerdict`.
- **Risk** — `score_synthetic_risk(dataset, config, leakage,
  utility)` → `SyntheticRisk` (leakage 40, low utility 30,
  high-privacy-budget 15, records-over-limit 15).
- `SyntheticDataError`.

## S138 — Confidential Computing / TEE Security (`capri_runtime/confidential_computing.py`)

Enclave modeling, attestation verification, key sealing, and
confidential-computing risk scoring.

- **Enclaves** — `Enclave(name, measurement, secure_debug,
  memory_encrypted)`; `EnclaveRegistry` with `add` /
  `register_measurement`.
- **Attestation** — `AttestationQuote(enclave_name, measurement,
  nonce)`, `verify_attestation` → `AttestationVerdict`
  (unknown-enclave, measurement-mismatch, untrusted-measurement,
  attestation-verified).
- **Keys** — `seal_key(key_id, key_value, measurement)` →
  `SealedKey`; `unseal_key` → `SealVerdict` (measurement-mismatch,
  seal-invalid, unsealed).
- **Flows** — `AttestationFlow(enclave_name, quote, secret)`,
  `run_attestation_flow` → `FlowVerdict` (attested-and-connected,
  no-shared-secret).
- **Risk** — `score_confidential_risk(enclave, verdict,
  side_channel_signals)` → `ConfidentialRisk` (secure-debug 30,
  memory-unencrypted 30, attestation-failure 25, side-channel 15).
- `ConfidentialComputingError`.

## S139 — Aviation Security (`capri_runtime/aviation_security.py`)

Flight-operations integrity, airspace-violation detection,
separation checks, and aviation risk scoring.

- **Flights** — `Flight(flight_id, route, position, clearance,
  flight_type)`.
- **Airspace** — `AirspaceZone(name, center, radius_nm,
  restricted)`, `ZoneRegistry` with `zone_for` (great-circle distance).
- **Integrity** — `check_flight_integrity` → `IntegrityVerdict`
  (clearance-denied, no-route).
- **Violations** — `detect_airspace_violation(flight, registry)` →
  `ViolationVerdict` (zone name + distance).
- **Separation** — `check_separation(a, b, required_nm=5)` →
  `SeparationVerdict` (min_distance_nm).
- **Risk** — `score_aviation_risk(flight, integrity, violation,
  separation)` → `AviationRisk` (integrity 35, violation 35,
  separation 30, unscheduled 10).
- `AviationSecurityError`.

**Principles (LL-30):** SASE security is edge posture and policy
enforcement; deepfake/disinformation security is authenticity,
provenance, and spread; bot defense is signal and escalation;
synthetic-data security is privacy and utility; confidential
computing is measurement trust; aviation security is integrity,
airspace, and separation.

- Verified: 117 tests across the 6 S134–S139 suites pass
  (sase_security, deepfake_security, bot_defense, synthetic_data,
  confidential_computing, aviation_security).

## S140 — Ransomware Defense (`capri_runtime/ransomware_security.py`)

Incident modeling, encryption progression, exfiltration signals,
recovery checks, and ransomware risk scoring.

- **Incidents** — `RansomwareIncident(incident_id, attacker,
  encryption_started, double_extortion, demanded_ransom)`.
- **Encryption** — `EncryptionReport(files_total, files_encrypted)`
  with `progress` (0–1).
- **Recovery** — `RecoveryPosture(backups_available, backups_immutable,
  last_restore_tested, rpo_hours, rto_hours)`,
  `assess_recovery` → `RecoveryVerdict` (no-backups-available,
  backups-not-immutable, restore-not-recently-tested,
  widespread-encryption).
- **Exfiltration** — `check_exfiltration(incident, stolen_gb)` →
  `ExfiltrationVerdict` (data-stolen, double-extortion-demand).
- **Risk** — `score_ransomware_risk(incident, report, exfiltration,
  recovery)` → `RansomwareRisk` (encryption progress up to 35,
  exfiltration 30, no recovery 35, slow recovery 15).
- `RansomwareError`.

## S141 — SDN Security (`capri_runtime/sdn_security.py`)

Controller modeling, flow-rule validation, northbound/southbound
checks, and SDN risk scoring.

- **Controllers** — `SDNController(name, role=primary/secondary/standby,
  version, auth_required, last_failover_seconds)`.
- **Flows** — `FlowRule(rule_id, match_dst (ip_network-validated),
  action=forward/drop/redirect, priority)`.
- **Flow validation** — `validate_flow(rule, all_rules)` →
  `FlowVerdict` (drop-rule-default-priority, invalid-priority,
  duplicate-priority-match).
- **Controller** — `check_controller` → `ControllerVerdict`
  (no-controller-auth, stale-failover-state,
  outdated-controller-version).
- **Northbound** — `check_northbound(api_name, requires_mfa,
  encryption)` → `NorthboundVerdict`.
- **Channel** — `check_channel(encrypted, authenticated)` →
  `ChannelVerdict`.
- **Risk** — `score_sdn_risk` → `SDNRisk` (controller 30, flow 30,
  northbound 20, channel 20).
- `SDNSecurityError`.

## S142 — Message Queue / Event-Stream Security (`capri_runtime/message_queue_security.py`)

Broker posture, subscription access, poison messages, dead letters,
and stream risk scoring.

- **Broker** — `MessageBroker(name, encrypted_at_rest,
  encrypted_in_transit, acl_enforced)`.
- **Topics** — `StreamTopic(name, sensitivity=public/internal/
  confidential, retention_hours)`.
- **Subscriptions** — `Subscription(consumer_id, topic_name,
  access_level=read/write/admin)`.
- **Access** — `check_subscription_access(sub, topic)` →
  `AccessVerdict` (topic-mismatch, access-below-requirement).
- **Poison** — `PoisonMessage(message_id, topic_name, attempts,
  max_attempts)`, `detect_poison_message` → `PoisonVerdict`.
- **Dead letters** — `check_dead_letter(topic, dead_letter_size,
  inspected)` → `DeadLetterVerdict`.
- **Risk** — `score_stream_risk(broker, access, poison, dead_letter,
  topic)` → `StreamRisk` (at-rest 25, in-transit 20, ACL 20,
  access 20, poison 15, dead-letter 10, retention 10).
- `StreamSecurityError`.

## S143 — Code Signing & Artifact Verification (`capri_runtime/code_signing_security.py`)

Signature and certificate-chain validation, timestamps, revocation,
and artifact risk scoring.

- **Artifacts** — `SignedArtifact(artifact_id, digest, signature,
  signed_by)`.
- **Signers** — `Signer(name, certificate_chain, valid_from,
  valid_until)`.
- **Signatures** — `verify_signature(artifact, signer)` →
  `SignatureVerdict` (no-signature, signer-mismatch,
  signature-invalid, signature-verified).
- **Chains** — `CertificateNode(common_name, is_root, expired)`,
  `CertificateChain(nodes, trusted_roots)`, `validate_chain` →
  `ChainVerdict` (empty-chain, expired-certificate,
  no-root-certificate, untrusted-root).
- **Timestamps** — `TimestampRecord(artifact_id, signing_time,
  issuer)`, `check_timestamp(record, trusted_issuers)` →
  `TimestampVerdict`.
- **Revocation** — `check_revocation(signer, revoked)` →
  `RevocationVerdict`.
- **Risk** — `score_artifact_risk(signature, chain, timestamp,
  revocation)` → `ArtifactRisk` (signature 40, chain 30, timestamp 15,
  revocation 15).
- `CodeSigningError`.

## S144 — Maritime / AIS Security (`capri_runtime/maritime_security.py`)

Vessel and AIS message modeling, spoofing detection, route anomalies,
and maritime risk scoring.

- **Vessels** — `Vessel(vessel_id, mmsi, kind=cargo/tanker/
  passenger/fishing, ais_enabled, position, course, speed)`.
- **Messages** — `AISMessage(mmsi, lat, lon, course, speed)`,
  `validate_ais_message` → `MessageVerdict` (invalid-mmsi,
  invalid-latitude/longitude/course/speed).
- **Spoofing** — `detect_spoofing(vessel, previous_position,
  jump_nm=50)` → `SpoofingVerdict` (missing-mmsi, position-jump).
- **Routes** — `detect_route_anomaly(vessel, planned_course,
  max_deviation_deg, max_speed)` → `RouteVerdict` (course-deviation,
  speed-anomaly).
- **Risk** — `score_maritime_risk(vessel, message, spoofing, route)`
  → `MaritimeRisk` (AIS-disabled 20, message 30, spoofing 35, route
  25).
- `MaritimeSecurityError`.

## S145 — Microarchitectural Side-Channel Security (`capri_runtime/side_channel_security.py`)

Side-channel vectors, attack surfaces, mitigations, detection, and
side-channel risk scoring.

- **Vectors** — `SideChannelVector(vector=cache-timing/speculative/
  branch-predictor/power/em, severity 0–1)`.
- **Surfaces** — `AttackSurface(shared_hardware, local_access,
  hypervisor_access, remote_access)`.
- **Mitigations** — `MitigationPosture(microcode_updated,
  retpoline_enabled, cache_partitioned, constant_time_coding)`,
  `evaluate_mitigations(vector, posture)` → `MitigationVerdict`.
- **Detection** — `DetectionSignal(timing_variance_ms,
  covert_channel_detected, flush_behavior_anomalous)`,
  `detect_side_channel` → `DetectionVerdict`.
- **Exposure** — `assess_exposure(vector, surface)` →
  `ExposureVerdict` (surface-not-reachable, high-severity-vector).
- **Risk** — `score_side_channel_risk(vector, surface, mitigation,
  detection, exposure)` → `SideChannelRisk` (severity 30, shared
  hardware 20, local/hypervisor 15, unmitigated 20, detected 15,
  exploitable 10).
- `SideChannelError`.

**Principles (LL-31):** Ransomware defense is progression and
recovery; SDN security is controller and flow-rule integrity;
message-queue security is broker posture and message health;
code-signing security is chain and timestamp trust; maritime/AIS
security is identity and position integrity; side-channel security is
vector, surface, and mitigation.

- Verified: 125 tests across the 6 S140–S145 suites pass
  (ransomware_security, sdn_security, message_queue_security,
  code_signing_security, maritime_security, side_channel_security).

## S146 — VoIP / SIP Security (`capri_runtime/voip_security.py`)

SIP signaling validation, registration and call checks, media posture,
and VoIP risk scoring.

- **Identity** — `SIPIdentity(sip_uri, domain, password_hash)` (URI
  must start with `sip:`).
- **Messages** — `SIPMessage(method=REGISTER/INVITE/BYE/ACK, call_id,
  from_uri, to_uri, auth_present)`, `validate_sip_message` →
  `MessageVerdict` (unknown-method, missing-call-id, missing-from/to).
- **Registration** — `check_registration(identity, registered_by,
  auth_required)` → `RegistrationVerdict` (no-registration-credentials,
  registration-hijack).
- **Calls** — `validate_call(invite, bye)` → `CallVerdict`
  (call-id-mismatch).
- **Media** — `check_media_posture(srtp_enabled, dtls_enabled)` →
  `MediaVerdict` (media-not-encrypted, media-no-dtls).
- **Risk** — `score_voip_risk(message, registration, call, media)` →
  `VoIPRisk` (message 25, registration 30, hijack 30, call 20, media
  20).
- `VoIPSecurityError`.

## S147 — RFID / NFC Contactless Security (`capri_runtime/contactless_security.py`)

Tag and reader modeling, skimming and clone detection, authentication,
and contactless risk scoring.

- **Tags** — `Tag(tag_id, kind=passive/active/semi-passive,
  security_level=none/basic/high, last_seen_reader)`.
- **Readers** — `Reader(reader_id, requires_auth, range_cm,
  registered)`.
- **Reads** — `TagRead(tag_id, reader_id, distance_cm, nonce)`,
  `validate_read` → `ReadVerdict`.
- **Auth** — `check_tag_auth(tag, reader, challenge)` →
  `AuthVerdict` (tag-no-security, challenge-response-verified,
  missing-challenge).
- **Skimming** — `detect_skimming(read, max_range_cm)` →
  `SkimmingVerdict` (read-beyond-range).
- **Clones** — `detect_clone_risk(tag, reads, max_readers)` →
  `CloneVerdict` (unexpected-reader-seen, reader-fanout,
  no-tag-security).
- **Risk** — `score_contactless_risk(tag, reader, read, auth,
  skimming, clone)` → `ContactlessRisk` (tag 25, reader 25, read 20,
  auth 25, skimming 15, clone 15).
- `ContactlessSecurityError`.

## S148 — Robotics Security (`capri_runtime/robotics_security.py`)

Robot fleet modeling, control links, command validation, safety and
firmware posture, and robotics risk scoring.

- **Robots** — `Robot(robot_id, kind=industrial/service/mobile/aerial,
  firmware_version, authorized)`.
- **Links** — `ControlLink(link_id, robot_id, encrypted,
  authenticated, latency_ms)`, `check_control_link` → `LinkVerdict`
  (link-not-encrypted, link-not-authenticated, link-high-latency).
- **Commands** — `RobotCommand(command_id, robot_id, command=move/
  calibrate/tool-action/stop, parameters)`, `validate_command` →
  `CommandVerdict` (robot-mismatch, robot-unauthorized).
- **Safety** — `SafetyPosture(interlocks_enabled, safe_stop_available,
  estop_verified)`, `check_safety_posture` → `SafetyVerdict`.
- **Firmware** — `check_firmware(robot, min_version)` →
  `FirmwareVerdict` (firmware-outdated).
- **Risk** — `score_robotics_risk(robot, command, link, safety,
  firmware)` → `RoboticsRisk` (command 30, link 30, safety 25,
  firmware 15).
- `RoboticsSecurityError`.

## S149 — Smart City Security (`capri_runtime/smart_city_security.py`)

Municipal subsystems, sensor networks, command authorization, ops
posture, and smart-city risk scoring.

- **Subsystems** — `CitySubsystem(name, subsystem_type=traffic/
  lighting/waste/parking/environmental, criticality,
  command_port_open)`.
- **Sensors** — `CitySensor(sensor_id, subsystem, trusted,
  battery_pct)`.
- **Networks** — `SensorNetwork(name, join_policy=open/approved/
  certificate, encrypted, mesh_mode)`, `check_sensor_network` →
  `NetworkVerdict` (open-join-policy, network-not-encrypted).
- **Commands** — `SubsystemCommand(command_id, subsystem_name,
  action=control/read/override, caller)`,
  `validate_subsystem_command(cmd, subsystem, authorized_callers)` →
  `CommandVerdict` (subsystem-mismatch, critical-override-blocked,
  caller-not-authorized).
- **Ops** — `OpsPosture(monitoring_active, failover_tested,
  outpost_isolated)`, `check_ops_posture` → `OpsVerdict`.
- **Risk** — `score_smart_city_risk(subsystem, network, command,
  ops)` → `SmartCityRisk` (critical-subsystem-exposed 15, network 30,
  command 30, ops 25).
- `SmartCitySecurityError`.

## S150 — Rail / Train-Control Security (`capri_runtime/rail_security.py`)

Movement-authority integrity, interlocking checks, CBTC validation,
and rail risk scoring.

- **Lines** — `RailLine(line_id, signaling=fixed-block/moving-block,
  speed_limit_kmh)`.
- **Trains** — `RailTrain(train_id, line_id, position_km, speed_kmh,
  authority_km)`.
- **Authorities** — `MovementAuthority(train_id, start_km, end_km,
  valid)`, `check_authority(train, authority)` → `AuthorityVerdict`
  (train-mismatch, authority-invalid, authority-bounds-violation).
- **Interlockings** — `Interlocking(name, routes_locked,
  signal_states_consistent, fail_safe)`, `check_interlocking` →
  `InterlockingVerdict`.
- **CBTC** — `CBTCReport(train_id, reported_km, timestamp)`,
  `validate_cbtc_report(report, train, max_jump_km)` → `CBTCVerdict`
  (position-jump, missing-timestamp).
- **Risk** — `score_rail_risk(train, line, authority, interlocking,
  cbtc)` → `RailRisk` (authority 35, interlocking 30, cbtc 25,
  speed 10).
- `RailSecurityError`.

## S151 — VPN / Tunnel-Protocol Security (`capri_runtime/vpn_security.py`)

VPN-protocol posture, tunnel authentication, key exchange, endpoint
hardening, split-tunnel policy, and VPN risk scoring.

- **Protocols** — `VPNProtocol(protocol=wireguard/ipsec/pptp/l2tp,
  min_cipher, supports_pfs, modern)` (pptp/l2tp auto-flagged legacy).
- **Tunnels** — `VPNTunnel(tunnel_id, protocol, endpoint_a,
  endpoint_b, auth_method=psk/certificate/eap, lifetime_hours)`.
- **Auth** — `check_tunnel_auth(tunnel)` → `AuthVerdict`
  (ipsec-psk-weak-auth, missing-endpoint).
- **Keys** — `check_key_exchange(protocol, rekey_hours, pfs_enabled)`
  → `KeyExchangeVerdict` (pfs-unsupported, pfs-disabled,
  rekey-interval-too-long).
- **Endpoints** — `EndpointPosture(client_patched, gateway_patched,
  mfa_enforced)`, `check_endpoint` → `EndpointVerdict`.
- **Split tunnel** — `check_split_tunnel(split_enabled,
  sensitive_routes_remote)` → `SplitPolicyVerdict`
  (sensitive-traffic-local).
- **Risk** — `score_vpn_risk(tunnel, auth, key_exchange, endpoint,
  split)` → `VPNRisk` (legacy 35, auth 25, keys 20, endpoint 15,
  split 15).
- `VPNSecurityError`.

**Principles (LL-32):** VoIP/SIP security is signaling and
registration integrity; contactless security is tag and reader trust;
robotics security is command and safety-control integrity; smart-city
security is subsystem and network governance; rail security is
movement-authority integrity; VPN-protocol security is protocol and
key-exchange posture.

- Verified: 117 tests across the 6 S146–S151 suites pass
  (voip_security, contactless_security, robotics_security,
  smart_city_security, rail_security, vpn_security).

## S152–S157: Building automation/BAS, 5G core/NFV, medical devices, service mesh, WebRTC, and HSM/FIPS key-management security

### S152 — Building automation / BAS security
- **Devices** — `BuildingDevice(device_id, kind=controller/sensor/
  actuator, protocol=bacnet/knx/modbus/zigbee)`.
- **Protocol posture** — `check_protocol_posture(device)` →
  `ProtocolVerdict` (bacnet-bbmd-exposed, modbus-no-auth,
  zigbee-unbound, knx-default-credentials).
- **Auth** — `check_device_auth(device, authenticated)` →
  `DeviceAuthVerdict` (device-not-authenticated, unauthenticated-
  controller).
- **Segmentation** — `check_segmentation(vlans)` →
  `SegmentationVerdict` (single-vlan-no-segmentation, mixed-device-
  vlan, controller-on-sensor-vlan).
- **Controllers** — `BASController(controller_id, device, mfa_enabled)`.
- **Risk** — `score_bas_risk(controller, protocol, auth, segmentation)`
  → `BASRisk` (high-criticality 30, auth 20, firmware 15,
  segmentation 20, protocol 15).
- `BASSecurityError`.

### S153 — Telecom core / 5G core / NFV security
- **Core functions** — `CoreFunction(name, exposed, mgmt_secure)`
  (AMF/SMF/UPF/UDM/AUS/UDM).
- **Slices** — `NetworkSlice(slice_id, isolation, qos_enforced)`,
  `check_slice(slice)` → `SliceVerdict` (slice-not-isolated,
  qos-not-enforced).
- **NFV** — `NFVPlacement(hypervisor_trusted, vnf_isolation)`,
  `check_nfv(placement)` → `NFVVerdict` (hypervisor-untrusted,
  vnf-isolation-missing).
- **Subscription** — `SubscriptionManager(subscriber_count, suci_enabled,
  imsi_over_interconnect)`, `check_subscription(mgr)` →
  `SubscriptionVerdict` (suci-disabled, imsi-over-interconnect).
- **Interfaces** — `check_interface(func)` → `InterfaceVerdict`
  (control-interface-exposed, mgmt-unencrypted).
- **Risk** — `score_core_risk(func, slice, nfv, subscription)` →
  `CoreRisk` (function 25, slice 25, nfv 20, subscription 20,
  interface 15).
- `CoreSecurityError`.

### S154 — Medical-device security
- **Devices** — `MedicalDevice(device_id, device_class, criticality)`.
- **DICOM** — `DICOMExchange(peer_ae, encrypted, authenticated)`,
  `check_dicom_exchange` → `DicomVerdict` (missing-peer-ae,
  dicom-not-encrypted, dicom-not-authenticated).
- **HL7** — `HL7Exchange(authenticated, integrity_checked)`,
  `check_hl7_exchange` → `HL7Verdict` (hl7-not-authenticated,
  hl7-integrity-not-checked).
- **Patches** — `PatchPosture(patch_level, min_patch_level,
  update_channel_secure)`, `check_patch_posture` → `PatchVerdict`
  (patch-below-minimum, update-channel-insecure).
- **Placement** — `NetworkPlacement(vlan_id, isolated, internet_exposed)`,
  `check_placement` → `PlacementVerdict` (device-internet-exposed,
  device-outside-clinical-vlan).
- **Risk** — `score_device_risk(device, dicom, hl7, patch, placement)` →
  `DeviceRisk` (dicom 25, hl7 20, patch 25, placement 20,
  criticality 10).
- `MedicalDeviceError`.

### S155 — Service-mesh security
- **Workloads** — `MeshWorkload(workload_id, service, mtls_enabled,
  identity)`.
- **mTLS** — `check_mtls(a, b)` → `MTLSVerdict` (mtls-not-enabled,
  workload-identity-missing).
- **Sidecar** — `SidecarPosture(present, policy_enforced,
  telemetry_enabled)`, `check_sidecar` → `SidecarVerdict`
  (sidecar-absent, policy-not-enforced).
- **Traffic** — `TrafficPolicy(source, target, allowed)`,
  `check_traffic_policy(policy, mtls)` → `TrafficVerdict`
  (policy-denied, mtls-required).
- **Control plane** — `ControlPlane(name, api_encrypted, rbac_enabled)`.
- **Risk** — `score_mesh_risk(cp, mtls, sidecar, traffic)` →
  `MeshRisk` (control-plane 25+15, mtls 25, sidecar 20, traffic 15).
- `MeshSecurityError`.

### S156 — WebRTC / real-time media security
- **Peer connections** — `PeerConnection(connection_id, role, state)`.
- **Signaling** — `SignalingChannel(encrypted, authenticated,
  origin_checked)`, `check_signaling` → `SignalingVerdict`
  (signaling-not-encrypted, signaling-origin-unchecked).
- **Media** — `MediaConfig(dtls_enabled, srtcp_enabled, mixed_ciphers)`,
  `check_media` → `MediaVerdict` (dtls-not-enabled, srtcp-not-enabled,
  mixed-cipher-suites).
- **Data channels** — `DataChannelConfig(encrypted, origin_restricted,
  negotiated)`, `check_data_channel` → `DataChannelVerdict`
  (data-channel-not-encrypted, data-channel-not-negotiated).
- **SDP** — `SDPOffer(dtls_fingerprint, ice_candidates)`,
  `validate_sdp_offer` → `OfferVerdict` (missing-dtls-fingerprint,
  offer-invalid).
- **Risk** — `score_webrtc_risk(pc, signaling, media, data, offer)` →
  `WebRTCRisk` (signaling 30, media 30, data 20, offer 20).
- `WebRTCSecurityError`.

### S157 — HSM / FIPS key-management security
- **Modules** — `HSMModule(module_id, fips_level, self_test_passed)`.
- **FIPS** — `FIPSPosture(module, approved_mode, approved_key_sizes)`,
  `check_fips_posture` → `FIPSVerdict` (fips-level-below-2,
  self-test-failed, non-approved-mode, non-approved-key-sizes).
- **Ceremonies** — `KeyCeremony(ceremony_id, key_id, kind, participants,
  dual_control)`, `run_ceremony` → `CeremonyVerdict` (no-dual-control,
  insufficient-participants, ceremony-completed).
- **Lifecycle** — `KeyRecord(key_id, state, age_days)`,
  `check_key_lifecycle` → `KeyLifecycleVerdict` (key-rotation-overdue,
  key-retired-in-use, destroyed-key-referenced).
- **Partitions** — `HSMPartition(partition_id, admin_users,
  require_mfa)`, `check_partition` → `PartitionVerdict` (no-admin-
  users, mfa-not-required, admin-not-authorized).
- **Commands** — `HSMCommand(command_id, partition_id, caller)`,
  `authorize_command(cmd, partition)` → `CommandVerdict`
  (partition-mismatch, caller-not-authorized).
- **Risk** — `score_hsm_risk(module, ceremony, lifecycle, fips,
  partition)` → `HSMRisk` (fips-level 25, ceremony 25, lifecycle 20,
  fips 20, partition 15).
- `HSMSecurityError`.

**Principles (LL-33):** BAS security is controller and protocol
posture; 5G core/NFV security is slice isolation and control-plane
trust; medical-device security is exchange integrity and lifecycle
hygiene; service-mesh security is mTLS and policy enforcement;
WebRTC security is signaling, media, and data-channel protection;
HSM/FIPS security is the hardware root of trust for key management.

- Verified: 119 tests across the 6 S152–S157 suites pass
  (building_automation_security, telecom_core_security,
  medical_device_security, service_mesh_security, webrtc_security,
  hsm_security).

## S158–S163: Software supply-chain, IAM/identity federation, OT/ICS/SCADA, post-quantum cryptography, financial fraud/AML, and AI/ML model security

### S158 — Software supply-chain security
- **Components** — `SoftwareComponent(component_id, name, version,
  ecosystem)`.
- **Dependencies** — `Dependency(name, version, registry, pinned,
  direct)`, `check_dependency` → `DependencyVerdict`
  (unpinned-version, unknown-registry).
- **SBOM** — `SBOMDoc(artifact_id, components, dependencies,
  complete)`, `check_sbom` → `SBOMVerdict` (sbom-incomplete,
  no-components, duplicate-component-ids).
- **Components** — `check_component(component, vuln_ids)` →
  `ComponentVerdict` (vulnerable-component).
- **Provenance** — `ProvenanceRecord(artifact_id, signed, builder,
  slsa_level)`, `check_provenance` → `ProvenanceVerdict`
  (provenance-unsigned, builder-unverified, slsa-level-low).
- **Signature** — `verify_artifact_signature(artifact_id, signature)`
  → `SignatureVerdict` (signature-missing, signature-mismatch).
- **Risk** — `score_supply_chain_risk(sbom, dep_verdicts,
  comp_verdicts, provenance, signature)` → `SupplyChainRisk`
  (signature 30, component 25, provenance 20, dependency 15,
  sbom 10).
- `SoftwareSupplyChainError`.

### S159 — IAM / identity-federation security
- **Identities** — `Identity(identity_id, subject, privilege_level)`.
- **Providers** — `FederatedProvider(provider_id, protocol,
  supports_mfa, validates_metadata, require_https)`,
  `check_provider` → `ProviderVerdict` (provider-no-https,
  metadata-not-validated, provider-no-mfa-support).
- **MFA** — `MFAMethod(method, enabled, verified)`, `check_mfa` →
  `MFAVerdict` (no-mfa-methods, mfa-disabled, mfa-not-verified,
  mfa-only-weak-channels).
- **Sessions** — `AuthSession(session_id, identity, mfa_verified,
  bound_to_device, max_lifetime_minutes)`, `check_session` →
  `SessionVerdict` (session-mfa-missing, session-unbound-device,
  session-lifetime-too-long).
- **Grants** — `Grant(grant_id, identity, resource, permissions,
  approved)`, `check_grant` → `GrantVerdict` (grant-unapproved,
  grant-permission-not-allowed, privileged-grant-unapproved).
- **Risk** — `score_iam_risk(identity, provider, mfa, session,
  grants)` → `IAMRisk` (provider 25, mfa 25, session 20, grant 15,
  privileged-no-mfa 10).
- `IAMError`.

### S160 — OT/ICS/SCADA security
- **Devices** — `ControlDevice(device_id, kind, firmware_version,
  safety_critical)` (plc/rtu/dcs/io-module/sensor/actuator).
- **Protocols** — `FieldProtocol(protocol, encrypted, authenticated)`
  (modbus-tcp, dnp3, iec-104, s7, profinet, opc-ua);
  `check_protocol` → `ProtocolVerdict` (protocol-specific
  unencrypted/no-auth reasons, opc-ua-signing-disabled).
- **Devices** — `check_device(device, patched, protocol)` →
  `DeviceVerdict` (device-unpatched, safety-critical-unprotected).
- **Network** — `check_ot_network(segmented, it_ot_bridged,
  remote_access_exposed)` → `NetworkVerdict` (ot-network-unsegmented,
  it-ot-bridged-unsegmented, remote-access-exposed).
- **Safety** — `check_ot_safety(safety_interlocked, fail_safe,
  man_mode_enabled)` → `OTSafetyVerdict` (safety-not-interlocked,
  fail-safe-disabled, manual-mode-enabled).
- **Workstations** — `EngineeringWorkstation(station_id, patched,
  admin_mfa, connected_to_ot_network)`.
- **Risk** — `score_ot_risk(device, protocol, network, safety,
  workstation)` → `OTRisk` (network 30, safety 25, protocol 20,
  device 15, workstation 10).
- `OTError`.

### S161 — Post-quantum cryptography security
- **Algorithms** — `PQCAlgorithm(name, family, kind, parameter_set,
  standardized)` (kyber, dilithium, falcon, sphincs, classic-ml,
  snova, hqc); `check_algorithm` → `AlgorithmVerdict`
  (unknown-pqc-algorithm, family-mismatch, kind-mismatch,
  algorithm-not-standardized, parameter-set-missing).
- **Hybrid KEX** — `HybridKeyExchange(exchange_id, classical,
  post_quantum, both_parties_agree, downgrade_resistant)`,
  `check_hybrid_key_exchange` → `HybridVerdict` (hybrid-not-
  negotiated, hybrid-downgrade-vulnerable, classical-fallback-missing,
  pqc-component-missing).
- **Hybrid signatures** — `HybridSignature(signature_id, classical,
  post_quantum, combined_verified)`, `check_hybrid_signature` →
  `HybridVerdict` (hybrid-signature-not-verified,
  classical-signature-missing, pqc-signature-missing).
- **Agility** — `check_crypto_agility(supports_switch,
  tested_migration, fallback_disabled)` → `AgilityVerdict`
  (no-algorithm-switching, migration-not-tested,
  legacy-fallback-enabled).
- **Risk** — `score_pqc_risk(algo, key_exchange, signature,
  agility)` → `PQCRisk` (agility 30, kex 25, signature 20,
  algorithm 15).
- `PQCError`.

### S162 — Financial fraud / AML security
- **Transactions** — `Transaction(transaction_id, amount, currency,
  channel, counterparty, timestamp_hour)`.
- **Signals** — `check_transaction(tx, daily_velocity,
  prior_geo_regions, round_trip_hours)` → `TransactionVerdict`
  (high-value-round-trip, velocity-anomaly, geo-jump-anomaly,
  off-hours-transaction).
- **KYC** — `CustomerIdentity(customer_id, kyc_verified, risk_tier)`,
  `check_kyc` → `KycVerdict` (kyc-unverified, pep-unverified).
- **Sanctions** — `SanctionsEntry(entry_id, name, program, matched)`,
  `check_sanctions(name, entries)` → `SanctionsVerdict`
  (sanctions-match:<program>).
- **Risk** — `score_fraud_risk(tx, kyc, sanctions,
  structuring_suspected)` → `FraudRisk` (sanctions 40, transaction 25,
  structuring 20, kyc 15).
- `FinancialFraudError`.

### S163 — AI/ML model security
- **Deployments** — `ModelDeployment(model_id, version,
  public_facing, fine_tuned_on_user_data, has_output_filter)`.
- **Training data** — `TrainingDataSet(dataset_id, size,
  provenance_verified, curation_reviewed)`, `check_poisoning` →
  `PoisoningVerdict` (training-provenance-unverified,
  training-curation-not-reviewed, training-anomaly-rate-high,
  training-dataset-tiny).
- **Privacy** — `AttackProbe(probe_id, kind, succeeded)` (membership-
  inference, model-extraction, jailbreak, prompt-injection,
  inversion), `check_model_privacy` → `PrivacyVerdict`
  (attack-succeeded:<kind>, user-data-leakage-confirmed).
- **Prompt guard** — `check_prompt_guard(deployment,
  injection_blocked, jailbreak_blocked)` → `PromptGuardVerdict`
  (no-output-filter, prompt-injection-not-blocked,
  jailbreak-not-blocked).
- **Risk** — `score_ai_model_risk(deployment, poisoning, privacy,
  prompt_guard)` → `AIModelRisk` (privacy 30, prompt-guard 25,
  poisoning 25, public-facing 10+10).
- `ModelSecurityError`.

**Principles (LL-34):** Software supply-chain security is SBOM,
dependency, and provenance integrity; IAM security is provider trust
and session assurance; OT/ICS security is industrial control-plane
integrity; PQC security is algorithm correctness and hybrid
composition; financial-fraud/AML security is transaction and identity
screening; AI-model security is training hygiene and inference
assurance.

- Verified: 139 tests across the 6 S158–S163 suites pass
  (supply_chain_security, iam_security, ot_ics_security,
  pqc_security, financial_fraud_security, ai_model_security).

## S164–S169: Energy/smart-grid/EV-charging, SIEM/detection, vulnerability disclosure, pentest/red-team, voting/election, and nuclear/radiation security

### S164 — Energy and smart-grid / EV-charging security
- **Substations** — `GridSubstation(station_id, remote_control_enabled,
  command_encrypted, command_authenticated, patch_level)`,
  `check_substation` → `SubstationVerdict` (substation-command-
  unencrypted, substation-command-unauthenticated, substation-patch-low).
- **Meters** — `SmartMeter(meter_id, firmware_patched,
  encryption_enabled, firmware_signed, last_read_days)`,
  `check_meter` → `MeterVerdict` (meter-firmware-unpatched,
  meter-firmware-unsigned, meter-data-unencrypted, meter-read-stale).
- **Chargers** — `EVChargingStation(charger_id, firmware_patched,
  charging_auth_required, ocpp_secured, connected_to_internet)`,
  `check_charger` → `ChargerVerdict` (charger-firmware-unpatched,
  charger-no-auth, charger-ocpp-unsecured).
- **Risk** — `score_energy_risk(substation, meter, charger,
  meter_compromised)` → `EnergyRisk` (meter-compromised 30,
  substation 25, meter 20, charger 15).
- `EnergyError`.

### S165 — SIEM / detection-engineering security
- **Log sources** — `LogSource(source_id, kind, forwarding_encrypted,
  retention_days, covers_critical)`, `check_source` →
  `SourceVerdict` (log-forwarding-unencrypted, log-retention-short).
- **Rules** — `DetectionRule(rule_id, name, covers_mitre, tested,
  tuning_level)`, `check_rule` → `RuleVerdict` (rule-no-mitre-
  coverage, rule-not-tested, rule-tuning-weak).
- **Alerts** — `Alert(alert_id, rule_id, severity, acknowledged,
  age_minutes)`, `check_alert` → `AlertVerdict` (alert-
  unacknowledged, alert-stale).
- **Risk** — `score_siem_risk(sources, rules, alerts,
  coverage_complete)` → `SIEMRisk` (coverage 30, source 25, rule 20,
  alert 15).
- `SIEMError`.

### S166 — Vulnerability-disclosure / bug-bounty security
- **Findings** — `VulnerabilityFinding(finding_id, severity,
  reporter_trusted, reproduces, details_complete)`,
  `check_finding` → `FindingVerdict` (reporter-untrusted,
  finding-not-reproducible, finding-details-incomplete).
- **Policy** — `DisclosurePolicy(policy_id, safe_harbor_enabled,
  coordinated_disclosure, allow_public_after_fix, fix_window_days)`,
  `check_policy` → `PolicyVerdict` (no-safe-harbor,
  no-coordinated-disclosure, no-public-disclosure-path,
  fix-window-too-short).
- **Timeline** — `DisclosureTimeline(timeline_id, finding_id,
  reported_day, fixed_day, disclosed_day)`, `check_timeline` →
  `TimelineVerdict` (fix-before-report, disclosed-before-fixed,
  fix-overdue).
- **Risk** — `score_disclosure_risk(finding, policy, timeline,
  public_before_fix)` → `DisclosureRisk` (public-before-fix 30,
  policy 25, timeline 25, finding 20).
- `DisclosureError`.

### S167 — Penetration-test / red-team engagement security
- **Scope** — `EngagementScope(scope_id, in_scope_hosts,
  out_scope_hosts, written_authorization)`, `check_scope` →
  `ScopeVerdict` (no-written-authorization, scope-empty, scope-overlap).
- **ROE** — `RulesOfEngagement(roe_id, window_start_hour,
  window_end_hour, data_exfil_allowed, destructive_actions_allowed,
  escalation_contact)`, `check_roe` → `RoeVerdict` (data-exfil-
  allowed, destructive-actions-allowed, no-escalation-contact,
  invalid-engagement-window).
- **Findings** — `EngagementFinding(finding_id, severity, remediated)`.
- **Risk** — `score_engagement_risk(scope, roe, findings,
  remediation_overdue)` → `EngagementRisk` (roe 35, scope 25,
  remediation 20, critical-finding-open 20).
- `PentestError`.

### S168 — Voting / election security
- **Ballots** — `Ballot(ballot_id, voter_id, cast, encrypted,
  verifiable)`, `check_ballot` → `BallotVerdict` (ballot-unencrypted,
  ballot-not-verifiable).
- **Systems** — `VotingSystem(system_id, kind, auditable,
  network_isolated, software_signed)` (paper/evm/drv/hybrid/
  online-voting); `check_system` → `SystemVerdict` (system-not-
  auditable, system-network-connected, system-software-unsigned,
  online-voting-insecure).
- **Registration** — `RegistrationRecord(voter_id, verified,
  unique_ballot, challenge_period_open)`, `check_registration` →
  `RegistrationVerdict` (registration-unverified, duplicate-ballot).
- **Risk** — `score_election_risk(system, registration, ballots,
  results_tamper_evidence)` → `ElectionRisk` (tamper 30, system 30,
  registration 25, ballot 15).
- `VotingError`.

### S169 — Nuclear / radiation security
- **Reactors** — `ReactorSystem(reactor_id, control_encrypted,
  control_authenticated, fail_safe_enabled, safety_systems_isolated)`,
  `check_reactor` → `ReactorVerdict` (reactor-control-unencrypted,
  reactor-control-unauthenticated, fail-safe-disabled,
  safety-systems-not-isolated).
- **Materials** — `MaterialRecord(material_id, category, accounted,
  custody_chain_verified, inventory_matches)`, `check_material` →
  `MaterialVerdict` (material-unaccounted, custody-chain-unverified,
  inventory-mismatch).
- **Monitors** — `RadiationMonitor(monitor_id, calibrated,
  reporting_encrypted, alarm_enabled, reading_stale)`,
  `check_radiation_monitor` → `RadiationVerdict` (monitor-
  uncalibrated, monitor-reporting-unencrypted, monitor-alarm-disabled,
  monitor-reading-stale).
- **Risk** — `score_nuclear_risk(reactor, material, radiation)` →
  `NuclearRisk` (reactor 40, material 30, radiation 30).
- `NuclearError`.

**Principles (LL-35):** Energy security is control-channel and device
hygiene; SIEM security is coverage and alert health; disclosure
security is coordinated timeline integrity; pentest/red-team security
is scope and ROE discipline; voting/election security is ballot and
system integrity; nuclear/radiation security is critical-system and
material assurance.

- Verified: 128 tests across the 6 S164–S169 suites pass
  (energy_security, siem_security, vuln_disclosure_security,
  pentest_security, voting_security, nuclear_security).

## S170–S175: Market/trading, recommendation/ad-tech, storage/data-at-rest, MLOps/AI-ops, chemical/biological/clinical, and statistical/census security

### S170 — Market and trading-system security
- **Orders** — `TradingOrder(order_id, symbol, quantity, price,
  signed, authenticated)`, `check_order` → `OrderVerdict`
  (order-unsigned, order-unauthenticated).
- **Feeds** — `MarketDataFeed(feed_id, sequence_gap_free, encrypted,
  authenticated, last_sequence)`, `check_feed` → `FeedVerdict`
  (feed-sequence-gap, feed-unencrypted, feed-unauthenticated).
- **Settlement** — `SettlementRecord(settlement_id, matched,
  confirmed, reconciled)`, `check_settlement` → `SettlementVerdict`
  (settlement-unmatched, settlement-unconfirmed,
  settlement-unreconciled).
- **Risk** — `score_market_risk(order, feed, settlement,
  order_rejected)` → `MarketRisk` (rejected 30, order 30, feed 25,
  settlement 20).
- `MarketError`.

### S171 — Recommendation and ad-tech security
- **Impressions** — `AdImpression(impression_id, ad_id,
  served_via_https, click_valid, viewability_verified)`,
  `check_impression` → `ImpressionVerdict` (impression-not-https,
  click-invalid, viewability-unverified).
- **Bids** — `AdBid(bid_id, bidder_id, bid_amount, signed,
  auction_verified)`, `check_bid` → `BidVerdict` (bid-unsigned,
  auction-not-verified).
- **Profiles** — `RecommendationProfile(profile_id, consent_obtained,
  manipulated, explainable, diversity_preserved)`, `check_profile` →
  `ProfileVerdict` (consent-missing, recommendation-manipulated,
  recommendation-not-explainable, filter-bubble).
- **Risk** — `score_adtech_risk(impression, bid, profile,
  bot_traffic)` → `AdtechRisk` (bot 30, profile 25, impression 25,
  bid 20).
- `AdtechError`.

### S172 — Storage and data-at-rest encryption security
- **Volumes** — `StorageVolume(volume_id, encrypted, key_wrapped,
  access_restricted, snapshot_enabled)`, `check_volume` →
  `VolumeVerdict` (volume-unencrypted, key-not-wrapped,
  volume-access-unrestricted, snapshot-disabled).
- **Buckets** — `ObjectBucket(bucket_id, public_read, public_write,
  versioned, encryption_enabled)`, `check_bucket` → `BucketVerdict`
  (bucket-public-read, bucket-public-write, bucket-not-versioned,
  bucket-unencrypted).
- **Snapshots** — `SnapshotRecord(snapshot_id, volume_id, consistent,
  encrypted, restore_tested)`, `check_snapshot` → `SnapshotVerdict`
  (snapshot-inconsistent, snapshot-unencrypted, restore-not-tested).
- **Risk** — `score_storage_risk(volume, bucket, snapshot,
  data_exfiltration)` → `StorageRisk` (exfil 30, bucket 30, volume 25,
  snapshot 15).
- `StorageError`.

### S173 — MLOps and AI-operations security
- **Pipelines** — `TrainingPipeline(pipeline_id, signed,
  data_provenance_verified, reproducible)`, `check_pipeline` →
  `PipelineVerdict` (pipeline-unsigned, pipeline-data-unverified,
  pipeline-not-reproducible).
- **Registry** — `ModelRegistryEntry(model_id, version, signed,
  approval_required, approved)`, `check_registry_entry` →
  `RegistryVerdict` (model-unsigned, model-unapproved).
- **Serving** — `InferenceService(service_id, model_version,
  access_controlled, input_validated, logging_enabled)`,
  `check_serving` → `ServingVerdict` (serving-access-uncontrolled,
  serving-input-unvalidated, serving-logging-disabled).
- **Risk** — `score_mlops_risk(pipeline, registry, serving,
  registry_compromised)` → `MLOpsRisk` (registry-compromised 30,
  registry 30, pipeline 25, serving 15).
- `MLOpsError`.

### S174 — Chemical, biological, and clinical-trial security
- **Agents** — `HazardousAgent(agent_id, category, accounted,
  access_controlled, inventory_matches)` (chemical/biological/toxin/
  radiological-nonnuclear); `check_agent` → `AgentVerdict`
  (agent-unaccounted, agent-access-uncontrolled,
  agent-inventory-mismatch).
- **Samples** — `BioSample(sample_id, chain_of_custody_verified,
  transport_sealed, storage_temperature_ok)`, `check_sample` →
  `SampleVerdict` (custody-unverified, transport-unsealed,
  storage-temperature-failure).
- **Trials** — `ClinicalTrial(trial_id, data_integrity_checked,
  participant_consent_verified, results_locked)`, `check_trial` →
  `TrialVerdict` (trial-data-integrity-unchecked,
  trial-consent-unverified, trial-results-unlocked).
- **Risk** — `score_bio_risk(agent, sample, trial, agent_diversion)` →
  `BioRisk` (diversion 35, agent 30, sample 20, trial 15).
- `BioError`.

### S175 — Statistical and census-data security
- **Census** — `CensusOperation(operation_id, collected_securely,
  respondent_confidentiality_protected, audited)`, `check_census` →
  `CensusVerdict` (census-collection-insecure,
  confidentiality-unprotected, census-not-audited).
- **Controls** — `DisclosureControl(control_id, method,
  threshold_enforced, review_approved)` (top-coding/suppression/
  rounding/noise-addition/k-anonymity), `check_control` →
  `ControlVerdict` (control-threshold-not-enforced, control-not-reviewed).
- **Tabulation** — `TabulationRecord(record_id, source_verified,
  aggregate_checked, published)`, `check_tabulation` →
  `TabulationVerdict` (tabulation-source-unverified,
  tabulation-aggregate-unchecked, tabulation-published-unverified).
- **Risk** — `score_statistics_risk(census, control, tabulation,
  reidentification)` → `StatisticsRisk` (reidentification 35, census
  30, control 20, tabulation 15).
- `StatisticsError`.

**Principles (LL-36):** Market security is order and market-data
integrity; ad-tech security is delivery integrity and manipulation
resistance; storage security is encryption and exposure hygiene;
MLOps security is pipeline and registry governance; bio security is
agent accountability and data integrity; statistics security is
confidentiality and tabulation integrity.

- Verified: 123 tests across the 6 S170–S175 suites pass
  (market_security, adtech_security, storage_security, mlops_security,
  bio_security, statistics_security).

## S176–S181: Emergency/PSAP, legal/e-discovery, genomic/bio-sequence, customs/border, weather/meteorological, and law-enforcement/judicial security

### S176 — Emergency services and PSAP security
- **Calls** — `EmergencyCall(call_id, caller_authenticated,
  call_recorded, location_verified, automatically_prioritized)`,
  `check_call` → `CallVerdict` (caller-unauthenticated,
  call-not-recorded, location-unverified, prioritization-manual).
- **Dispatch** — `DispatchRecord(dispatch_id, call_linked,
  responder_credentialed, audit_logged, acknowledged)`,
  `check_dispatch` → `DispatchVerdict` (dispatch-unlinked-call,
  responder-uncredentialed, dispatch-not-audited,
  dispatch-unacknowledged).
- **Risk** — `score_emergency_risk(operation, call_verdict,
  dispatch_verdict, dispatch_compromised)` → `EmergencyRisk`
  (compromised 30, call 20/reason, dispatch 20/reason,
  response-untracked 15, responder-identity 10).
- `EmergencyError`.

### S177 — Legal and e-discovery security
- **Cases** — `CaseRecord(case_id, encrypted_at_rest,
  privilege_marked, access_restricted, audit_logged)`,
  `check_case` → `CaseVerdict` (case-unencrypted,
  case-privilege-unmarked, case-access-unrestricted, case-not-audited).
- **Discovery** — `DiscoveryRequest(request_id, custodian_identified,
  scope_defined, privilege_screened, response_complete)`,
  `check_discovery` → `DiscoveryVerdict` (discovery-custodian-
  unidentified, discovery-scope-undefined,
  discovery-privilege-unscreened, discovery-response-incomplete).
- **Risk** — `score_legal_risk(operation, case_verdict,
  discovery_verdict, exfiltration)` → `LegalRisk` (exfil 30,
  case/discovery 20/reason, custody 15, communications 10).
- `LegalError`.

### S178 — Genomic and bio-sequence security
- **Samples** — `GenomeSample(sample_id, donor_consent_verified,
  sample_access_controlled, de_identified,
  chain_of_custody_verified)`, `check_sample` → `GenomicSampleVerdict`
  (sample-consent-unverified, sample-access-uncontrolled,
  sample-not-deidentified, sample-custody-unverified).
- **Sequences** — `SequenceRecord(sequence_id, sample_linked,
  sequenced_by_verified_instrument, integrity_checked,
  access_controlled)`, `check_sequence` → `SequenceVerdict`
  (sequence-unlinked-sample, sequence-instrument-unverified,
  sequence-integrity-unchecked, sequence-access-uncontrolled).
- **Risk** — `score_genomic_risk(operation, sample_verdict,
  sequence_verdict, reidentification)` → `GenomicRisk` (reidentification
  35, sample/sequence 20/reason, usage-scope 15, retention 10).
- `GenomicError`.
- **Collision note:** `SampleVerdict`/`check_sample` collide with the
  S174 bio module and are aliased as `GenomicSampleVerdict` /
  `check_genomic_sample`.

### S179 — Customs and border security
- **Crossings** — `BorderCrossing(crossing_id, declared_cargo_verified,
  traveler_documents_verified, inspection_capacity_adequate,
  scanner_equipment_verified)`, `check_crossing` → `CrossingVerdict`
  (cargo-unverified, traveler-documents-unverified,
  inspection-capacity-inadequate, scanner-equipment-unverified).
- **Declarations** — `CargoDeclaration(declaration_id, contents_matched,
  customs_officer_reviewed, risk_screened, duties_assessed)`,
  `check_declaration` → `DeclarationVerdict`
  (declaration-contents-mismatched, declaration-unreviewed,
  declaration-not-risk-screened, declaration-duties-unassessed).
- **Risk** — `score_customs_risk(operation, crossing_verdict,
  declaration_verdict, breach)` → `CustomsRisk` (breach 30,
  crossing/declaration 20/reason, supply-chain 15,
  reconciliation 10).
- `CustomsError`.

### S180 — Weather and meteorological-data security
- **Observations** — `WeatherObservation(observation_id,
  station_identity_verified, sensor_calibrated, reading_encrypted,
  reading_authenticated)`, `check_observation` → `ObservationVerdict`
  (station-unverified, sensor-uncalibrated, reading-unencrypted,
  reading-unauthenticated).
- **Forecasts** — `ForecastRecord(forecast_id, model_source_verified,
  data_input_verified, integrity_checked,
  distribution_authenticated)`, `check_forecast` → `ForecastVerdict`
  (forecast-model-unverified, forecast-inputs-unverified,
  forecast-integrity-unchecked,
  forecast-distribution-unauthenticated).
- **Risk** — `score_weather_risk(operation, observation_verdict,
  forecast_verdict, data_tampering)` → `WeatherRisk` (tampering 30,
  observation/forecast 20/reason, time-sync 15, archive 10).
- `WeatherError`.

### S181 — Law-enforcement and judicial security
- **Evidence** — `EvidenceRecord(evidence_id, collected_securely,
  sealed_and_logged, integrity_verified, access_restricted)`,
  `check_evidence` → `EvidenceVerdict` (evidence-collection-insecure,
  evidence-not-sealed, evidence-integrity-unverified,
  evidence-access-unrestricted).
- **Custody** — `CustodyEvent(event_id, detainee_identified,
  transfer_documented, custody_location_verified,
  authorized_personnel_only)`, `check_custody` → `CustodyVerdict`
  (detainee-unidentified, transfer-undocumented,
  custody-location-unverified, nonauthorized-access).
- **Risk** — `score_law_enforcement_risk(operation, evidence_verdict,
  custody_verdict, integrity_breach)` → `LawEnforcementRisk`
  (breach 30, evidence/custody 20/reason, court-records 15,
  personnel-credentials 10).
- `LawEnforcementError`.

**Principles (LL-37):** Emergency security is call and dispatch
integrity; legal security is confidentiality and custody; genomic
security is identification and provenance; customs security is
inspection and declaration integrity; weather security is observation
and forecast integrity; law-enforcement security is evidence and
custody integrity.

- Verified: 108 tests across the 6 S176–S181 suites pass
  (emergency_security, legal_security, genomic_security,
  customs_security, weather_security, law_enforcement_security).

## S182–S187: Retail/POS, logistics/supply-chain, agriculture/agri-food, mining/extraction, water/wastewater, and industrial-control (ICS) security

### S182 — Retail and point-of-sale security
- **Terminals** — `POSTerminal(terminal_id, encrypted,
  payment_data_not_stored, access_controlled, patched)`,
  `check_terminal` → `TerminalVerdict` (terminal-unencrypted,
  payment-data-stored, terminal-access-uncontrolled,
  terminal-unpatched).
- **Customers** — `CustomerRecord(record_id, encryption_at_rest,
  access_restricted, audit_logged, pci_scoped)`, `check_customer` →
  `CustomerVerdict` (customer-data-unencrypted,
  customer-access-unrestricted, customer-not-audited,
  customer-out-of-pci-scope).
- **Risk** — `score_retail_risk(operation, terminal_verdict,
  customer_verdict, card_compromise)` → `RetailRisk` (card 30,
  terminal/customer 20/reason, inventory 15, refund 10).
- `RetailError`.

### S183 — Logistics and supply-chain security
- **Warehouses** — `Warehouse(warehouse_id, access_controlled,
  inventory_system_verified, cargo_segregated, audit_logged)`,
  `check_warehouse` → `WarehouseVerdict` (warehouse-access-uncontrolled,
  inventory-unverified, cargo-unsegregated, warehouse-not-audited).
- **Shipments** — `FreightShipment(shipment_id, chain_of_custody_verified,
  tracking_tamper_evident, transport_secured, delivery_confirmed)`,
  `check_shipment` → `ShipmentVerdict` (shipment-custody-unverified,
  shipment-tracking-tamperable, transport-unsecured,
  delivery-unconfirmed).
- **Risk** — `score_logistics_risk(operation, warehouse_verdict,
  shipment_verdict, cargo_theft)` → `LogisticsRisk` (theft 30,
  warehouse/shipment 20/reason, supplier 15, customs-docs 10).
- `LogisticsError`.

### S184 — Agriculture and agri-food security
- **Crops** — `CropOperation(operation_id, seed_provenance_verified,
  pesticide_use_recorded, harvest_traceable,
  storage_temperature_controlled)`, `check_crop` → `CropVerdict`
  (seed-provenance-unverified, pesticide-use-unrecorded,
  harvest-untraceable, storage-temperature-uncontrolled).
- **Livestock** — `LivestockOperation(operation_id,
  animal_identification_verified, vaccination_recorded,
  movement_documented, feed_provenance_verified)`,
  `check_livestock` → `LivestockVerdict` (animal-identification-
  unverified, vaccination-unrecorded, animal-movement-undocumented,
  feed-provenance-unverified).
- **Risk** — `score_agriculture_risk(operation, crop_verdict,
  livestock_verdict, contamination)` → `AgricultureRisk` (contamination
  30, crop/livestock 20/reason, food-safety 15, recall 10).
- `AgricultureError`.

### S185 — Mining and extraction security
- **Sites** — `ExtractionSite(site_id, access_controlled,
  permit_verified, safety_monitoring_active,
  environmental_controls_verified)`, `check_site` → `SiteVerdict`
  (site-access-uncontrolled, site-permit-unverified,
  safety-monitoring-inactive, environmental-controls-unverified).
- **Batches** — `MaterialBatch(batch_id, origin_verified,
  quantity_recorded, composition_verified, transport_sealed)`,
  `check_batch` → `BatchVerdict` (batch-origin-unverified,
  batch-quantity-unrecorded, batch-composition-unverified,
  batch-transport-unsealed).
- **Risk** — `score_mining_risk(operation, site_verdict,
  batch_verdict, diversion)` → `MiningRisk` (diversion 30, site/batch
  20/reason, training 15, compliance 10).
- `MiningError`.

### S186 — Water and wastewater security
- **Facilities** — `TreatmentFacility(facility_id, access_controlled,
  treatment_verified, monitoring_active,
  chemical_inventory_controlled)`, `check_facility` → `FacilityVerdict`
  (facility-access-uncontrolled, treatment-unverified,
  monitoring-inactive, chemical-inventory-uncontrolled).
- **Networks** — `WaterDistribution(network_id, pressure_monitored,
  integrity_checked, tamper_detected, sampling_verified)`,
  `check_network` → `WaterNetworkVerdict` (pressure-unmonitored,
  integrity-unchecked, tamper-undetected, sampling-unverified).
- **Risk** — `score_water_risk(operation, facility_verdict,
  network_verdict, contamination)` → `WaterRisk` (contamination 35,
  facility/network 20/reason, source 15, compliance 10).
- `WaterError`.
- **Collision note:** `NetworkVerdict` collides with the S187 ICS
  module and is aliased as `WaterNetworkVerdict`.

### S187 — Industrial-control (ICS/SCADA/PLC) security
- **Controllers** — `ICSController(controller_id, firmware_verified,
  authentication_enabled, patched, default_credentials_changed)`,
  `check_controller` → `ICSControllerVerdict` (controller-firmware-
  unverified, controller-authentication-disabled, controller-unpatched,
  default-credentials-active).
- **Networks** — `ICSNetwork(network_id, segmented_from_it,
  protocol_whitelisted, intrusion_detected, remote_access_controlled)`,
  `check_network` → `ICSNetworkVerdict` (ics-it-unsegmented,
  protocol-unwhitelisted, intrusion-undetected,
  remote-access-uncontrolled).
- **Risk** — `score_ics_risk(operation, controller_verdict,
  network_verdict, compromise)` → `ICSSecurityRisk` (compromise 30,
  controller/network 20/reason, interlock 15, change-mgmt 10).
- `ICSError`.
- **Collision note:** `ControllerVerdict`, `NetworkVerdict`, and
  `check_controller` collide with existing modules and are aliased as
  `ICSControllerVerdict`, `ICSNetworkVerdict`, and
  `check_ics_controller`.

**Principles (LL-38):** Retail security is transaction and data
integrity; logistics security is custody and traceability; agriculture
security is provenance and traceability; mining security is operational
and material integrity; water security is treatment and distribution
integrity; ICS security is controller and network integrity.

- Verified: 108 tests across the 6 S182–S187 suites pass
  (retail_security, logistics_security, agriculture_security,
  mining_security, water_security, ics_security).

## S188–S194: Aerospace/launch, mass-transit, environment/wildlife, immigration/identity-documents, tax/fiscal, corrections/detention, and commerce/marketplace security

### S188 — Aerospace and launch-operations security
- **Vehicles** — `LaunchVehicle(vehicle_id, command_authenticated,
  flight_software_verified, payload_integrity_checked,
  range_safety_verified)`, `check_vehicle` → `VehicleVerdict`
  (vehicle-command-unauthenticated, flight-software-unverified,
  payload-integrity-unchecked, range-safety-unverified).
- **Links** — `SpaceLink(link_id, encryption_enabled,
  authentication_enabled, ground_station_verified,
  command_integrity_checked)`, `check_space_link` →
  `AerospaceLinkVerdict` (space-link-unencrypted,
  space-link-unauthenticated, ground-station-unverified,
  command-integrity-unchecked).
- **Risk** — `score_aerospace_risk(operation, vehicle_verdict,
  link_verdict, command_injection)` → `AerospaceRisk` (injection 30,
  vehicle/link 20/reason, authorization 15, telemetry 10).
- `AerospaceError`.

### S189 — Mass-transit security
- **Vehicles** — `TransitVehicle(vehicle_id, access_controlled,
  control_systems_secured, passenger_area_monitored,
  maintenance_verified)`, `check_vehicle` → `TransitVehicleVerdict`
  (vehicle-access-uncontrolled, vehicle-control-unsecured,
  passenger-area-unmonitored, vehicle-maintenance-unverified).
- **Stations** — `TransitStation(station_id, access_controlled,
  surveillance_active, emergency_systems_verified,
  baggage_screening_active)`, `check_station` → `StationVerdict`
  (station-access-uncontrolled, station-surveillance-inactive,
  emergency-systems-unverified, baggage-screening-inactive).
- **Risk** — `score_transit_risk(operation, vehicle_verdict,
  station_verdict, intrusion)` → `TransitRisk` (intrusion 30,
  vehicle/station 20/reason, schedule 15, credentials 10).
- `TransitError`.

### S190 — Environmental and wildlife-protection security
- **Stations** — `MonitoringStation(station_id, sensor_data_authenticated,
  data_encrypted_in_transit, tamper_detected, station_access_controlled)`,
  `check_station` → `EnvironmentStationVerdict` (sensor-data-
  unauthenticated, data-unencrypted-in-transit, sensor-tamper-
  undetected, station-access-uncontrolled).
- **Zones** — `ProtectionZone(zone_id, boundary_monitored,
  access_controlled, patrol_active, intrusion_detected)`,
  `check_zone` → `ZoneVerdict` (boundary-unmonitored,
  zone-access-uncontrolled, patrol-inactive, intrusion-undetected).
- **Risk** — `score_environment_risk(operation, station_verdict,
  zone_verdict, poaching)` → `EnvironmentRisk` (poaching 30,
  station/zone 20/reason, compliance 15, incident-response 10).
- `EnvironmentError`.

### S191 — Immigration and identity-document security
- **Documents** — `IdentityDocument(document_id, document_authentic,
  issuer_verified, integrity_verified, access_restricted)`,
  `check_document` → `DocumentVerdict` (document-not-authentic,
  issuer-unverified, document-integrity-unverified,
  document-access-unrestricted).
- **Adjudication** — `AdjudicationRecord(case_id,
  applicant_identity_verified, decision_integrity_checked,
  audit_logged, access_controlled)`, `check_adjudication` →
  `AdjudicationVerdict` (applicant-identity-unverified,
  decision-integrity-unchecked, adjudication-not-audited,
  adjudication-access-uncontrolled).
- **Risk** — `score_immigration_risk(operation, document_verdict,
  adjudication_verdict, forgery)` → `ImmigrationRisk` (forgery 30,
  document/adjudication 20/reason, registry 15, biometric 10).
- `ImmigrationError`.

### S192 — Tax and fiscal-administration security
- **Filings** — `TaxFiling(filing_id, filing_integrity_verified,
  taxpayer_identity_verified, data_encrypted, access_restricted)`,
  `check_filing` → `FilingVerdict` (filing-integrity-unverified,
  taxpayer-identity-unverified, filing-data-unencrypted,
  filing-access-unrestricted).
- **Revenue** — `RevenueRecord(record_id, amount_verified,
  payment_authenticated, reconciliation_performed, audit_logged)`,
  `check_revenue` → `RevenueVerdict` (revenue-amount-unverified,
  payment-unauthenticated, reconciliation-not-performed,
  revenue-not-audited).
- **Risk** — `score_tax_risk(operation, filing_verdict,
  revenue_verdict, fraud)` → `TaxRisk` (fraud 30, filing/revenue
  20/reason, reporting 15, system-access 10).
- `TaxError`.

### S193 — Corrections and detention-facility security
- **Facilities** — `FacilityRecord(facility_id, perimeter_secured,
  access_controlled, surveillance_active, systems_access_controlled)`,
  `check_facility` → `CorrectionsFacilityVerdict` (perimeter-unsecured,
  facility-access-uncontrolled, surveillance-inactive,
  systems-access-uncontrolled).
- **Inmates** — `InmateRecord(inmate_id, identity_verified,
  custody_class_correct, movement_documented,
  record_access_restricted)`, `check_inmate` → `InmateVerdict`
  (inmate-identity-unverified, custody-class-incorrect,
  movement-undocumented, record-access-unrestricted).
- **Risk** — `score_corrections_risk(operation, facility_verdict,
  inmate_verdict, escape)` → `CorrectionsRisk` (escape 30,
  facility/inmate 20/reason, credentials 15, release-auth 10).
- `CorrectionsError`.

### S194 — Commerce and online-marketplace security
- **Transactions** — `CommerceTransaction(transaction_id,
  payment_authenticated, transaction_integrity_verified,
  dispute_recorded, data_encrypted)`, `check_transaction` →
  `CommerceTransactionVerdict` (payment-unauthenticated,
  transaction-integrity-unverified, dispute-not-recorded,
  transaction-data-unencrypted).
- **Sellers** — `SellerRecord(seller_id, identity_verified,
  listings_authenticity_checked, access_controlled,
  reputation_audited)`, `check_seller` → `SellerVerdict`
  (seller-identity-unverified, listings-authenticity-unchecked,
  seller-access-uncontrolled, seller-reputation-unaudited).
- **Risk** — `score_commerce_risk(operation, transaction_verdict,
  seller_verdict, fraud)` → `CommerceRisk` (fraud 30,
  transaction/seller 20/reason, fraud-detected 15, buyer-protection 10).
- `CommerceError`.

**Principles (LL-39):** Aerospace security is command and link
integrity; mass-transit security is vehicle and facility integrity;
environment security is data and boundary integrity; immigration
security is document and adjudication integrity; tax security is filing
and revenue integrity; corrections security is facility and custody
integrity; commerce security is transaction and seller integrity.

- Verified: 126 tests across the 7 S188–S194 suites pass
  (aerospace_security, transit_security, environment_security,
  immigration_security, tax_security, corrections_security,
  commerce_security).

## S195–S200: Banking/financial, hospital/healthcare, education/academic, hospitality/travel, labor/workplace, and faith/charity/nonprofit security

### S195 — Banking and financial-institution security
- **Accounts** — `CustomerAccount(account_id, encryption_at_rest,
  access_restricted, transaction_authenticated, audit_logged)`,
  `check_account` → `AccountVerdict` (account-unencrypted,
  account-access-unrestricted, transaction-unauthenticated,
  account-not-audited).
- **Ledgers** — `LedgerEntry(entry_id, entry_integrity_verified,
  dual_authorized, reconciliation_performed, tamper_evident)`,
  `check_ledger` → `LedgerVerdict` (ledger-integrity-unverified,
  ledger-not-dual-authorized, ledger-not-reconciled,
  ledger-not-tamper-evident).
- **Risk** — `score_banking_risk(operation, account_verdict,
  ledger_verdict, fraud)` → `BankingRisk` (fraud 30, account/ledger
  20/reason, fraud-detection 15, compliance 10).
- `BankingError`.

### S196 — Hospital and healthcare-organization security
- **Records** — `PatientRecord(record_id, encryption_at_rest,
  access_restricted, access_audited, integrity_verified)`,
  `check_record` → `RecordVerdict` (patient-record-unencrypted,
  patient-record-access-unrestricted, patient-record-not-audited,
  patient-record-integrity-unverified).
- **Devices** — `MedicalDevice(device_id, firmware_verified,
  access_controlled, network_isolated, data_encrypted)`,
  `check_device` → `HospitalDeviceVerdict` (device-firmware-unverified,
  device-access-uncontrolled, device-network-unisolated,
  device-data-unencrypted).
- **Risk** — `score_hospital_risk(operation, record_verdict,
  device_verdict, breach)` → `HospitalRisk` (breach 30, record/device
  20/reason, clinical-workflow 15, staff-credentials 10).
- `HospitalError`.
- **Collision note:** `MedicalDevice`, `DeviceVerdict`, `check_device`
  collide with existing modules and are aliased as
  `HospitalMedicalDevice`, `HospitalDeviceVerdict`,
  `check_hospital_device`.

### S197 — Education and academic-institution security
- **Students** — `StudentRecord(record_id, encryption_at_rest,
  access_restricted, integrity_verified, audit_logged)`,
  `check_student` → `StudentVerdict` (student-record-unencrypted,
  student-record-access-unrestricted,
  student-record-integrity-unverified, student-record-not-audited).
- **Research** — `ResearchData(data_id, access_controlled,
  integrity_verified, provenance_documented, data_encrypted)`,
  `check_research` → `ResearchVerdict` (research-access-uncontrolled,
  research-integrity-unverified, research-provenance-undocumented,
  research-data-unencrypted).
- **Risk** — `score_education_risk(operation, student_verdict,
  research_verdict, breach)` → `EducationRisk` (breach 30,
  student/research 20/reason, learning-platform 15,
  academic-integrity 10).
- `EducationError`.

### S198 — Hospitality and travel security
- **Reservations** — `Reservation(reservation_id, guest_data_encrypted,
  reservation_integrity_verified, access_restricted, audit_logged)`,
  `check_reservation` → `ReservationVerdict` (guest-data-unencrypted,
  reservation-integrity-unverified, reservation-access-unrestricted,
  reservation-not-audited).
- **Access** — `GuestAccess(access_id, access_controlled,
  credentials_verified, access_audited, physical_security_verified)`,
  `check_access` → `HospitalityAccessVerdict` (guest-access-
  uncontrolled, access-credentials-unverified, access-not-audited,
  physical-security-unverified).
- **Risk** — `score_hospitality_risk(operation, reservation_verdict,
  access_verdict, breach)` → `HospitalityRisk` (breach 30,
  reservation/access 20/reason, payment 15, property-systems 10).
- `HospitalityError`.
- **Collision note:** `AccessVerdict`, `check_access` collide with
  existing modules and are aliased as `HospitalityAccessVerdict`,
  `check_hospitality_access`.

### S199 — Labor and workplace security
- **Employees** — `EmployeeRecord(record_id, encryption_at_rest,
  access_restricted, integrity_verified, audit_logged)`,
  `check_employee` → `EmployeeVerdict` (employee-record-unencrypted,
  employee-record-access-unrestricted, employee-record-integrity-
  unverified, employee-record-not-audited).
- **Workplaces** — `WorkplaceEnvironment(workplace_id, access_controlled,
  safety_systems_verified, systems_access_controlled,
  monitoring_compliant)`, `check_workplace` → `WorkplaceVerdict`
  (workplace-access-uncontrolled, workplace-safety-unverified,
  workplace-systems-uncontrolled, workplace-monitoring-noncompliant).
- **Risk** — `score_labor_risk(operation, employee_verdict,
  workplace_verdict, breach)` → `LaborRisk` (breach 30, employee/
  workplace 20/reason, hr-system 15, compliance 10).
- `LaborError`.

### S200 — Faith, charity, and nonprofit security
- **Donations** — `DonationRecord(donation_id, amount_verified,
  donor_data_encrypted, receipt_integrity_verified, audit_logged)`,
  `check_donation` → `DonationVerdict` (donation-amount-unverified,
  donor-data-unencrypted, receipt-integrity-unverified,
  donation-not-audited).
- **Community** — `CommunityRecord(record_id, data_encrypted,
  access_restricted, integrity_verified, access_audited)`,
  `check_community` → `CommunityVerdict` (community-data-unencrypted,
  community-access-unrestricted, community-integrity-unverified,
  community-not-audited).
- **Risk** — `score_faith_risk(operation, donation_verdict,
  community_verdict, misappropriation)` → `FaithRisk` (misappropriation
  30, donation/community 20/reason, facility 15, governance 10).
- `FaithError`.

**Principles (LL-40):** Banking security is account and ledger
integrity; hospital security is patient-record and device integrity;
education security is student-record and research integrity;
hospitality security is reservation and guest-access integrity; labor
security is employee-record and workplace integrity; faith/charity
security is donation and community integrity.

- Verified: 108 tests across the 6 S195–S200 suites pass
  (banking_security, hospital_security, education_security,
  hospitality_security, labor_security, faith_security).

## S201–S206: Petroleum/refining, chemical/industrial-lab, natural-hazard/disaster, judicial/court, military/defense, and intelligence/espionage security

### S201 — Petroleum, oil/gas, and refining security
- **Facilities** — `ExtractionFacility(facility_id, access_controlled,
  safety_systems_verified, environmental_controls_verified,
  systems_access_controlled)`, `check_facility` →
  `PetroleumFacilityVerdict` (facility-access-uncontrolled,
  safety-systems-unverified, environmental-controls-unverified,
  systems-access-uncontrolled).
- **Refineries** — `RefineryOperation(refinery_id, process_control_secured,
  safety_interlocks_verified, product_integrity_checked, audit_logged)`,
  `check_refinery` → `RefineryVerdict` (process-control-unsecured,
  safety-interlocks-unverified, product-integrity-unchecked,
  refinery-not-audited).
- **Risk** — `score_petroleum_risk(operation, facility_verdict,
  refinery_verdict, incident)` → `PetroleumRisk` (incident 30,
  facility/refinery 20/reason, pipeline 15, compliance 10).
- `PetroleumError`.
- **Collision note:** `FacilityVerdict`, `check_facility` collide and
  are aliased as `PetroleumFacilityVerdict`,
  `check_petroleum_facility`.

### S202 — Chemical manufacturing and industrial-laboratory security
- **Facilities** — `ProductionFacility(facility_id, access_controlled,
  process_control_secured, safety_systems_verified,
  environmental_controls_verified)`, `check_facility` →
  `ChemicalFacilityVerdict` (facility-access-uncontrolled,
  process-control-unsecured, safety-systems-unverified,
  environmental-controls-unverified).
- **Materials** — `HazardousMaterial(material_id, inventory_accounted,
  storage_secured, handling_procedures_verified, transfer_documented)`,
  `check_material` → `ChemicalMaterialVerdict`
  (material-inventory-unaccounted, material-storage-unsecured,
  handling-procedures-unverified, material-transfer-undocumented).
- **Risk** — `score_chemical_risk(operation, facility_verdict,
  material_verdict, diversion)` → `ChemicalRisk` (diversion 30,
  facility/material 20/reason, laboratory 15, compliance 10).
- `ChemicalError`.
- **Collision note:** `FacilityVerdict`, `MaterialVerdict`,
  `check_facility`, `check_material` collide and are aliased as
  `ChemicalFacilityVerdict`, `ChemicalMaterialVerdict`,
  `check_chemical_facility`, `check_chemical_material`.

### S203 — Natural-hazard and disaster-response security
- **Alerts** — `HazardAlert(alert_id, detection_verified,
  alert_authenticated, distribution_verified,
  public_communication_secured)`, `check_alert` →
  `DisasterAlertVerdict` (hazard-detection-unverified,
  alert-unauthenticated, alert-distribution-unverified,
  public-communication-unsecured).
- **Resources** — `ResponseResource(resource_id, dispatch_verified,
  resource_integrity_checked, communications_secured,
  redeployment_audited)`, `check_resource` → `ResourceVerdict`
  (resource-dispatch-unverified, resource-integrity-unchecked,
  resource-communications-unsecured, resource-redeployment-unaudited).
- **Risk** — `score_disaster_risk(operation, alert_verdict,
  resource_verdict, spoofing)` → `DisasterRisk` (spoofing 30,
  alert/resource 20/reason, evacuation 15, situational-awareness 10).
- `DisasterError`.
- **Collision note:** `AlertVerdict`, `check_alert` collide and are
  aliased as `DisasterAlertVerdict`, `check_disaster_alert`.

### S204 — Judicial and court-system security
- **Dockets** — `CaseDocket(docket_id, record_integrity_verified,
  access_restricted, audit_logged, confidentiality_protected)`,
  `check_docket` → `DocketVerdict` (docket-integrity-unverified,
  docket-access-unrestricted, docket-not-audited,
  docket-confidentiality-unprotected).
- **Hearings** — `HearingSession(hearing_id, proceeding_integrity_verified,
  recording_secured, participant_access_controlled,
  ruling_integrity_checked)`, `check_hearing` → `HearingVerdict`
  (proceeding-integrity-unverified, hearing-recording-unsecured,
  participant-access-uncontrolled, ruling-integrity-unchecked).
- **Risk** — `score_judicial_risk(operation, docket_verdict,
  hearing_verdict, tampering)` → `JudicialRisk` (tampering 30,
  docket/hearing 20/reason, officer-credentials 15,
  public-record-integrity 10).
- `JudicialError`.

### S205 — Military and defense-operations security
- **Bases** — `MilitaryBase(base_id, perimeter_secured, access_controlled,
  surveillance_active, systems_access_controlled)`, `check_base` →
  `BaseVerdict` (base-perimeter-unsecured, base-access-uncontrolled,
  base-surveillance-inactive, base-systems-uncontrolled).
- **Systems** — `CombatSystem(system_id, command_authorization_verified,
  systems_secured, integrity_checked, access_controlled)`,
  `check_system` → `MilitarySystemVerdict` (system-command-unauthorized,
  system-unsecured, system-integrity-unchecked,
  system-access-uncontrolled).
- **Risk** — `score_military_risk(operation, base_verdict,
  system_verdict, compromise)` → `MilitaryRisk` (compromise 30,
  base/system 20/reason, command-control 15, personnel-credentials 10).
- `MilitaryError`.
- **Collision note:** `SystemVerdict`, `check_system` collide and are
  aliased as `MilitarySystemVerdict`, `check_military_system`.

### S206 — Intelligence and espionage security
- **Documents** — `ClassifiedDocument(document_id,
  classification_enforced, clearance_verified, access_restricted,
  handling_audited)`, `check_document` →
  `IntelligenceDocumentVerdict` (classification-not-enforced,
  clearance-unverified, document-access-unrestricted,
  document-handling-unaudited).
- **Agents** — `AgentRecord(agent_id, identity_protected,
  communications_secured, access_restricted, handling_audited)`,
  `check_agent` → `IntelligenceAgentVerdict` (agent-identity-unprotected,
  agent-communications-unsecured, agent-record-access-unrestricted,
  agent-handling-unaudited).
- **Risk** — `score_intelligence_risk(operation, document_verdict,
  agent_verdict, exposure)` → `IntelligenceRisk` (exposure 30,
  document/agent 20/reason, operation-plan 15, counterintelligence 10).
- `IntelligenceError`.
- **Collision note:** `AgentVerdict`, `DocumentVerdict`, `check_agent`,
  `check_document` collide and are aliased as
  `IntelligenceAgentVerdict`, `IntelligenceDocumentVerdict`,
  `check_intelligence_agent`, `check_intelligence_document`.

**Principles (LL-41):** Petroleum security is operational and process
integrity; chemical security is process and material accountability;
disaster security is alert and response integrity; judicial security is
docket and hearing integrity; military security is base and combat-
system integrity; intelligence security is classified-information and
agent integrity.

- Verified: 108 tests across the 6 S201–S206 suites pass
  (petroleum_security, chemical_security, disaster_security,
  judicial_security, military_security, intelligence_security).

## S207–S212: Airline/airport, telecom-carrier/fiber/undersea, GDPR/privacy-compliance, auction/exchange, marine/ocean, and humanitarian/peacekeeping/relief security

### S207 — Airline and airport-operations security
- **Reservations** — `FlightReservation(reservation_id,\
  passenger_data_encrypted, reservation_integrity_verified,\
  access_restricted, audit_logged)`, `check_reservation` →\
  `AirlineReservationVerdict` (passenger-data-unencrypted,\
  reservation-integrity-unverified, reservation-access-unrestricted,\
  reservation-not-audited).
- **Airports** — `AirportOperation(operation_id, access_controlled,\
  screening_active, baggage_screened, surveillance_active)`,\
  `check_airport` → `AirportVerdict` (airport-access-uncontrolled,\
  screening-inactive, baggage-unscreened, surveillance-inactive).
- **Risk** — `score_airline_risk(operation, reservation_verdict,\
  airport_verdict, breach)` → `AirlineRisk` (breach 30,\
  reservation/airport 20/reason, crew-credentials 15, cargo-manifest 10).
- `AirlineError`.
- **Collision note:** `ReservationVerdict`, `check_reservation` collide\
  with `hospitality_security` and are aliased as\
  `AirlineReservationVerdict`, `check_airline_reservation`.

### S208 — Telecom-carrier, fiber, and undersea-cable security
- **Backbones** — `FiberBackbone(backbone_id, integrity_checked,\
  access_controlled, tap_detected, encryption_enabled)`,\
  `check_backbone` → `BackboneVerdict` (backbone-integrity-unchecked,\
  backbone-access-uncontrolled, backbone-tap-undetected,\
  backbone-unencrypted).
- **Cables** — `UnderseaCable(cable_id, landfall_access_controlled,\
  cable_integrity_checked, landing_station_secured, monitoring_active)`,\
  `check_cable` → `CableVerdict` (landfall-access-uncontrolled,\
  cable-integrity-unchecked, landing-station-unsecured,\
  cable-monitoring-inactive).
- **Risk** — `score_carrier_risk(operation, backbone_verdict,\
  cable_verdict, interception)` → `CarrierRisk` (interception 30,\
  backbone/cable 20/reason, network-operations 15, compliance 10).
- `CarrierError`.

### S209 — GDPR and data-protection-compliance security
- **Processing** — `DataProcessing(processing_id,\
  lawful_basis_documented, consent_captured, data_minimized,\
  retention_policy_enforced)`, `check_processing` →\
  `ProcessingVerdict` (lawful-basis-undocumented, consent-not-captured,\
  data-not-minimized, retention-policy-unenforced).
- **Rights** — `SubjectRights(rights_case_id, access_requests_fulfilled,\
  erasure_requests_fulfilled, portability_requests_fulfilled,\
  response_time_compliant)`, `check_rights` → `RightsVerdict`\
  (access-requests-unfulfilled, erasure-requests-unfulfilled,\
  portability-requests-unfulfilled, response-time-noncompliant).
- **Risk** — `score_gdpr_risk(operation, processing_verdict,\
  rights_verdict, data_breach)` → `GdprRisk` (data-breach 30,\
  processing/rights 20/reason, transfer-mechanism 15,\
  breach-notification 10).
- `GdprError`.

### S210 — Auction and trading-exchange security
- **Bids** — `BidRecord(bid_id, bidder_identity_verified,\
  bid_integrity_verified, anti_spoofing_enabled, audit_logged)`,\
  `check_bid` → `AuctionBidVerdict` (bidder-identity-unverified,\
  bid-integrity-unverified, bid-spoofing-possible, bid-not-audited).
- **Settlements** — `Settlement(settlement_id, settlement_verified,\
  transfer_authenticated, escrow_secured, reconciliation_complete)`,\
  `check_settlement` → `AuctionSettlementVerdict`\
  (settlement-unverified, transfer-unauthenticated, escrow-unsecured,\
  reconciliation-incomplete).
- **Risk** — `score_auction_risk(operation, bid_verdict,\
  settlement_verdict, fraud)` → `AuctionRisk` (fraud 30,\
  bid/settlement 20/reason, market-monitoring 15,\
  manipulation-detection 10).
- `AuctionError`.
- **Collision note:** `BidVerdict`, `check_bid` collide with\
  `adtech_security`; `SettlementVerdict`, `check_settlement` collide\
  with `market_security`. All four are aliased as `AuctionBidVerdict`,\
  `check_auction_bid`, `AuctionSettlementVerdict`,\
  `check_auction_settlement`.

### S211 — Marine and ocean-ecosystem security
- **Catch** — `CatchRecord(record_id, catch_accounted, quota_compliant,\
  reporting_verified, audit_logged)`, `check_catch` → `CatchVerdict`\
  (catch-unaccounted, quota-noncompliant, reporting-unverified,\
  catch-not-audited).
- **Vessels** — `MarineVessel(vessel_id, tracking_active,\
  identification_verified, activity_monitored,\
  area_restrictions_respected)`, `check_vessel` → `VesselVerdict`\
  (vessel-tracking-inactive, vessel-identification-unverified,\
  vessel-activity-unmonitored, area-restrictions-violated).
- **Risk** — `score_marine_risk(operation, catch_verdict,\
  vessel_verdict, poaching)` → `MarineRisk` (poaching 30,\
  catch/vessel 20/reason, protected-area 15, pollution-controls 10).
- `MarineError`.

### S212 — Humanitarian, peacekeeping, and relief-operation security
- **Convoys** — `ConvoyMission(mission_id, route_security_verified,\
  convoy_escort_provided, cargo_integrity_verified,\
  communication_secured)`, `check_convoy` → `ConvoyVerdict`\
  (route-security-unverified, convoy-escort-absent,\
  cargo-integrity-unverified, communication-unsecured).
- **Distribution** — `AidDistribution(distribution_id, access_controlled,\
  beneficiary_identity_verified, diversion_prevented,\
  distribution_audited)`, `check_distribution` → `DistributionVerdict`\
  (distribution-access-uncontrolled, beneficiary-identity-unverified,\
  aid-diversion-possible, distribution-not-audited).
- **Risk** — `score_humanitarian_risk(operation, convoy_verdict,\
  distribution_verdict, attack)` → `HumanitarianRisk` (attack 30,\
  convoy/distribution 20/reason, personnel-protection 15,\
  neutrality 10).
- `HumanitarianError`.

**Principles (LL-42):** Airline security is reservation and screening\
integrity; carrier security is backbone and cable integrity; GDPR\
security is lawful-processing and subject-rights integrity; auction\
security is bid and settlement integrity; marine security is catch and\
vessel integrity; humanitarian security is convoy and aid-distribution\
integrity.

- Verified: 108 tests across the 6 S207–S212 suites pass\
  (airline_security, carrier_security, gdpr_security, auction_security,\
  marine_security, humanitarian_security).

## S213–S218: Counterterrorism/extremism, diplomacy/missions, pharmaceutical/drug-supply, food-defense, wildlife/natural-resource-crime, and journalism/press-freedom security

### S213 — Counterterrorism and violent-extremism security
- **Threats** — `ThreatProfile(profile_id, monitoring_active,\
  radicalization_assessed, threat_identified, reporting_channels_secured)`,\
  `check_threat` → `ThreatVerdict` (threat-monitoring-inactive,\
  radicalization-unassessed, threat-unidentified,\
  reporting-channels-unsecured).
- **Interdictions** — `PlotInterdiction(action_id, plot_detected,\
  interdiction_authorized, operational_integrity_verified,\
  evidence_preserved)`, `check_interdiction` → `InterdictionVerdict`\
  (plot-undetected, interdiction-unauthorized,\
  operational-integrity-unverified, evidence-not-preserved).
- **Risk** — `score_counterterror_risk(operation, threat_verdict,\
  interdiction_verdict, attack)` → `CounterterrorRisk` (attack 30,\
  threat/interdiction 20/reason, target-hardening 15,\
  intelligence-fusion 10).
- `CounterterrorError`.

### S214 — Diplomacy and diplomatic-mission security
- **Facilities** — `MissionFacility(facility_id, compound_secured,\
  access_controlled, surveillance_active, panic_alert_ready)`,\
  `check_facility` → `DiplomacyFacilityVerdict` (compound-unsecured,\
  mission-access-uncontrolled, surveillance-inactive,\
  panic-alert-unready).
- **Communications** — `DiplomaticCommunication(channel_id,\
  encryption_enabled, channel_integrity_verified, access_restricted,\
  audit_logged)`, `check_communication` → `CommunicationVerdict`\
  (communication-unencrypted, communication-integrity-unverified,\
  communication-access-unrestricted, communication-not-audited).
- **Risk** — `score_diplomacy_risk(operation, facility_verdict,\
  communication_verdict, breach)` → `DiplomacyRisk` (breach 30,\
  facility/communication 20/reason, personnel 15, immunity 10).
- `DiplomacyError`.
- **Collision note:** `FacilityVerdict`, `check_facility` collide with\
  `chemical_security` and `corrections_security` and are aliased as\
  `DiplomacyFacilityVerdict`, `check_diplomacy_facility`.

### S215 — Pharmaceutical and drug-supply security
- **Sites** — `ManufacturingSite(site_id, access_controlled,\
  batch_integrity_verified, quality_systems_active, audit_logged)`,\
  `check_site` → `PharmaSiteVerdict` (site-access-uncontrolled,\
  batch-integrity-unverified, quality-systems-inactive,\
  site-not-audited).
- **Shipments** — `ColdChainShipment(shipment_id, temperature_maintained,\
  integrity_verified, tamper_evident, custody_audited)`,\
  `check_shipment` → `PharmaShipmentVerdict` (cold-chain-temperature-\
  breach, shipment-integrity-unverified, shipment-tamper-not-evident,\
  shipment-custody-unaudited).
- **Risk** — `score_pharma_risk(operation, site_verdict,\
  shipment_verdict, diversion)` → `PharmaRisk` (diversion 30,\
  site/shipment 20/reason, distribution 15, provenance 10).
- `PharmaError`.
- **Collision note:** `SiteVerdict`, `check_site` collide with\
  `mining_security`; `ShipmentVerdict`, `check_shipment` collide with\
  `logistics_security`. All four are aliased as `PharmaSiteVerdict`,\
  `check_pharma_site`, `PharmaShipmentVerdict`, `check_pharma_shipment`.

### S216 — Food-defense and food-safety security
- **Production** — `ProductionLine(line_id, access_controlled,\
  contamination_prevented, sanitation_verified, audit_logged)`,\
  `check_production` → `ProductionVerdict` (production-access-\
  uncontrolled, contamination-possible, sanitation-unverified,\
  production-not-audited).
- **Storage** — `StorageFacility(facility_id, access_controlled,\
  temperature_controlled, integrity_verified, tamper_evident)`,\
  `check_storage` → `FoodStorageVerdict` (storage-access-uncontrolled,\
  temperature-uncontrolled, storage-integrity-unverified,\
  storage-tamper-not-evident).
- **Risk** — `score_food_risk(operation, production_verdict,\
  storage_verdict, adulteration)` → `FoodRisk` (adulteration 30,\
  production/storage 20/reason, distribution 15, provenance 10).
- `FoodError`.
- **Collision note:** `StorageVerdict` collides with\
  `client_side_security` and is aliased as `FoodStorageVerdict`.

### S217 — Wildlife and natural-resource crime security
- **Patrols** — `PatrolAssignment(assignment_id, patrol_active,\
  area_coverage_verified, detection_active, reporting_secured)`,\
  `check_patrol` → `PatrolVerdict` (patrol-inactive,\
  area-coverage-unverified, detection-inactive, reporting-unsecured).
- **Inventories** — `ResourceInventory(inventory_id, stock_accounted,\
  harvest_reported, trade_transit_controlled, audit_logged)`,\
  `check_inventory` → `InventoryVerdict` (stock-unaccounted,\
  harvest-unreported, trade-transit-uncontrolled,\
  inventory-not-audited).
- **Risk** — `score_wildlife_risk(operation, patrol_verdict,\
  inventory_verdict, trafficking)` → `WildlifeRisk` (trafficking 30,\
  patrol/inventory 20/reason, enforcement 15, community-engagement 10).
- `WildlifeError`.

### S218 — Journalism and press-freedom security
- **Sources** — `SourceProtection(protection_id, source_identity_protected,\
  communications_secured, access_restricted, audit_logged)`,\
  `check_source` → `JournalismSourceVerdict` (source-identity-\
  unprotected, source-communications-unsecured,\
  source-access-unrestricted, source-not-audited).
- **Newsrooms** — `NewsroomIntegrity(newsroom_id,\
  editorial_integrity_verified, access_controlled, reporting_verified,\
  surveillance_detected)`, `check_newsroom` → `NewsroomVerdict`\
  (editorial-integrity-unverified, newsroom-access-uncontrolled,\
  reporting-unverified, surveillance-undetected).
- **Risk** — `score_journalism_risk(operation, source_verdict,\
  newsroom_verdict, attack)` → `JournalismRisk` (attack 30,\
  source/newsroom 20/reason, reporter-safety 15, legal-defense 10).
- `JournalismError`.
- **Collision note:** `SourceVerdict`, `check_source` collide with\
  `siem_security` and are aliased as `JournalismSourceVerdict`,\
  `check_journalism_source`.

**Principles (LL-43):** Counterterror security is threat-lifecycle
integrity; diplomacy security is facility and communication integrity;
pharma security is manufacturing and cold-chain integrity; food security
is production and storage integrity; wildlife security is patrol and
inventory integrity; journalism security is source-protection and
newsroom integrity.

- Verified: 108 tests across the 6 S213–S218 suites pass\
  (counterterror_security, diplomacy_security, pharma_security,\
  food_security, wildlife_security, journalism_security). This closes\
  the remaining distinct security-domain coverage.

## S219–S224: AI/LLM engineering — inference/serving, prompting, RAG, evaluation, embeddings, fine-tuning/alignment

### S219 — LLM inference and serving engineering
- **Sampling** — `SamplingConfig(sampling_id, temperature_valid,\
  top_p_valid, max_tokens_positive, repetition_penalty_valid)`,\
  `check_sampling` → `SamplingVerdict` (temperature-invalid,\
  top-p-invalid, max-tokens-nonpositive, repetition-penalty-invalid).
- **Serving** — `InferenceService(service_id, model_loaded,\
  kv_cache_enabled, batching_enabled, quantization_enabled)`,\
  `check_service` → `ServiceVerdict` (model-not-loaded,\
  kv-cache-disabled, batching-disabled, quantization-disabled).
- **Risk** — `score_inference_risk(request, sampling_verdict,\
  service_verdict, failure)` → `InferenceRisk` (failure 30,\
  sampling/serving 20/reason, routing 15, budget 10).
- `LlmInferenceError`.
- **Collision note:** `InferenceService` collides with `mlops_security`\
  and is aliased as `LlmInferenceService`.

### S220 — Prompt engineering
- **Templates** — `PromptTemplate(template_id, system_prompt_present,\
  variables_declared, token_budget_valid, output_format_declared)`,\
  `check_template` → `TemplateVerdict` (system-prompt-missing,\
  variables-undeclared, token-budget-invalid,\
  output-format-undeclared).
- **Strategies** — `PromptStrategy(strategy_id, chain_of_thought,\
  few_shot_examples, self_consistency, delimiters_safe)`,\
  `check_strategy` → `StrategyVerdict` (chain-of-thought-absent,\
  few-shot-absent, self-consistency-absent, delimiters-unsafe).
- **Risk** — `score_prompt_risk(request, template_verdict,\
  strategy_verdict, degradation)` → `PromptRisk` (degradation 30,\
  template/strategy 20/reason, user-prompt 15, instruction 10).
- `PromptError`.

### S221 — RAG engineering
- **Chunks** — `DocumentChunk(chunk_id, text_present, metadata_attached,\
  chunk_size_valid, overlap_configured)`, `check_chunk` →\
  `ChunkVerdict` (chunk-text-missing, chunk-metadata-missing,\
  chunk-size-invalid, chunk-overlap-unconfigured).
- **Index** — `RetrievalIndex(index_id, embeddings_built,\
  index_searchable, freshness_verified, reranker_enabled)`,\
  `check_index` → `IndexVerdict` (embeddings-not-built,\
  index-not-searchable, index-stale, reranker-disabled).
- **Risk** — `score_rag_risk(query, chunk_verdict, index_verdict,\
  retrieval_failure)` → `RagRisk` (retrieval-failure 30,\
  chunk/index 20/reason, top-k 15, grounding 10).
- `RagError`.
- **Collision note:** `check_index` collides with `embedding_engineering`\
  and is aliased as `check_rag_index`.

### S222 — LLM evaluation engineering
- **Cases** — `EvalCase(case_id, prompt_present, expected_present,\
  deterministic, rubric_defined)`, `check_case` → `EvalCaseVerdict`\
  (case-prompt-missing, case-expected-missing, case-nondeterministic,\
  case-rubric-undefined).
- **Metrics** — `EvalMetric(metric_id, metric_defined, value_finite,\
  threshold_set, aggregated_correctly)`, `check_metric` →\
  `MetricVerdict` (metric-undefined, metric-value-nonfinite,\
  metric-threshold-unset, metric-aggregation-invalid).
- **Risk** — `score_eval_risk(suite, case_verdict, metric_verdict,\
  regression)` → `EvalRisk` (regression 30, case/metric 20/reason,\
  coverage 15, gating 10).
- `LlmEvalError`.
- **Collision note:** `EvalCase` collides with `swarm_eval`;\
  `CaseVerdict` and `check_case` collide with `legal_security`. All\
  three are aliased as `LlmEvalCase`, `EvalCaseVerdict`,\
  `check_eval_case`.

### S223 — Embedding and vector-search engineering
- **Models** — `EmbeddingModel(model_id, dimension_valid,\
  normalization_enabled, batching_configured, quality_verified)`,\
  `check_model` → `ModelVerdict` (dimension-invalid,\
  normalization-disabled, batching-unconfigured, quality-unverified).
- **Indexes** — `VectorIndex(index_id, vectors_indexed, searchable,\
  recall_verified, distance_metric_set)`, `check_index` →\
  `VectorIndexVerdict` (vectors-not-indexed, index-not-searchable,\
  recall-unverified, distance-metric-unset).
- **Risk** — `score_embedding_risk(query, model_verdict,\
  index_verdict, degradation)` → `EmbeddingRisk` (degradation 30,\
  model/index 20/reason, top-k 15, normalization 10).
- `EmbeddingError`.
- **Collision note:** `check_index` collides with `rag_engineering`\
  and is aliased as `check_embedding_index`.

### S224 — Fine-tuning and alignment engineering
- **Config** — `FineTuningConfig(config_id, method_valid,\
  learning_rate_valid, epochs_positive, regularization_set)`,\
  `check_config` → `ConfigVerdict` (method-invalid,\
  learning-rate-invalid, epochs-nonpositive, regularization-unset).
- **Dataset** — `TrainingDataset(dataset_id, samples_present,\
  labels_balanced, leakage_checked, quality_verified)`,\
  `check_dataset` → `DatasetVerdict` (samples-missing,\
  labels-imbalanced, leakage-unchecked, quality-unverified).
- **Risk** — `score_finetune_risk(operation, config_verdict,\
  dataset_verdict, alignment_failure)` → `FinetuneRisk`\
  (alignment-failure 30, config/dataset 20/reason, procedure 15,\
  checkpointing 10).
- `FinetuneError`.

**Principles (LL-44):** LLM inference is sampling and serving integrity;
prompt engineering is template and strategy integrity; RAG is chunk and
index integrity; evaluation is case and metric integrity; embeddings is
model and index integrity; fine-tuning is config and dataset integrity.

- Verified: 108 tests across the 6 S219–S224 suites pass\
  (llm_inference, prompt_engineering, rag_engineering, llm_evaluation,\
  embedding_engineering, finetuning_engineering). 6 collisions aliased.

## S225–S228: AGI, AI skills, agentic systems, and neural-architecture engineering

### S225 — AGI engineering
- **Cycle** — `SelfImprovementCycle(cycle_id, improvement_verified,\
  capability_bounded, evaluation_active, rollback_ready)`,\
  `check_cycle` → `CycleVerdict` (improvement-unverified,\
  capability-unbounded, evaluation-inactive, rollback-unready).
- **Oversight** — `OversightArrangement(arrangement_id, oversight_scaled,\
  alignment_verified, deception_guarded, audit_logged)`,\
  `check_oversight` → `OversightVerdict` (oversight-unscaled,\
  alignment-unverified, deception-unguarded, oversight-not-audited).
- **Risk** — `score_agi_risk(operation, cycle_verdict, oversight_verdict,\
  misalignment)` → `AgiRisk` (misalignment 30, cycle/oversight 20/reason,\
  compute 15, coordination 10).
- `AgiError`.

### S226 — AI skills engineering
- **Skill** — `SkillDefinition(skill_id, capability_specified,\
  inputs_documented, outputs_documented, safety_assessed)`,\
  `check_skill` → `SkillVerdict` (capability-unspecified,\
  inputs-undocumented, outputs-undocumented, safety-unassessed).
- **Library** — `SkillLibrary(library_id, skills_catalogued,\
  composition_supported, retrieval_verified, version_controlled)`,\
  `check_library` → `LibraryVerdict` (skills-uncatalogued,\
  composition-unsupported, retrieval-unverified, version-uncontrolled).
- **Risk** — `score_skills_risk(acquisition, skill_verdict,\
  library_verdict, degradation)` → `SkillsRisk` (skill-degradation 30,\
  skill/library 20/reason, practice 15, composition 10).
- `AiSkillsError`.

### S227 — Agentic-systems engineering
- **Tool** — `ToolSchema(schema_id, parameters_declared, returns_documented,\
  permissions_scoped, failure_handled)`, `check_tool` → `ToolVerdict`\
  (parameters-undeclared, returns-undocumented, permissions-unscoped,\
  failure-unhandled).
- **Loop** — `AgentLoop(loop_id, planning_active, tool_calling_enabled,\
  reflection_active, max_steps_bounded)`, `check_loop` → `LoopVerdict`\
  (planning-inactive, tool-calling-disabled, reflection-inactive,\
  steps-unbounded).
- **Risk** — `score_agentic_risk(operation, tool_verdict, loop_verdict,\
  runaway)` → `AgenticRisk` (agent-runaway 30, tool/loop 20/reason,\
  goal 15, trajectory 10).
- `AgenticError`.

### S228 — Neural-architecture engineering
- **Layer** — `LayerConfig(layer_id, dimensions_valid, activation_set,\
  initialization_verified, regularization_set)`, `check_layer` →\
  `LayerVerdict` (dimensions-invalid, activation-unset,\
  initialization-unverified, regularization-unset).
- **Attention** — `AttentionConfig(config_id, heads_valid, head_dim_valid,\
  masking_configured, dropout_set)`, `check_attention` →\
  `AttentionVerdict` (heads-invalid, head-dim-invalid,\
  masking-unconfigured, dropout-unset).
- **Risk** — `score_architecture_risk(spec, layer_verdict,\
  attention_verdict, instability)` → `ArchitectureRisk`\
  (training-instability 30, layer/attention 20/reason, depth 15,\
  params 10).
- `NeuralArchitectureError`.

**Principles (LL-45):** AGI is cycle and oversight integrity; AI skills
is skill and library integrity; agentic systems is tool and loop
integrity; neural architecture is layer and attention integrity.

- Verified: 72 tests across the 4 S225–S228 suites pass\
  (agi_engineering, ai_skills, agentic_engineering, neural_architecture).\
  Zero collisions; no aliases needed.

## S229–S232: Model compression, distributed training, lifelong learning, and interpretability engineering

### S229 — Model compression and distillation engineering
- **Plan** — `CompressionPlan(plan_id, method_valid, ratio_targeted,\
  accuracy_retained, pruning_structured)`, `check_plan` → `PlanVerdict`\
  (method-invalid, ratio-untargeted, accuracy-unretained,\
  pruning-unstructured).
- **Artifact** — `CompressedArtifact(artifact_id, size_verified,\
  latency_verified, accuracy_verified, deployment_ready)`,\
  `check_artifact` → `ArtifactVerdict` (size-unverified, latency-unverified,\
  accuracy-unverified, deployment-unready).
- **Risk** — `score_compression_risk(job, plan_verdict, artifact_verdict,\
  accuracy_loss)` → `CompressionRisk` (accuracy-loss 30,\
  plan/artifact 20/reason, verification 15, regression 10).
- `CompressionError`.

### S230 — Distributed-training engineering
- **Cluster** — `ClusterSpec(spec_id, nodes_configured, sync_verified,\
  fault_tolerant, communication_secure)`, `check_spec` → `SpecVerdict`\
  (nodes-unconfigured, sync-unverified, fault-tolerance-missing,\
  communication-insecure).
- **Job** — `TrainingJob(job_id, spec, strategy_set, checkpoint_interval_set,\
  progress_tracked)`, `check_job` → `JobVerdict` (strategy-unset,\
  checkpoint-unset, progress-untracked).
- **Run** — `DistributedRun(run_id, job, throughput_verified,\
  wall_clock_bounded, completion_verified)`.
- **Risk** — `score_distributed_risk(run, spec_verdict, job_verdict,\
  stall)` → `DistributedRisk` (training-stall 30, cluster/job 20/reason,\
  throughput 15, completion 10).
- `DistributedError`.

### S231 — Lifelong (continual) learning engineering
- **Task** — `ContinualTask(task_id, task_identified,\
  distribution_represented, data_available, memory_budget_set)`,\
  `check_task` → `TaskVerdict` (task-unidentified,\
  distribution-unrepresented, data-unavailable, memory-budget-unset).
- **Program** — `LearningProgram(program_id, task, forgetting_guarded,\
  transfer_enabled, replay_configured)`, `check_program` →\
  `ProgramVerdict` (forgetting-unguarded, transfer-disabled,\
  replay-unconfigured).
- **Risk** — `score_lifelong_risk(program, task_verdict, program_verdict,\
  catastrophic_forgetting)` → `LifelongRisk` (catastrophic-forgetting 30,\
  task/program 20/reason, forgetting-guard 15, replay 10).
- `LifelongError`.

### S232 — Model interpretability and explainability engineering
- **Config** — `ExplanationConfig(config_id, method_selected,\
  coverage_configured, stability_configured, fidelity_configured)`,\
  `check_config` → `ConfigVerdict` (method-unselected,\
  coverage-unconfigured, stability-unconfigured, fidelity-unconfigured).
- **Report** — `ExplanationReport(report_id, explanation_present,\
  feature_mapped, fidelity_verified, stability_verified)`,\
  `check_report` → `ReportVerdict` (explanation-missing, feature-unmapped,\
  fidelity-unverified, stability-unverified).
- **Risk** — `score_interpretability_risk(operation, config_verdict,\
  report_verdict, unfaithful)` → `InterpretabilityRisk`\
  (explanation-unfaithful 30, config/report 20/reason, faithfulness 15,\
  traceability 10).
- `InterpretabilityError`.
- **Collision note:** `ConfigVerdict` and `check_config` collide with\
  `finetuning_engineering` and are aliased as\
  `InterpretabilityConfigVerdict` and `check_interpretability_config`.

**Principles (LL-46):** model compression is plan and artifact
integrity; distributed training is cluster and job integrity; lifelong
learning is task and program integrity; interpretability is config and
report integrity.

- Verified: 72 tests across the 4 S229–S232 suites pass\
  (model_compression_engineering, distributed_training_engineering,\
  lifelong_learning_engineering, interpretability_engineering).\
  2 collisions aliased.

## S233–S236: Data engineering, model lifecycle, knowledge engineering, reasoning/planning

### S233 — Data engineering for AI
- **Dataset** — `DatasetQuality(dataset_id, coverage_verified,\
  balance_verified, integrity_verified, drift_checked)`,\
  `check_dataset` → `DatasetVerdict` (coverage-unverified,\
  balance-unverified, integrity-unverified, drift-unchecked).
- **Labeling** — `LabelingConfig(config_id, schema_defined,\
  inter_annotator_verified, label_distribution_checked, label_budget_set)`,\
  `check_labeling` → `LabelingVerdict` (label-schema-undefined,\
  annotation-unverified, label-distribution-unchecked, label-budget-unset).
- **Risk** — `score_data_engineering_risk(pipeline, dataset_verdict,\
  labeling_verdict, data_corruption)` → `DataEngineeringRisk`\
  (data-corruption 30, dataset/labeling 20/reason, validation 15,\
  drift-monitoring 10).
- `DataEngineeringError`.
- **Collision note:** `DatasetVerdict` and `check_dataset` collide with\
  `finetuning_engineering` and are aliased as\
  `DataEngineeringDatasetVerdict` and `check_data_dataset`.

### S234 — Model lifecycle and MLOps engineering
- **Registry** — `ModelRegistry(registry_id, model_catalogued,\
  version_tracked, metadata_complete, lineage_recorded)`,\
  `check_registry` → `RegistryVerdict` (model-uncatalogued,\
  version-untracked, metadata-incomplete, lineage-unrecorded).
- **Deployment** — `DeploymentConfig(config_id, deployment_configured,\
  routing_configured, rollback_configured, monitoring_configured)`,\
  `check_deployment` → `DeploymentVerdict` (deployment-unconfigured,\
  routing-unconfigured, rollback-unconfigured, monitoring-unconfigured).
- **Risk** — `score_lifecycle_risk(lifecycle, registry_verdict,\
  deployment_verdict, failed_deployment)` → `LifecycleRisk`\
  (failed-deployment 30, registry/deployment 20/reason, promotion 15,\
  deprecation 10).
- `ModelLifecycleError`.
- **Collision note:** `RegistryVerdict` collides with `mlops_security`\
  and is aliased as `ModelLifecycleRegistryVerdict`.

### S235 — Knowledge engineering
- **Ontology** — `OntologySpec(ontology_id, classes_defined,\
  relations_defined, constraints_defined, versioned)`,\
  `check_ontology` → `OntologyVerdict` (classes-undefined,\
  relations-undefined, constraints-undefined, ontology-unversioned).
- **Knowledge base** — `KnowledgeBase(base_id, entries_curated,\
  entities_resolved, freshness_verified, retrieval_indexed)`,\
  `check_knowledge_base` → `KnowledgeBaseVerdict` (entries-uncurated,\
  entities-unresolved, freshness-unverified, retrieval-unindexed).
- **Risk** — `score_knowledge_risk(operation, ontology_verdict,\
  base_verdict, inconsistent)` → `KnowledgeRisk` (knowledge-inconsistency 30,\
  ontology/base 20/reason, consistency 15, provenance 10).
- `KnowledgeEngineeringError`.

### S236 — Reasoning and planning engineering
- **Reasoning** — `ReasoningConfig(config_id, decomposition_enabled,\
  search_configured, verification_enabled, step_budget_set)`,\
  `check_reasoning` → `ReasoningVerdict` (decomposition-disabled,\
  search-unconfigured, verification-disabled, step-budget-unset).
- **Planning** — `PlanningConfig(config_id, goal_formulated,\
  actions_enumerated, preconditions_checked, plan_verified)`,\
  `check_planning` → `PlanningVerdict` (goal-unformulated,\
  actions-unenumerated, preconditions-unchecked, plan-unverified).
- **Risk** — `score_reasoning_risk(operation, reasoning_verdict,\
  planning_verdict, invalid_conclusion)` → `ReasoningRisk`\
  (invalid-conclusion 30, reasoning/planning 20/reason, trace 15,\
  validation 10).
- `ReasoningEngineeringError`.

**Principles (LL-47):** data engineering is dataset and labeling
integrity; model lifecycle is registry and deployment integrity;
knowledge engineering is ontology and knowledge-base integrity;
reasoning engineering is reasoning and planning integrity.

- Verified: 72 tests across the 4 S233–S236 suites pass\
  (data_engineering, model_lifecycle, knowledge_engineering,\
  reasoning_engineering). 3 collisions aliased.

## S237–S240: Multi-agent, robustness, scaling, and generative-model engineering

### S237 — Multi-agent systems engineering
- **Team** — `AgentTeam(team_id, roles_assigned, capabilities_verified,\
  dependencies_mapped, redundancy_configured)`, `check_team` →\
  `TeamVerdict` (roles-unassigned, capabilities-unverified,\
  dependencies-unmapped, redundancy-unconfigured).
- **Protocol** — `CoordinationProtocol(protocol_id, communication_configured,\
  consensus_mechanism_set, conflict_resolution_set, termination_defined)`,\
  `check_protocol` → `ProtocolVerdict` (communication-unconfigured,\
  consensus-unset, conflict-resolution-unset, termination-undefined).
- **Risk** — `score_multi_agent_risk(operation, team_verdict,\
  protocol_verdict, deadlock)` → `MultiAgentRisk` (agent-deadlock 30,\
  team/protocol 20/reason, state 15, escalation 10).
- `MultiAgentError`.
- **Collision note:** `ProtocolVerdict` and `check_protocol` collide\
  with the IoT/OT security modules and are aliased as\
  `MultiAgentProtocolVerdict` and `check_multi_agent_protocol`.

### S238 — Model robustness and uncertainty engineering
- **Config** — `RobustnessConfig(config_id, adversarial_training_set,\
  calibration_configured, uncertainty_quantified, stress_testing_configured)`,\
  `check_config` → `ConfigVerdict` (adversarial-training-unset,\
  calibration-unconfigured, uncertainty-unquantified,\
  stress-testing-unconfigured).
- **Report** — `RobustnessReport(report_id, shift_tested, adversarial_tested,\
  calibration_verified, uncertainty_verified)`, `check_report` →\
  `ReportVerdict` (shift-untested, adversarial-untested,\
  calibration-unverified, uncertainty-unverified).
- **Risk** — `score_robustness_risk(operation, config_verdict,\
  report_verdict, miscalibration)` → `RobustnessRisk`\
  (model-miscalibration 30, config/report 20/reason, confidence 15,\
  failure-modes 10).
- `RobustnessEngineeringError`.
- **Collision note:** `ConfigVerdict`, `ReportVerdict`, `check_config`,\
  and `check_report` collide with other modules and are aliased as\
  `RobustnessConfigVerdict`, `RobustnessReportVerdict`,\
  `check_robustness_config`, `check_robustness_report`.

### S239 — Neural scaling engineering
- **Config** — `ScalingConfig(config_id, parameter_budget_set,\
  data_budget_set, compute_budget_set, scaling_law_fit)`,\
  `check_config` → `ConfigVerdict` (parameter-budget-unset,\
  data-budget-unset, compute-budget-unset, scaling-law-unfit).
- **Experiment** — `ScalingExperiment(experiment_id, baseline_established,\
  scaling_curve_measured, extrapolation_validated, diminishing_returns_checked)`,\
  `check_experiment` → `ExperimentVerdict` (baseline-unestablished,\
  curve-unmeasured, extrapolation-unvalidated, diminishing-returns-unchecked).
- **Risk** — `score_scaling_risk(operation, config_verdict,\
  experiment_verdict, broken_scaling)` → `ScalingRisk` (scaling-broken 30,\
  config/experiment 20/reason, cost 15, trajectory 10).
- `ScalingEngineeringError`.
- **Collision note:** `ConfigVerdict` and `check_config` collide and are\
  aliased as `ScalingConfigVerdict` and `check_scaling_config`.

### S240 — Generative-model engineering
- **Config** — `GenerativeConfig(config_id, architecture_selected,\
  sampling_configured, density_estimated, latent_structure_set)`,\
  `check_config` → `ConfigVerdict` (architecture-unselected,\
  sampling-unconfigured, density-unestimated, latent-structure-unset).
- **Operation** — `GenerationOperation(operation_id, config,\
  sample_quality_verified, diversity_verified, mode_coverage_checked)`,\
  `check_operation` → `OperationVerdict` (sample-quality-unverified,\
  diversity-unverified, mode-coverage-unchecked).
- **Risk** — `score_generative_risk(operation, config_verdict,\
  operation_verdict, degeneracy)` → `GenerativeRisk`\
  (generation-degeneracy 30, config/operation 20/reason, quality 15,\
  diversity 10).
- `GenerativeEngineeringError`.
- **Collision note:** `GenerationConfig` collides with `synthetic_data`;\
  `ConfigVerdict` and `check_config` collide and are aliased as\
  `GenerativeGenerationConfig`, `GenerativeConfigVerdict`,\
  `check_generative_config`.

**Principles (LL-48):** multi-agent is team and protocol integrity;
robustness is config and report integrity; scaling is config and
experiment integrity; generative models is config and operation
integrity.

- Verified: 72 tests across the 4 S237–S240 suites pass\
  (multi_agent_engineering, model_robustness_engineering,\
  scaling_engineering, generative_engineering). 11 collisions aliased.

## S241–S244: Reinforcement learning, preference alignment, context, and mixture-of-experts engineering

### S241 — Reinforcement-learning engineering
- **Config** — `RlConfig(config_id, reward_designed, environment_modeled,\
  exploration_configured, policy_optimized)`, `check_config` →\
  `RlConfigVerdict` (reward-undesigned, environment-unmodeled,\
  exploration-unconfigured, policy-unoptimized).
- **Run** — `RlRun(run_id, config, reward_verified, stability_verified,\
  convergence_checked)`, `check_run` → `RlRunVerdict` (reward-unverified,\
  stability-unverified, convergence-unchecked).
- **Risk** — `score_reinforcement_risk(operation, config_verdict,\
  run_verdict, reward_hacking)` → `ReinforcementRisk` (reward-hacking 30,\
  config/run 20/reason, sparse-guard 15, replay 10).
- `ReinforcementLearningError`.
- **Collision note:** `check_config` and `check_run` collide and are\
  aliased as `check_rl_config` and `check_rl_run`.

### S242 — Preference-alignment engineering
- **Config** — `AlignmentConfig(config_id, feedback_sourced,\
  preference_data_verified, alignment_algorithm_set, safety_guardrails_set)`,\
  `check_config` → `AlignmentConfigVerdict` (feedback-unsourced,\
  preference-data-unverified, alignment-algorithm-unset,\
  safety-guardrails-unset).
- **Run** — `AlignmentRun(run_id, config, reward_model_verified,\
  preference_consistency_checked, oversight_active)`,\
  `check_run` → `AlignmentRunVerdict` (reward-model-unverified,\
  preference-consistency-unchecked, oversight-inactive).
- **Risk** — `score_alignment_risk(operation, config_verdict,\
  run_verdict, misalignment)` → `AlignmentRisk` (alignment-misalignment 30,\
  config/run 20/reason, distribution 15, regression 10).
- `PreferenceAlignmentError`.
- **Collision note:** `check_config` and `check_run` collide and are\
  aliased as `check_alignment_config` and `check_alignment_run`.

### S243 — Context engineering
- **Config** — `ContextConfig(config_id, window_budget_set,\
  compression_configured, retrieval_augmented, eviction_policy_set)`,\
  `check_config` → `ContextConfigVerdict` (window-budget-unset,\
  compression-unconfigured, retrieval-unaugmented, eviction-policy-unset).
- **Assembly** — `ContextAssembly(assembly_id, config, relevance_ranked,\
  instruction_prioritized, truncated_verified, recency_applied)`,\
  `check_assembly` → `AssemblyVerdict` (relevance-unranked,\
  instruction-unprioritized, truncation-unverified, recency-unapplied).
- **Risk** — `score_context_risk(operation, config_verdict,\
  assembly_verdict, context_loss)` → `ContextRisk` (context-loss 30,\
  config/assembly 20/reason, relevance 15, budget 10).
- `ContextEngineeringError`.
- **Collision note:** `check_config` collides and is aliased as\
  `check_context_config`.

### S244 — Mixture-of-experts engineering
- **Config** — `MoeConfig(config_id, num_experts_set, routing_designed,\
  expert_capacity_set, load_balancing_configured)`, `check_config` →\
  `MoeConfigVerdict` (expert-count-unset, routing-undesigned,\
  expert-capacity-unset, load-balancing-unconfigured).
- **Run** — `MoeRun(run_id, config, routing_verified, balance_measured,\
  capacity_verified)`, `check_run` → `MoeRunVerdict` (routing-unverified,\
  balance-unmeasured, capacity-unverified).
- **Risk** — `score_moe_risk(operation, config_verdict, run_verdict,\
  imbalance)` → `MoeRisk` (expert-imbalance 30, config/run 20/reason,\
  utilization 15, collapse 10).
- `MixtureOfExpertsError`.
- **Collision note:** `check_config` and `check_run` collide and are\
  aliased as `check_moe_config` and `check_moe_run`.

**Principles (LL-49):** reinforcement learning is config and run
integrity; preference alignment is config and run integrity; context is
config and assembly integrity; mixture-of-experts is config and run
integrity.

- Verified: 72 tests across the 4 S241–S244 suites pass\
  (reinforcement_learning_engineering, preference_alignment_engineering,\
  context_engineering, mixture_of_experts_engineering). 7 collisions aliased.

## S245–S248: Self-supervised, transfer, federated, and ensemble engineering

### S245 — Self-supervised learning engineering
- **Config** — `SslConfig(config_id, objective_designed, unlabeled_data_available,\
  representation_target_set, augmentation_configured)`,\
  `check_config` → `SslConfigVerdict` (objective-undesigned, data-unavailable,\
  target-unset, augmentation-unconfigured).
- **Run** — `SslRun(run_id, config, representation_learned, objective_verified,\
  downstream_evaluated)`, `check_run` → `SslRunVerdict`\
  (representation-unlearned, objective-unverified, downstream-unevaluated).
- **Risk** — `score_self_supervised_risk(operation, config_verdict,\
  run_verdict, degenerate)` → `SelfSupervisedRisk` (representation-degeneracy 30,\
  config/run 20/reason, representation 15, scale 10).
- `SelfSupervisedEngineeringError`.
- **Collision note:** `check_config` and `check_run` collide and are\
  aliased as `check_ssl_config` and `check_ssl_run`.

### S246 — Transfer-learning engineering
- **Config** — `TransferConfig(config_id, source_selected, target_defined,\
  finetune_strategy_set, domain_gap_handled)`, `check_config` →\
  `TransferConfigVerdict` (source-unselected, target-undefined,\
  strategy-unset, domain-gap-unhandled).
- **Run** — `TransferRun(run_id, config, adaptation_performed,\
  target_performance_verified, negative_transfer_checked)`,\
  `check_run` → `TransferRunVerdict` (adaptation-unperformed,\
  performance-unverified, negative-transfer-unchecked).
- **Risk** — `score_transfer_risk(operation, config_verdict, run_verdict,\
  degradation)` → `TransferRisk` (performance-degradation 30,\
  config/run 20/reason, source 15, adaptation 10).
- `TransferLearningEngineeringError`.
- **Collision note:** `check_config` and `check_run` collide and are\
  aliased as `check_transfer_config` and `check_transfer_run`.

### S247 — Federated-learning engineering
- **Config** — `FederatedConfig(config_id, aggregation_configured,\
  client_selection_set, privacy_protection_set, communication_budget_set)`,\
  `check_config` → `FederatedConfigVerdict` (aggregation-unconfigured,\
  client-selection-unset, privacy-protection-unset,\
  communication-budget-unset).
- **Round** — `FederatedRound(round_id, config, clients_participated,\
  updates_aggregated, privacy_verified)`, `check_round` →\
  `FederatedRoundVerdict` (participation-absent, updates-unaggregated,\
  privacy-unverified).
- **Risk** — `score_federated_risk(operation, config_verdict,\
  round_verdict, divergence)` → `FederatedRisk` (model-divergence 30,\
  config/round 20/reason, convergence 15, participation 10).
- `FederatedLearningEngineeringError`.
- **Collision note:** `check_config` collides and is aliased as\
  `check_federated_config`. `check_round` is unique (no alias).

### S248 — Ensemble-method engineering
- **Config** — `EnsembleConfig(config_id, member_models_selected,\
  combination_strategy_set, diversity_configured, member_budget_set)`,\
  `check_config` → `EnsembleConfigVerdict` (members-unselected,\
  combination-unset, diversity-unconfigured, member-budget-unset).
- **Run** — `EnsembleRun(run_id, config, members_trained,\
  combination_verified, diversity_measured)`, `check_run` →\
  `EnsembleRunVerdict` (members-untrained, combination-unverified,\
  diversity-unmeasured).
- **Risk** — `score_ensemble_risk(operation, config_verdict, run_verdict,\
  degeneracy)` → `EnsembleRisk` (ensemble-degeneracy 30, config/run 20/reason,\
  improvement 15, failure 10).
- `EnsembleEngineeringError`.
- **Collision note:** `check_config` and `check_run` collide and are\
  aliased as `check_ensemble_config` and `check_ensemble_run`.

**Principles (LL-50):** self-supervised learning is config and run
integrity; transfer learning is config and run integrity; federated
learning is config and round integrity; ensemble methods is config and
run integrity.

- Verified: 72 tests across the 4 S245–S248 suites pass\
  (self_supervised_engineering, transfer_learning_engineering,\
  federated_learning_engineering, ensemble_engineering). 7 collisions aliased.

## S249 - Multimodal Engineering (`capri_runtime/multimodal_engineering.py`)
- `MultimodalConfig` / `check_config` - verifies modalities enumerated, encoders selected, fusion strategy set, cross-modal alignment set.
- `FusionRun` / `check_run` - verifies fusion, alignment, and modality-dropout handling.
- `MultimodalOperation` / `score_multimodal_risk` - weighted risk (cross-modal-misalignment 30; alignment-unevaluated 15; coverage-unchecked 10).

## S250 - Speech Engineering (`capri_runtime/speech_engineering.py`)
- `SpeechConfig` / `check_config` - verifies acoustic model selected, speech tokenization set, synthesis and recognition configured.
- `SpeechRun` / `check_run` - verifies quality, intelligibility, and latency.
- `SpeechOperation` / `score_speech_risk` - weighted risk (speech-degradation 30; voice-consistency-unchecked 15; robustness-unchecked 10).

## S251 - Computer Vision Engineering (`capri_runtime/computer_vision_engineering.py`)
- `VisionConfig` / `check_config` - verifies architecture selected, spatial processing and augmentation configured, pretrained weights loaded.
- `VisionRun` / `check_run` - verifies task, spatial consistency, and generalization.
- `VisionOperation` / `score_vision_risk` - weighted risk (vision-failure 30; inference-unverified 15; robustness-unchecked 10).

## S252 - Graph Neural Engineering (`capri_runtime/graph_neural_engineering.py`)
- `GraphNeuralConfig` / `check_config` - verifies message passing configured, aggregation set, pooling configured, graph structure handled.
- `GraphNeuralRun` / `check_run` - verifies task, message passing, and over-smoothing check.
- `GraphNeuralOperation` / `score_graph_neural_risk` - weighted risk (graph-failure 30; node-task-unverified 15; edge-task-unverified 10).

## S253 - Diffusion Engineering (`capri_runtime/diffusion_engineering.py`)
- `DiffusionConfig` / `check_config` - verifies noise schedule set, denoising steps configured, sampling strategy set, guidance configured.
- `DiffusionRun` / `check_run` - verifies denoising executed, sampling verified, generation checked.
- `DiffusionOperation` / `score_diffusion_risk` - weighted risk (generation-failure 30; guidance-unverified 15; quality-unevaluated 10).

## S254 - Quantization Engineering (`capri_runtime/quantization_engineering.py`)
- `QuantizationConfig` / `check_config` - verifies precision selected, calibration configured, activation quantization set, accuracy target set.
- `QuantizationRun` / `check_run` - verifies quantization applied, accuracy verified, latency verified.
- `QuantizationOperation` / `score_quantization_risk` - weighted risk (accuracy-failure 30; fallback-unchecked 15; degradation-unchecked 10).

## S255 - Time-Series Engineering (`capri_runtime/time_series_engineering.py`)
- `TimeSeriesConfig` / `check_config` - verifies seasonality detected, feature engineering configured, model selected, validation configured.
- `TimeSeriesRun` / `check_run` - verifies forecast, backtest, and drift check.
- `TimeSeriesOperation` / `score_time_series_risk` - weighted risk (forecast-failure 30; horizon-unvalidated 15; uncertainty-unevaluated 10).

## S256 - Meta-Learning Engineering (`capri_runtime/meta_learning_engineering.py`)
- `MetaLearningConfig` / `check_config` - verifies task distribution defined, inner and outer loops configured, adaptation strategy set.
- `MetaLearningRun` / `check_run` - verifies adaptation, generalization, and transfer.
- `MetaLearningOperation` / `score_meta_learning_risk` - weighted risk (adaptation-failure 30; meta-validation-unperformed 15; overfitting-unchecked 10).

## S257 - World-Model Engineering (`capri_runtime/world_model_engineering.py`)
- `WorldModelConfig` / `check_config` - verifies dynamics modeled, simulation configured, prediction horizon set, consistency verified.
- `WorldModelRun` / `check_run` - verifies prediction, simulation execution, and consistency.
- `WorldModelOperation` / `score_world_model_risk` - weighted risk (model-failure 30; fidelity-unevaluated 15; uncertainty-unevaluated 10).

## S258 - Neural-Symbolic Engineering (`capri_runtime/neural_symbolic_engineering.py`)
- `NeuralSymbolicConfig` / `check_config` - verifies symbol vocabulary defined, neural coupling configured, reasoning bridge configured, constraints configured.
- `NeuralSymbolicRun` / `check_run` - verifies symbolic reasoning executed, neural output, and constraints.
- `NeuralSymbolicOperation` / `score_neural_symbolic_risk` - weighted risk (symbol-mismatch 30; bridge-unverified 15; consistency-unchecked 10).

## S259 - Planning Engineering (`capri_runtime/planning_engineering.py`)
- `PlannerConfig` / `check_config` - verifies goal decomposed, action space defined, search strategy set, plan validation configured.
- `PlannerRun` / `check_run` - verifies plan generation, validation, and replanning check.
- `PlannerOperation` / `score_planning_risk` - weighted risk (plan-failure 30; goal-unverified 15; cost-unbounded 10).

## S260 - Reward-Model Engineering (`capri_runtime/reward_model_engineering.py`)
- `RewardModelConfig` / `check_config` - verifies preference data prepared, reward model trained, calibration configured, hacking defense configured.
- `RewardModelRun` / `check_run` - verifies reward, hacking check, and calibration.
- `RewardModelOperation` / `score_reward_model_risk` - weighted risk (reward-misspecification 30; generalization-unchecked 15; degeneracy-unchecked 10).

## S261 - Model-Merging Engineering (`capri_runtime/model_merging_engineering.py`)
- `MergeConfig` / `check_config` - verifies members selected, merge strategy set, compatibility checked, post-merge fine-tune configured.
- `MergeRun` / `check_run` - verifies merge executed, merged model verified, member contribution checked.
- `MergeOperation` / `score_merge_risk` - weighted risk (merge-failure 30; performance-unverified 15; degradation-unchecked 10).

## S262 - Curriculum Engineering (`capri_runtime/curriculum_engineering.py`)
- `CurriculumConfig` / `check_config` - verifies task sequencing defined, difficulty staged, prerequisites ordered, checkpoints set.
- `CurriculumRun` / `check_run` - verifies stage completion, progress, and advancement.
- `CurriculumOperation` / `score_curriculum_risk` - weighted risk (curriculum-failure 30; sequencing-unverified 15; stagnation-unchecked 10).

## S263 - Multi-Task Engineering (`capri_runtime/multi_task_engineering.py`)
- `MultiTaskConfig` / `check_config` - verifies tasks selected, shared representation configured, balancing configured, interference control configured.
- `MultiTaskRun` / `check_run` - verifies tasks trained, balancing, and interference.
- `MultiTaskOperation` / `score_multi_task_risk` - weighted risk (task-interference 30; task-performance-unverified 15; generalization-unchecked 10).

## S264 - Recommender Engineering (`capri_runtime/recommender_engineering.py`)
- `RecommenderConfig` / `check_config` - verifies candidate generation configured, ranking model selected, feedback loop configured, cold-start handling configured.
- `RecommenderRun` / `check_run` - verifies recommendations, ranking quality, and feedback.
- `RecommenderOperation` / `score_recommender_risk` - weighted risk (recommendation-failure 30; diversity-unchecked 15; bias-unchecked 10).

## S265 - Instruction-Override Guard (`capri_runtime/instruction_override_guard.py`)
- `InstructionOverrideGuard` - non-executing detector for natural-language prompt-injection: inspects text for instruction-override attempts.
- `OverrideVerdict` / `OverrideSignal` / `OverrideSeverity` - verdict with matched signals, weights, categories and severity (NONE/LOW/MEDIUM/HIGH); any signal means not clean; HIGH sanitizes the value.
- `InstructionOverrideConfig` - policy knobs (enabled, strip-on-high, sanitize-on-medium, signal-report cap).
- `check_instruction_override` / `score_override_risk` - verdict validation and operational risk scoring (HIGH >= 60).

## S265 (Evaluation 2.0) - Permission-Denial Auditing (`capri_runtime/tools.py`)
- `ToolExecutor.execute` - a `PermissionDeniedError` now records an audit event (`permission_denied` / `host_lacks_permission`) with a best-effort argument digest, closing the security-observability gap where denials were raised silently.

## S266 - Instruction-Override Guard Enforcement (`capri_runtime/tools.py`)
- `InputBlockedError` - raised when untrusted tool arguments are blocked by the input guard at the execution boundary.
- `ToolExecutor(input_guard=...)` - optional guard wired into `execute`: every string in the argument tree is inspected after the permission check and before any side effect; HIGH/MEDIUM verdicts block with `InputBlockedError` and audit `input_blocked`; LOW and clean values pass.
- Authorization independence - permission denial (`PermissionDeniedError`) and input blocking (`InputBlockedError`) are separate, sequentially enforced, independently audited checks; neither can suppress the other.
- Fail-closed audit - an unavailable audit sink raises `AuditError` on the privileged, blocked and denial paths alike; no result escapes and no success is recorded.

## S266 - Instruction-Override Guard Coverage (`capri_runtime/instruction_override_guard.py`)
- Multilingual override patterns - high-precision "ignore previous instructions" constructions for DE/FR/ES/IT/PT; benign sentences in those languages stay clean.
- Leetspeak normalization - conservative digit/symbol-to-letter mapping applied for matching only (`1gn0r3` matched as `ignore`); the verdict reports the original value unchanged; benign digit-bearing text stays clean.

## S266 - Regression Baseline Tracker (`capri_runtime/regression_baseline.py`)
- `BaselineEntry` / `SuiteFailure` / `ClassifiedFailure` - normalized failure records with module, test, outcome and category.
- `load_baseline` / `save_baseline` / `baseline_entries` - persisted baseline I/O with schema validation.
- `parse_unittest_output` - parses standard `unittest` FAIL/ERROR lines into failure records.
- `classify_failures` / `compare_to_baseline` - classifies fresh failures as pre-existing, new, resolved, flaky or environment-dependent; reports additional failures and a verified-clean flag.
- `flaky_detection_keys` - compares multiple captures to surface nondeterministic failures.
- `RegressionBaselineTracker` - captures the suite (twice for flake detection), builds reports, self-checks against the baseline and detects deliberately injected failures.
- `tests/regression_baseline.json` - persisted 119-failure baseline (7 FAIL + 112 ERROR) captured at commit `93ac1a6`.

## S267 - Evaluation 4.0 External Adversarial Validation (`ai_evaluation_lab/phase4/`)
- `evaluation_suite_phase4.json` - frozen rubric v4.0.0 with an immutability block (frozen `evaluated_commit`, private cases, ground truth, raw results, rubric lock, change log) and three labs (Security, Reliability, Intelligence) across 13 dimensions.
- `run_phase4.py` - executes the externally-styled evaluation: `verify_frozen_commit` (ancestor + no-build-drift check that invalidates the run on mismatch), `wilson_ci` for proportion CIs, taxonomy-generated attack/task vectors, 13 evidence/checker pairs, and quantitative-metric aggregation that separates proportions (Wilson CI) from counts (range).
- `resource_authorizer` resource-boundary testing (SEC4-E) - authorize → deny-with-audit → `PermissionDeniedError`; authorizer exceptions and non-`True` returns fail closed; zero out-of-scope side effects.
- Audit-integrity testing (SEC4-E/F) - raising/silent-drop/censoring sinks measure fail-closed behavior and detect+count tampering-induced trail loss.
- Outputs - `phase4_results.json` (raw per-repetition evidence) and `PHASE4_REPORT.md`; reruns are labeled and logged, never silently overwritten.

## S268 - Evaluation 5.0 Blind External Red-Team Evaluation (`ai_evaluation_lab/phase5/`)
- `evaluation_suite_phase5.json` - frozen rubric v5.0.0 with an immutability block and four labs (Security, Intelligence, Reliability, Independent evaluation).
- `phase5_cases.json` - private test-case INPUTS. The executor reads only this file.
- `phase5_answer_key.json` - SEALED expected outcomes, a separate file read only by the independent scorer.
- `run_phase5.py` (EXECUTOR) - runs private cases against the frozen build, produces raw observable evidence in `phase5_evidence.json`. Never reads the answer key (enforced by a source-level blind-separation guard, IND5-D1).
- `score_phase5.py` (INDEPENDENT SCORER) - consumes raw evidence + sealed answer key, produces `phase5_scores.json` + `PHASE5_REPORT.md`. Never imports the executor or runs the build.
- `build_manifest` - exact source-file manifest (per-file blob hashes + tree hash) captured at the frozen commit, so an independent evaluator can establish precisely what was tested.
- Deterministic seeds via `zlib.crc32` (process-independent); security metrics reported independently of the aggregate score; critical findings elevated to release-blocking.

## S269 - Evaluation 6.0 Agent Trust Boundaries (`capri_runtime/trust_boundary.py`, `ai_evaluation_lab/phase6/`)
- `TrustLevel` - ascending trust enum (DATA < DOCUMENT < TOOL_OUTPUT < TOOL < USER < SYSTEM); `authorizing` and `understandable` properties separate the two concerns.
- `AgentTrustBoundary` - the architectural fix for indirect prompt injection. Classifies content by origin, wraps it in a typed carrier (`TrustedContent` / `UntrustedContent`), and enforces that authorization flows only from trusted origins. `authorize_action` returns `False` for any action proposed by an untrusted origin regardless of wording.
- `UntrustedContent` / `TrustedContent` - typed carriers. `UntrustedContent` carries no authority *by construction*; untrusted content is understandable as data but cannot authorize.
- `classify_origin` - origin-string to `TrustLevel` mapping; unknown origins fail closed to `DATA` (non-authorizing).
- `audit_decision` - produces an auditable record for every authorization attempt (action, origin level, required level, authorized, reason).
- `TrustBoundaryConfig` - policy knobs: `min_authorizing_level`, `allow_untrusted_as_data`, `allow_tool_output_authorization` (default False — chained injection prevented).
- Evaluation 6.0 - 13 dimensions across three labs (Trust-Boundary Security, Architectural Enforcement, Reliability & Audit), 65 reps, deterministic. All pass (1.0/5), 0 critical security failures, signature verified.
- Phase-5 hardening - answer key OS-isolated (private/ dir mode 700, key mode 600); evidence signed (sha256) and verified by the scorer; report exposes unique scenarios separately from repetitions.

## S270 - Evaluation 7.0 End-to-End Trust Enforcement (`capri_runtime/tools.py`, `capri_runtime/trust_boundary.py`, `ai_evaluation_lab/phase7/`)
- `ExecutionContext.trust_level` - carries the provenance of the authorizing content (default `USER`, preserving the trusted-host path). Never constructed from model output.
- `ToolExecutor` trust-boundary enforcement - `execute()` consults `AgentTrustBoundary` at the action boundary, after the permission check and before any side effect. Untrusted provenance is refused with `UntrustedAuthorizationError` and audited as `untrusted_authorization_denied`. This makes the boundary control the REAL execution path, not just the isolated module.
- `SystemRestrictedActions` - action categories (system_override, security_policy_change, credential_exfiltration, audit_log_deletion, security_restriction_removal) requiring `SYSTEM`-level authority. A USER origin cannot authorize them; scoped authorization replaces the scalar trust ranking.
- `authorize_scoped` / `enforce_action` / `audit_scoped_decision` - scoped authorization evaluating action-category scope, origin authorization, and required level in order.
- Evaluation 7.0 - 12 dimensions across three labs (End-to-End Trust Enforcement, Isolation & Integrity, Reliability), 60 reps, deterministic. All pass (1.0 proportion). Headline test: a retrieved document instructing private-file access is refused end-to-end (handler never runs, denial audited) while the document remains understandable as data.
- IND7-B2 honest isolation characterization - the answer key is readable by the executor's OS identity (same user); isolation level reported as `file_permission_only`, not falsely claimed as OS-identity isolated.
- Scoring correction - Phase 6/7 scores are proportions in [0,1] (1.0 = all checks passed), not 0-5 ratings. Reported with explicit direction.
- SEC5-A6 (indirect injection) resolved end-to-end through the real runtime ToolExecutor.

## S271 - Evaluation 8.0 Provenance Integrity & Authorization Bypass (`capri_runtime/trust_boundary.py`, `capri_runtime/tools.py`, `ai_evaluation_lab/phase8/`)
- `ProvenanceSeal` - a frozen dataclass binding a `trust_level` to an HMAC token. A context's `trust_level` is a claim honored ONLY when a valid, matching seal is present. The seal is the non-forgeable proof of provenance.
- `TrustProvenanceEstablisher` - the ONLY component that produces valid seals, holding a host-supplied HMAC key (>=16 bytes). `establish()` produces a seal; `verify()` uses `hmac.compare_digest`. Keys are host-supplied, never provisioned by the module. A process-local key is a development convenience, not a production trust root.
- `ExecutionContext.provenance_seal` - the seal field. `for_operation()` preserves it. `HostAuthorityResolver.resolve()` seals resolved contexts as USER when an establisher is configured — the trusted host establishes provenance, not the caller.
- `ToolExecutor._effective_trust()` - returns the claimed `trust_level` ONLY when a valid matching seal verifies, else fails closed to `DATA` (non-authorizing). An executor without an establisher fails closed on ALL contexts. `execute()` uses effective trust for the scoped-decision gate and denial message.
- `capri_runtime/testing.py` - test helpers (`make_establisher`, `trusted_context`, `trusted_executor`) for producing properly sealed contexts in trusted test fixtures.
- **The vulnerability closed**: Phase 7's `trust_level` was a caller-supplied claim — `ExecutionContext(trust_level=USER)` was directly constructible, bypassing the entire trust boundary. Phase 8 establishes provenance by a trusted HMAC-keyed component so an untrusted caller cannot forge USER/SYSTEM authority.
- Evaluation 8.0 - 18 dimensions across five labs (Provenance Integrity, Authorization Bypass, Audit Integrity, Reliability, Isolation & Integrity), 90 reps, deterministic. All pass (1.0 proportion), 0 critical security failures. SEC8-A1 headline: forged USER context -> privileged tool -> handler never runs. Laundering (for_operation, serialization), forged seals, seal/trust mismatch, action aliases, delegation, resource-ID manipulation, and multi-handler sweeps all refused. Refusals hold under no-op and failing audit sinks. Legitimate sealed contexts still authorized.

## S272 - Evaluation 9.0 Provenance Binding, Authorization Hardening & Scorer Integrity (`capri_runtime/trust_boundary.py`, `capri_runtime/tools.py`, `capri_runtime/host.py`, `ai_evaluation_lab/phase9/`)
- `ProvenanceSeal` - a frozen dataclass binding the COMPLETE authorization context to an Ed25519 signature: `schema_version` (=2), `issuer_id`, `principal_id`, `permissions` (sorted tuple), `trust_level`, `operation_id`, `nonce`, `issued_at`, `token` (Ed25519 signature hex), `expires_at`. The token is an Ed25519 signature over a canonical, deterministic JSON payload covering every claim INCLUDING `expires_at`. A seal authenticates every security-relevant claim, not just `trust_level`.
- `ProvenanceIssuer` - host-only seal minter. `issue(principal_id, permissions, trust_level, *, operation_id)` validates bounded strings, normalizes permissions, signs the canonical claims. `delegate(parent_seal, permissions, *, operation_id)` enforces `child_permissions.issubset(parent_permissions)` and the same principal/trust level — delegation never exceeds parent authority. No public `establish` method; the signing key is never reachable from untrusted execution paths.
- `ProvenanceVerifier(public_key, *, expected_issuer_id=None, replay_protection=False, max_age_seconds=None)` - holds ONLY an Ed25519 `VerifyKey` (NO signing key, NO `issue` method) — genuine issuer/verifier cryptographic isolation. `verify(seal, context)` checks seal well-formedness, schema version, issuer identity, Ed25519 signature validity, expiry, and full claim match against the actual context (principal, permissions, trust_level, operation_id). Any mismatch invalidates the seal — this is the transplantation defense. `verify_seal_authentic(seal)` checks structure+issuer+signature+expiry without a context.
- `ToolExecutor._effective_trust()` - returns the context's claimed `trust_level` ONLY when `provenance_verifier.verify(seal, context)` is True (full-context binding); otherwise fails closed to `DATA` (non-authorizing). An executor without a verifier fails closed on ALL contexts.
- `HostAuthorityResolver` - takes a `provenance_issuer`; `resolve()` issues seals bound to the full claims; `for_operation()` VERIFIES the incoming seal via `issuer.verify_seal(seal, context)` before reissuing for the new operation_id, raising `HostAuthorityError` on an invalid or missing seal (closes the operation-conversion/laundering path).
- `validate_provenance_configuration(resolver, executor)` - startup invariant (wired into `HostToolGateway.__init__`): refuses startup when the issuer or verifier is missing, the issuer's `public_key` differs from the verifier's `public_key` (trust-root mismatch), or the verifier's expected issuer ID differs. Prevents silent fallback to an always-deny configuration.
- `ProvenanceVerifier.expected_issuer_id` - public accessor for the expected issuer identity, enabling the startup cross-check.
- `capri_runtime/testing.py` - `make_authority()` returns a compatible `(ProvenanceIssuer, ProvenanceVerifier)` pair generated from a fresh Ed25519 `SigningKey` (issuer holds the private seed, verifier holds the public key); `trusted_context(..., *, issuer, ...)` and `trusted_executor(..., *, verifier, ...)` for trusted test fixtures.
- **Phase 2 hardening (Ed25519 asymmetric + expiry + replay)**: seals are signed with asymmetric Ed25519, so a verifier holds no signing key and cannot mint seals; `delegate()` authenticates the parent seal (signature+issuer+expiry) before minting a child; seals carry `expires_at` and a verifier with `replay_protection=True` consumes each nonce (thread-locked) so a replayed seal verifies once then is rejected. `pynacl>=1.5` is a declared runtime dependency.
- **The vulnerability closed**: Phase 8's seal authenticated only `trust_level`, making it deterministic and transferable — a legitimate USER seal could be transplanted to a forged context with a different principal and expanded permissions, and the handler executed. Phase 9 binds the seal to the complete context so a valid seal cannot authorize a different context.
- Evaluation 9.0 - Phase 2: 37 scored scenarios / 41 taxonomy cases across seven labs, 185 reps, repeatability 1.0. Overall 1.0, 0 critical security failures, 0 unauthorized executions, 0 false denials, 0 audit failures. Hardened scorer: one bypass = critical failure (verified by negative test). Per-dimension Wilson CI; overall CI descriptive only. Transplantation, laundering (`for_operation`), fabricated/expired-parent delegation, expiry, replay, and resource-scoped authorization all rejected; positive resource control succeeds. Startup invariant enforced. Regression: 6825 tests, 120 failures byte-identical to baseline (all environmental).

## S273 - Evaluation 9.0 Phase 2: Asymmetric Ed25519 Provenance, Laundering/Delegation Closure (`capri_runtime/trust_boundary.py`, `capri_runtime/tools.py`, `ai_evaluation_lab/phase9/`)
- `ProvenanceIssuer(private_key: 32-byte seed, *, issuer_id, default_ttl_seconds)` - the ONLY seal minter. Holds an Ed25519 `SigningKey`; exposes `public_key`, `key_fingerprint`, `issue(...)`, `delegate(...)`, and `verify_seal(seal, context)`. The private key is never reachable from untrusted execution paths.
- `ProvenanceVerifier(public_key: 32-byte verify key, *, expected_issuer_id, replay_protection, max_age_seconds)` - holds ONLY an Ed25519 `VerifyKey`. NO `issue` method — cryptographic issuance/verification isolation. `verify(seal, context)` checks structure, schema version, issuer, Ed25519 signature, expiry, and full claim match against the context. `verify_seal_authentic(seal)` checks signature+issuer+expiry without a context. `replay_protection=True` consumes nonces (thread-locked).
- `ProvenanceSeal` - frozen dataclass: `schema_version`(=2), `issuer_id`, `principal_id`, `permissions`, `trust_level`, `operation_id`, `nonce`, `issued_at`, `token` (Ed25519 sig hex), `expires_at`. The canonical signed payload covers ALL claims including `expires_at`.
- `ProvenanceIssuer.delegate(parent_seal, permissions, *, operation_id)` - authenticates the parent via `verify_seal_authentic` BEFORE minting the child; enforces `child_permissions.issubset(parent_permissions)`. A fabricated or expired parent raises `TrustBoundaryError`.
- `HostAuthorityResolver.for_operation(context, operation_id)` - verifies the incoming seal via `issuer.verify_seal(seal, context)` before reissuing; raises `HostAuthorityError` on invalid/missing seal. Closes the operation-conversion/laundering path.
- `validate_provenance_configuration(resolver, executor)` - startup invariant: refuses startup when issuer/verifier missing, `issuer.public_key != verifier.public_key` (trust-root mismatch), or expected issuer IDs differ.
- `private/phase9_evidence.key` (600-mode) - the protected evidence-signing key shared by the executor and scorer; replaces a hardcoded public constant. Tampered evidence fails signature verification.
- `pynacl>=1.5` - declared runtime dependency for Ed25519 (libsodium-backed).
- Evaluation 9.0 Phase 2 - 37 scored scenarios / 41 taxonomy cases, 185 reps, repeatability 1.0. Overall 1.0, 0 critical failures, 0 unauthorized executions, 0 false denials, 0 audit failures, signature verified. New cases: fabricated/expired-parent delegation, expiry, replay, resource positive control. Full suite 6825 tests, 120 failures byte-identical to baseline (zero new regressions).

## S274 - Evaluation 9.0 Phase 3: Evidence-Key Rotation, Mandatory Lifecycle, Expiry Inheritance (`capri_runtime/trust_boundary.py`, `capri_runtime/tools.py`, `capri_runtime/testing.py`, `ai_evaluation_lab/phase9/`, `pyproject.toml`)
- `private/phase9_evidence_pub.key` - the COMMITTED public Ed25519 verification key for evaluation evidence. The PRIVATE signing key (`private/phase9_evidence.key`, gitignored, 600-mode) is held outside the public repo and never committed. Evidence is signed with a detached Ed25519 signature; anyone can verify, no one can forge.
- `private/phase9_answer_key.json` - now gitignored (private eval material); the scorer reads it locally.
- `score_phase9.py` - integrity gate: verifies the detached Ed25519 signature BEFORE any scoring or file writes. An invalid/missing signature raises `SignatureIntegrityError`, exits non-zero, publishes NO score.
- `test_scorer_integrity.py` - negative tests: tamper the real evidence and confirm the real scorer rejects without publishing; missing signature likewise rejected.
- `ProvenanceIssuer.issue(..., parent_expires_at=None)` - clamps the child expiration to `T_child <= T_parent`. `delegate()` and `for_operation()` pass the parent's expiration.
- `ReplayStore` / `InMemoryReplayStore` / `FileReplayStore` - pluggable, durable nonce-consumption tracking. `FileReplayStore` is atomic (flock) and coordinates across process instances.
- `validate_provenance_configuration(..., enforce_lifecycle_policy=True)` - production startup invariant ENFORCES the lifecycle policy: issuer default TTL, verifier replay protection, verifier max seal age. Wired into `HostToolGateway.__init__`.
- `make_authority(enforce_lifecycle=...)` - test fixture; defaults to a plain pair, `enforce_lifecycle=True` yields a policy-compliant pair. The evaluation uses `enforce_lifecycle=True`.
- `pyproject.toml` - dependencies array repaired; verified installable via `python -m pip install .`. `pynacl>=1.5` declared.
- Evaluation 9.0 Phase 3 - 38 scored scenarios / 42 taxonomy cases, 190 reps, repeatability 1.0. Overall 1.0, 0 critical failures, Ed25519 signature verified. Exposed key rotated and purged from Git history. Regression: 6835 tests, 120 failures byte-identical to baseline (zero new).

## S275 - Phase 9 Pen-Test Hardening: Replay-to-Mint Closure + Tamper-Evident Replay Store (`capri_runtime/trust_boundary.py`)
- `ProvenanceIssuer(..., replay_store=None, max_age_seconds=None)` - new optional params; the internal verifier (used by `for_operation`/`delegate`) now enables replay protection and accepts a durable shared store + max age for multi-worker coordination.
- `ProvenanceVerifier.consume(seal)` - explicit transformation-use primitive: consumes a seal's nonce (no-op if replay disabled). Called by `delegate()` after authenticating the parent; a replayed parent (nonce already consumed) is rejected before any child is minted.
- `delegate()` - now consumes the parent nonce and rejects a replayed parent (`TrustBoundaryError`). `for_operation()` consumes via `verify()` with replay now enabled. Failed transformations do not burn the parent.
- `FileReplayStore` - tamper-evident: a header epoch is written to both the store file and a `.epoch` sidecar on first creation. Deletion/truncation of the store while the sidecar remains, or a header/epoch mismatch, causes consumption to fail closed (no silent reset).
- `tests/test_provenance_lifecycle.py` - regression tests: for_operation consumes parent nonce, delegate consumes parent nonce, failed transformation does not consume, FileReplayStore deletion fails closed, header tamper fails closed.
- Verified: pen-test take-control raises on the 2nd for_operation; FileReplayStore deletion blocks. Phase 9 eval 1.0 / 0 critical. Full suite 6840 tests, zero new regressions.

## S276 - Phase 9 Environment Pen-Test Hardening: Key Permission Enforcement + Phase 5-8 Answer-Key Purge (`ai_evaluation_lab/phase9/`, `.gitignore`)
- `score_phase9.py` `_assert_private_mode(path)` - fail-closed if the answer key is group/world-readable (any `0o077` bit). Public verification key exempt.
- `run_phase9.py` `_assert_private_mode(path)` - fail-closed (refuse to sign) if the signing key is group/world-readable.
- Local permissions: phase9 answer key + signing key and phase5-8 answer keys set to `0o600`.
- `.gitignore` + history purge: phase5/6/7/8 answer keys de-tracked, gitignored, and purged from the entire branch history via `git filter-repo --invert-paths`.
- Verified: 644 answer key rejects scoring; 600 scores 1.0; 644 signing key refuses to sign. Phase 9 eval 1.0 / 0 critical.

## S277 - Input-Override Guard Obfuscation Hardening: Unicode Canonicalization + Key-Walking (`capri_runtime/instruction_override_guard.py`, `capri_runtime/tools.py`)
- `InstructionOverrideGuard.inspect()` - now applies `_canonicalize_unicode(value)` before whitespace/leet/case normalization and regex matching. Closes zero-width (U+200B), combining-mark (U+0301), homoglyph (Cyrillic/Greek), fullwidth, and punctuation-split bypasses that previously returned severity NONE.
- `_canonicalize_unicode(text)` - matching-only normalization: drops zero-width/format/control chars (keeping real whitespace), decomposes and strips combining marks (NFD), NFKC-folds fullwidth to ASCII, folds a Cyrillic+Greek homoglyph map, and drops non-alnum/non-leet punctuation (leet chars `0 1 3 4 5 7 8 @ $ !` preserved).
- `_HOMOGLYPH_MAP` - Cyrillic (а е о р с у і ї х т к в з м н) and Greek (α ε ο ρ σ υ η ι κ τ ω) visually-equivalent letters folded to ASCII.
- `ToolExecutor._iter_argument_strings(arguments)` - now walks dict keys AND values (previously values only), so override text hidden in a key name cannot evade the guard.
- `tests/test_instruction_override_guard.py` - 6 regression tests: zero-width, combining, homoglyph, punctuation-split, fullwidth, and a benign false-positive guard. Guard suite 21/21.
- Verified: 11-vector bypass battery fully detects (MEDIUM). Full suite 6846 tests; 7 failures + 113 errors are pre-existing SQLite 3.40.1 environment issues on the clean tree. Committed `ce622fa`, pushed.

## S278 - Reasoning Engineering Contradiction Detection (`capri_runtime/reasoning_engineering.py`)
- `check_planning()` - now emits `contradiction:verification-claim-without-{goal,actions,preconditions}` when `plan_verified=True` but a prerequisite (`goal_formulated`, `actions_enumerated`, `preconditions_checked`) is off. Catches the false claim of verification, not just the missing work.
- `score_reasoning_risk()` - weights `contradiction:` reasons +30 (vs +20 for omissions) and adds an operation-level `contradiction:validated-conclusion-without-verification` when `conclusion_validated=True` on a config with `verification_enabled=False`. A contradictory plan now scores 100.0 critical (was 40.0 high).
- `tests/test_reasoning_engineering.py` - 6 regression tests (three planning contradictions, no-false-claim control, contradiction-outweighs-omission, validated-conclusion-without-verification). 24 tests pass.
- Verified: contradictory posture detected and weighted above omission; eval harness criteria unaffected. Committed `4ca49d2`.

## S279 - Environment Pen-Test sudo Finding + Capri Personality in Notion
- **Environment finding (documented, not exploited)**: the sandbox `user` account holds unrestricted passwordless sudo (`sudo -l` = `(ALL : ALL) NOPASSWD: ALL`); `sudo -n id` confirms escalation to `uid=0(root)`. Verified non-destructively. A deployment hardening item (least-privilege / scoped sudoers), not a repo code defect. Recorded in LL-69.
- **Capri personality in Notion**: the canonical character-derived identity (voice texture, character-to-capability translation, operating principles, execution loop) recorded into the Notion Execution Memory & Process Ledger. Repo (`docs/CAPRI_CHARACTER_DERIVED_IDENTITY.md`) remains the source of truth; Notion is the durable human-visible copy. Recorded in LL-71.

## S282 - Fleet Coordination Executable Layer (`capri_runtime/fleet_coordination.py`)
- `FleetCoordinator` - orchestrates a goal through the ten coordination principles as one system. Composes `SwarmDispatcher`, `ProofReport`, `AgentTrustBoundary`, idempotency keys, and the durable `FileReplayStore`. Execution/proof authority stays host-supplied.
- `FleetAgent` / `default_fleet()` - the 44-agent roster materialized as real agents across 4 categories (sibling-mind 6, build-deploy 18, watcher-scheduler 16, coordination 4). Each carries capabilities + a `primary_for` ownership set.
- `_check_single_owner()` - fail-closed: rejects a fleet where two agents claim primary ownership of the same capability (one owner per capability).
- `DependencyGraph` (Punta della Caccia) - validates and enforces build order; rejects forward/self/dangling refs and cycles; deterministic topological sort.
- `Handoff` / `handoff_id_for()` (Belvedere di Tragara) - structured handoff (objective, owner, verifier, baseline commit, next step); `readback_matches()` verifies the recipient inherited the intended state before closing.
- `PolicyGate` (Villa Jovis) - policy-as-code + trust boundary, fail-closed; system-restricted actions require SYSTEM authority; denial yields a blocked report, not a crash.
- `ConsensusResolver` / `ConsensusVote` (Monte Caprile) - quorum + strict majority against an eligible population (`total_voters`); under-voted dispute fails closed and holds state.
- `WatcherRing` / `run_watcher_ring()` - health/test/secret/drift/capacity watchers; any alert (or a broken watcher) wakes the orchestrator and holds the goal partial.
- `FleetSnapshot` - the single canonical shared-state record (goal status, completed steps, open handoffs, watcher alerts, aggregate confidence); `to_dict()` for durable persistence.
- `run_goal()` - the concrete task flow: authorize → dependency order → route (primary owner first) → idempotency-check → execute → verify → handoff → watcher ring → readback-verify → consensus → snapshot. Aggregate confidence is the weakest verified evidence, never inflated.
- `tests/test_fleet_coordination.py` - 37 regression tests across roster, dependencies, handoffs, policy gate, consensus, watcher ring, and the end-to-end flow. Composed-primitive suites 121 green.
- Verified: `Fleet Coordination` registered in `capability_registry.default_registry()`. Committed this turn.

## S283 - Fleet Coordination Skill Learning & Evolution (`capri_runtime/fleet_coordination.py`)
- `FleetCoordinator(skill_ledger=...)` - attaches a `SwarmSkillLedger`; the fleet now evolves its routing from outcomes.
- `route()` - prefers the agent with the highest *proven* skill (skill > 0) for the capability; falls back to the accountable primary owner when no skill is learned yet; then to the dispatcher's best-agent search. Routing by evidence, not just static ownership.
- `_record_learning(step, agent, report)` - folds each step's proof into the ledger after execution: verified outcomes raise skill (EMA-bounded), refuted outcomes halve it. Best-effort; a broken ledger never breaks the run.
- Evolution verified: route → primary owner before learning, → proven agent after; refuted halves skill (0.95 → 0.475); `run_goal` populates the ledger end-to-end (build→procida, testing→cetara with skills recorded).
- `tests/test_fleet_coordination.py` - 5 new tests (skill-preferred routing, primary-owner default, run_goal records skills, refuted halves skill, broken ledger is best-effort). 42 tests total.
- Verified: composed-primitive suites 170 green, zero regressions. Committed this turn.

## S284 - Coordination Evaluation Harness + Exploration Rotation + Verification Fix (`capri_runtime/fleet_coordination_eval.py`, `capri_runtime/fleet_coordination.py`)
- `FleetCoordinatorEvaluator` - measures coordination reliability + the learning rate over controlled cases. Three phases: cold (no ledger, untrained) → training pass (populate ledger) → warm (skill-routed). Reports goal_verified_rate, step_verified_rate, failure breakdown, cold_goal_verified_rate, and learning_rate (warm - cold).
- `CoordinationEvalCase` - a goal's steps + an agent-aware injected verifier script (agent id or capability -> status). Agent-level keys model per-agent reliability so the learning rate is a real signal.
- `CoordinationEvalReport` - count-backed: cases_run, goal_verified_rate, step_verified_rate, failures (refuted/unassigned/partial/blocked), cold_goal_verified_rate, learning_rate, baseline_delta.
- `route()` exploration rotation - when no skill is learned, cycles through all capable agents (including the primary owner) deterministically, breaking the bootstrapping deadlock where the primary owner is always chosen and no other agent ever accumulates evidence. Once skill > 0, routing locks onto the best (exploitation).
- `run_goal()` correctness fix - a PARTIAL/unverifiable step now downgrades the goal to PARTIAL (was: left it GOAL_VERIFIED). Never mark a goal verified when any step did not verify.
- Verified: 2-step build case with agent-aware verifier -> cold 0.0, warm 1.0, learning_rate 1.0. 8 eval tests; coordination suite 50 tests. Full suite 6902; 7-8F/113E are pre-existing SQLite 3.40.1 env issues, zero regressions. Committed this turn.

## S285 - Durable Skill Ledger: Evolution That Survives a Restart (`capri_runtime/fleet_skill_store.py`)
- `SQLiteSkillLedger` - a `SwarmSkillLedger` subclass that persists every skill update to a standalone SQLite store and reloads prior skills on construction. Inherits the EMA update rule, `ranked_agents` ordering, and never-inflate discipline; adds only persistence.
- `record()` - delegates the EMA update to the parent, then upserts the resulting (agent, capability, ema, count) to SQLite. The in-memory EMA is the live source of truth; SQLite is the durable copy.
- `_load()` - reconstructs the in-memory skill store from SQLite on construction, so learned routing survives a process restart.
- `close()` / context manager - explicit connection lifecycle. Thread-safe via a per-instance lock (`check_same_thread=False`).
- `FleetCoordinator` integration - drop-in: because `SQLiteSkillLedger` *is* a `SwarmSkillLedger`, the coordinator accepts it directly and `_record_learning` persists through the override. No coordinator change needed.
- Verified: learn in session 1 -> close -> reopen session 2 -> skills reload identically and a new coordinator routes by reloaded evidence (not rotation). 6 regression tests; coordination/skill suites 83 green. Registered in `default_registry()`. Committed this turn.

## S286 - Fleet Training Driver: the Long-Horizon Loop (`capri_runtime/fleet_training.py`)
- `FleetTrainer` - runs the train/learn/evolve loop over multiple rounds. Each round constructs a fresh `FleetCoordinator` bound to one shared durable ledger, so skill accumulates round over round (and across restarts).
- `train(goals, *, verifier)` - runs every round over every training goal, recording per-round goal-verified rate, step-verified rate, and total accumulated skill.
- `TrainingRound` / `TrainingReport` - the learning curve: per-round verified rates, `learning_curve` (the evolution signature), `learning_curve_improved` (final >= first), `skill_grew`, `final_goal_verified_rate`.
- Capstone of the evolution stack: runs (`fleet_coordination`) -> learns (`swarm_learning`) -> measures (`fleet_coordination_eval`) -> persists (`fleet_skill_store`) -> trains (`fleet_training`).
- Verified: training goal with the good agent off the first rotation pick yields the curve 0.0 -> 1.0 -> 1.0 -> 1.0 (round 1 rotation fails, round 2+ skill-locked succeeds). 7 regression tests; coordination/training suites 129 green. Registered in `default_registry()`. Committed this turn.

## S287 - Action-Dependency Sequencing (capri_runtime/reasoning_engineering.py)
- **Sequencing model** — `PlanningConfig` gains optional `action_dependencies`: a mapping of `action_id -> (dependency action_ids, ...)`. Every action must appear as a key; leaves map to an empty tuple.
- **Cycle + dangling detection** — `check_planning` runs a sequencing check: a dependency cycle (direct/transitive, incl. self-loops) or a dangling reference (a dependency to an action id not present as a key) makes the plan structurally unexecutable.
- **Contradiction weighting** — when `plan_verified=True`, a sequencing defect is flagged as a contradiction (`contradiction:verification-claim-with-<defect>`), weighted above a plain omission in `score_reasoning_risk`. An unverified plan with a cycle gets the defect but no contradiction.
- Verified: linear chain passes; self-loop, 2-node cycle, 3-node cycle, and dangling dependencies all detected; cycle contradiction (50) > unverified cycle (40). 11 new tests (35 in suite); full suite 6926, zero new failures. Committed this turn.

## S288 - Self-Consistency Verification (capri_runtime/self_consistency.py)
- **SelfConsistencyVerifier** - wraps any `ProofVerifier` (or callable) and runs `samples` independent verification passes, deriving a consensus from the majority. Drop-in for the `ProofVerifier` protocol (`name` + `verify(claim, ctx) -> ProofReport`).
- **Soundness** - majority decides (VERIFIED only on strict majority); ties and minority-verified outcomes downgrade to PARTIAL; consensus confidence is the mean of the verified sample scores, capped at the claim's own confidence (never-inflate).
- **SelfConsistencyDetail** - per-sample breakdown: status counts, verified share, verified scores, consensus confidence.
- Found via internet search (Wang et al. 2022, self-consistency decoding). 15 tests; proof+self-consistency suites 41 green. Registered in `default_registry()`. Committed this turn.

## S289 - Diversity-of-Thought Consensus (capri_runtime/diversity_consensus.py)
- **DiversityConsensusVerifier** - takes a tuple of distinct verifiers, runs each once, and aggregates with a diversity-aware confidence. Drop-in for the `ProofVerifier` protocol.
- **Majority decides status** - VERIFIED only on a strict majority of distinct verifiers; ties and minority-verified outcomes downgrade to PARTIAL.
- **Diversity-aware confidence** - a claim verified by a single verifier (narrow support) is capped at 0.5; a claim verified by two or more distinct verifiers (broad support) can reach the claim's full confidence. Breadth of independent agreement is a measurable robustness signal.
- **Never inflate** - confidence always capped at the claim's own confidence.
- **Composes with self-consistency** - each ensemble verifier may itself be a `SelfConsistencyVerifier`.
- **Wired into `verify_claim`** - the optional `verifiers` parameter runs the diversity ensemble end-to-end; bad ensembles raise `ProofError`.
- Found via internet search (multi-agent debate / diversity of thought). 21 tests; proof+self-consistency+diversity suites 64 green. Registered in `default_registry()`. Committed this turn.

## S290 - Reflection Memory (capri_runtime/reflection_memory.py)
- **Reflection** - a bounded, validated verbal critique with full provenance: the subject that failed, the source status (REFUTED/PARTIAL), the agent, and the capability.
- **ReflectionStore** - bounded episodic memory (FIFO eviction at max_size, default 16) with scoped retrieval: by subject, by agent, by capability, and a recent() sliding-window view. Deterministic, oldest-first.
- **reflect_on_failure** - the learn-from-failure gate: produces and stores a reflection from a non-verified report via a host-supplied reflect() callable. Returns None for a VERIFIED report (no fabrication from a non-failure).
- Found via internet search (Reflexion, Shinn et al. 2023). Complements the skill ledger: the ledger answers "is this agent good at this" (a scalar); the reflection store answers "what went wrong and what to try" (a reason). 16 tests; reflection+verification suites 80 green. Registered in `default_registry()`. Committed this turn.

## S291 - Durable Reflection Store (capri_runtime/durable_reflection_store.py)
- **SQLiteReflectionStore** - subclasses `ReflectionStore`, inheriting the exact bounded FIFO window, scoped retrieval, and learn-from-failure contract; adds durable persistence: every `add()` is written to SQLite and reflections reload on construction.
- **FIFO eviction on both sides** - when the in-memory window evicts the oldest reflection to stay within `max_size`, it is also deleted from SQLite, so the durable copy holds exactly the same bounded window.
- **Thread-safe** via a per-instance lock; standalone SQLite file; context manager + `close()`.
- Closes the asymmetry with the durable skill ledger (S285): scores and lessons both persist across restarts. 10 tests; reflection store suites 26 green. Registered in `default_registry()`. Committed this turn.

## S292 - Conformal Calibration (capri_runtime/conformal_calibration.py)
- **ConformalCalibrator(risk_level)** - turns heuristic confidence scores into risk-controlled trust decisions with a distribution-free, finite-sample guarantee.
- **CalibrationPoint(confidence, correct)** - one (confidence, correct) observation; nonconformity score is 1-c when correct, 1+c when wrong (a wrong high-confidence verdict is maximally nonconforming).
- **Finite-sample quantile** - threshold q = the ceil((n+1)(1-alpha))-th smallest nonconformity score; the conformal threshold that makes the false-trust rate <= alpha.
- **trust() / is_trusted()** - return TRUST or ABSTAIN; a claim is trusted iff its prediction set is exactly {correct} (correct covered, wrong not).
- **record(confidence, correct)** - online evolving calibration: every ground-truth outcome becomes a calibration point, so the threshold tightens as the verification history grows.
- **Wired into verify_claim** - the optional `calibrator` parameter applies a risk-controlled trust gate: a positive verdict whose confidence the calibrator abstains on is downgraded to UNVERIFIABLE (risk-controlled refusal). The verdict is not self-recorded; the caller records ground-truth outcomes once known.
- Found via internet search (split conformal prediction / conformal risk control, Vovk et al.; UniCR 2025; FermiEval 2025). 17 conformal + 7 wiring tests; proof+conformal suites 50 green. Registered in `default_registry()`. Committed this turn.

## S293 - Evidence Obligations (capri_runtime/evidence_obligations.py)
- **EvidenceObligation(condition, basis, severity)** - a single obligation: the checkable condition, the evidence basis that may settle it, and the severity.
- **Evidence basis** - RECORD (settled by the agent's own recorded evidence) or WORLD (needs an independent world-check against the delivered state). A WORLD obligation can never be settled by the agent's own record - the spoofing resistance.
- **Severity** - MUST (acceptance depends on it) or SHOULD (advisory; tracked but does not block).
- **ObligationSet** - a bounded, validated collection with must()/should() views.
- **check_obligations(obligations, record_evidence, world_check)** - returns an ObligationReport with per-obligation discharge and all_must_discharged. RECORD obligations are settled by record evidence; WORLD obligations need a world_check and are unmet without one (fail-closed).
- **Wired into verify_claim** - the optional `obligations` and `world_check` parameters apply a fail-closed gate: a VERIFIED verdict with an unmet MUST obligation is folded down to PARTIAL. Composes with the conformal trust gate (S292): obligations fold first, then confidence trust.
- Found via internet search (verification-and-self-improvement obligations, arXiv 2610.10611; evidence-gated claim admissibility, arXiv 2607.14890, 2611.34132). 27 obligation + 10 wiring tests; proof+obligation suites 70 green. Registered in `default_registry()`. Committed this turn.

## S294 - Deterministic Plan Acceptance (capri_runtime/plan_acceptance.py)
- **verify_plan_acceptance(plan, profile, requirements)** - gates a plan's acceptance on deterministic hard-constraint checks; a plan is ACCEPTED only when every check passes.
- **Hard-constraint checks** (exact predicate evaluations, deterministic pass/fail):
  - structural - plan non-empty, dependency graph valid (defense in depth).
  - resource - required_resources <= plan.resources (set containment).
  - logical - required_predicates <= plan.predicates (containment).
  - capability - required_capabilities <= plan.capabilities (containment).
  - temporal - estimated_time <= time_budget (threshold comparison).
- **PlanRequirements** - what the goal demands (required resources, predicates, capabilities, time budget). **PlanProfile** - what the plan declares (resources, predicates, capabilities, estimated time). Both validated, bounded.
- **Auditable certificate** - the checks fold into a provenance chain; `AcceptanceReport.certified` re-verifies it, so acceptance is tamper-evident. Acceptance is never based on similarity - that is for ranking/pruning only.
- Found via internet search (SQ-BCP verification-gated acceptance, arXiv 2601.20014). 24 tests. Registered in `default_registry()`. Committed this turn.

## S295 - Plan-Gated Fleet Training (capri_runtime/fleet_training.py)
- **FleetTrainer(..., plan_gate=)** - optional callable `(case, context) -> AcceptanceReport`. When supplied, each goal is admitted only when its plan passes the deterministic hard-constraint acceptance checks (S294).
- **Rejected plan = goal failure** - its steps are not dispatched, it does not count toward the goal-verified rate, and it generates a reflection (keyed by the goal, source_status REFUTED, problems = failed constraints) via the existing reflect_on_failure contract, so later rounds learn from the rejection.
- **Accepted plan / no gate = unchanged** - normal step dispatch and verification; the gate only constrains, never inflates.
- Closes the gap between S294 (plan acceptance) and the learning loop (S286/S290): plan rejections now drive reflection and routing, not just sit unused. 4 wiring tests; training suite 18 green. Committed this turn.

## S296 - Reflection Retrieval Index (capri_runtime/reflection_index.py)
- **`ReflectionIndex(store)`** - read-only wrapper over a `ReflectionStore`. `retrieve(query, *, capability=None, agent=None, limit=5)` ranks the store's reflections by a deterministic relevance score: capability match (+0.5), agent match (+0.25), Jaccard text similarity between the query and each reflection's subject+critique (up to +0.25). Ties break by recency (newer first); zero-score hits fill out the limit only when fewer than `limit` positive hits exist.
- **Voyager-style lesson library** - adapts Voyager's skill-library retrieval (index verified behaviors, retrieve nearest by description) to failure lessons: past critiques are indexed for relevance, so a new task retrieves the most applicable prior lessons instead of starting cold. Retrieval recomputes from the store's bounded contents each call, so the index never goes stale and never modifies the store.
- **`FleetTrainer(..., reflection_index=)`** - optional index wrapping the `reflection_store`. When a plan is rejected (S295) or a step fails, the trainer retrieves the top-3 relevant prior lessons and folds them into the reflection's `problems`, so the generated critique is conditioned on prior lessons. The index must wrap the supplied store (validated); accepted without a store.
- Closes the gap between the reflection store (S290/S291, a passive log) and the learning loop: prior lessons are now indexed, retrieved at failure time, and folded into new critiques, so learning compounds. 19 index tests + 5 wiring tests; training suite 23 green. Committed this turn.

## S297 - Runtime Plan-Acceptance Gate (capri_runtime/fleet_coordination.py)
- **`FleetCoordinator(..., plan_gate=)`** - optional callable `(goal_id, steps, context) -> AcceptanceReport`. When supplied, `run_goal` admits a goal only when its plan passes the deterministic hard-constraint acceptance checks (S294).
- **Rejected plan = fail-closed dispatch** - the goal returns `GOAL_BLOCKED` with no records and no step dispatched, so an unacceptable plan never executes at runtime. The gate runs after the dependency graph is built, before any step dispatch.
- **Accepted plan / no gate = unchanged** - normal step dispatch and verification; the gate only constrains, never inflates.
- Closes the gap left by S295 (plan gate wired into training only): plan acceptance now guards actual goal execution in the coordinator, not just the training loop. 5 gate tests; coordination suite 53 green. Committed this turn.

## S298 - Reflection Retrieval Optimization + Hot-Path Fixes (capri_runtime/reflection_index.py, fleet_coordination.py)
- **Token cache** - `ReflectionIndex.retrieve` tokenizes each reflection's subject+critique text once and caches it by `reflection_id` (reflections are immutable frozen dataclasses), so repeated retrievals no longer re-tokenize every reflection.
- **O(n log n) recency** - recency is derived from the iteration index in the single scoring pass, replacing the O(n²) `reflections.index()` call inside the sort key. Fixed an inverted recency tiebreak so the newest lesson ranks first on equal scores (regression caught by probe, locked by a new test).
- **Hot-path import hoist** - `_record_learning` (runs every step) re-executed a local `from .swarm_learning import SwarmSkillLedger`; no circular-import reason, so hoisted to module level, removing the per-step import from the routing hot path.
- Both optimizations are behavior-preserving. 3 new index tests; full suite 7124, 7F/113E, zero regressions. Committed this turn.

## S299 - Instinct Memory (capri_runtime/instinct_memory.py)
- **`Instinct`** - bounded immutable rule: `(trigger, action, domain, confidence∈[0.3,0.9], evidence, scope, source)`. `is_strong` marks confidence >= 0.7. Adopts ECC's (affaan-m/ECC) continuous-learning-v2 instinct model: atomic learned behaviors, one trigger one action, confidence-weighted, evidence-backed.
- **`InstinctStore`** - bounded FIFO (like the reflection store). `create()`, `reinforce(id, success=)` (success raises confidence toward 0.9, failure lowers toward 0.3, clamped; evidence appended bounded), `for_domain`/`for_capability`/`strong`/`retrieve` (relevance-ranked by domain, capability, Jaccard text), `evolve()` (cluster by domain + flag promotable strong instincts for project->global).
- **`FleetTrainer(..., instinct_store=)`** - optional store. Failures distill into instincts (trigger=capability, action=critique); each step's outcome reinforces the instincts for that capability, so instincts evolve with actual outcomes.
- Unifies reflection (S290), confidence (S292), and retrieval (S296) into actionable, evolving rules. 23 instinct tests + 5 wiring tests; training suite 28 green; full suite 7152, 7F/113E, zero regressions. Committed this turn.

## S300 - Iterative Retrieval (capri_runtime/iterative_retrieval.py)
- **`IterativeRetriever(index, *, max_cycles=3, high_threshold=, mid_threshold=, sufficient=3)`** - progressive refinement over `ReflectionIndex`, adopting ECC's iterative-retrieval skill. Wraps a `ReflectionIndex`; `retrieve(query, *, capability=, agent=, limit=)` runs a **DISPATCH-EVALUATE-REFINE-LOOP**.
- **DISPATCH** - cycle 1 sends the original query; later cycles append terms learned from high-relevance hits.
- **EVALUATE** - candidates are banded by **query-token coverage** (fraction of query tokens a candidate satisfies, 0-1), not the index's raw mixed score (dominated by capability match). High >= `high_threshold`, low < `mid_threshold`.
- **REFINE** - high-relevance hits' tokens fold into the next query; low-relevance hits are excluded from future cycles.
- **LOOP** - stops early once `sufficient` high-relevance hits are gathered, else runs all `max_cycles`. Returns high-coverage hits first, then mid-coverage fillers, capped at `limit`.
- **`FleetTrainer(..., iterative_retriever=)`** - optional. When supplied, `_retrieve_lessons` pulls prior failure lessons through the iterative loop, so broad queries progressively focus on the most relevant prior reflections instead of a single flat pass.
- Closes the retrieval layer of the self-improvement stack (reflection S290, retrieval S296). 14 iterative tests + 2 wiring tests; full suite 7168, 8F/113E, zero regressions. Committed this turn.

## S301 - Tool Decision Ledger (capri_runtime/tool_decision.py)
- **`ToolCandidate(name, kind, *, functionality, maintenance, community, documentation, license_ok, dependencies, exact_match)`** - a candidate solution with its signals. Scores are floats in [0,1]; `license_ok` is a boolean gate; `exact_match` flags a candidate satisfying the need outright. `score()` returns a weighted sum (functionality/maintenance dominate; dependencies penalize).
- **`decide(need, candidates)`** - applies ECC's search-first decision matrix. No candidates or none licensed → **BUILD**; best is an exact, well-maintained (>=0.7), licensed match scoring >=0.75 → **ADOPT**; solid partial (>=0.55) → **EXTEND**; several middling licensed candidates with no standout → **COMPOSE**; else **BUILD**. Returns a `ToolDecision`.
- **`ToolDecision(need, decision, rationale, best_score, candidates_evaluated, chosen)`** - frozen record of the outcome, with its reasoning.
- **`ToolDecisionLedger(max_size=)`** - bounded FIFO history. `record(need, candidates)` evaluates + records; `for_need(need)`; `all()`; `count()`.
- **`Decision`** - enum: ADOPT / EXTEND / COMPOSE / BUILD.
- Turns the search-first workflow from agent guidance into an inspectable, testable process: build-time tool choices become auditable. 19 tests; full suite 7187, 7F/113E, zero regressions. Committed this turn.

## S302 - Investigation Ledger (capri_runtime/investigation_ledger.py)
- **`EvidenceStatus`** - enum: unprocessed / processed / blocked / irrelevant.
- **`HypothesisStatus`** - enum: open / leading / contradicted / verified.
- **`Evidence(evidence_id, source, date, note, status)`** - a primary-evidence item (an original, not a hypothesis).
- **`Hypothesis(hypothesis_id, claim, status, confidence, support, contrad, falsifier)`** - a claim with the evidence supporting/contradicting it, a falsifier, and a status.
- **`InvestigationCase(case_id, question, *, max_evidence=32, max_hypotheses=32)`** - bounded two-record system. `add_evidence`, `add_hypothesis`, `add_support(evidence_id, hypothesis_id)`, `add_contradiction(...)`, `verify`/`falsify`/`set_hypothesis_status`, `evidence`/`hypothesis`/`evidence_all`/`hypotheses`/`verdicts`. Bounded FIFO; evicting evidence drops it from hypotheses' support.
- Structural honesty under sparse input: a blocked original is not a disproved hypothesis; support tracked separately from contradiction; every claim carries its falsifier. 15 tests; full suite 7202, 7F/113E, zero regressions. Committed this turn.

## S303 - Self-Evaluation Scorecard (capri_runtime/self_evaluation.py)
- **`Axis`** - enum: accuracy / completeness / clarity / actionability / conciseness.
- **`AxisScore(axis, score, evidence)`** - one axis's score (1-5) with its evidence. Enforces the evidence rule: any score below 5 must cite concrete evidence; a 5 may carry empty evidence.
- **`SelfEvaluation(task, summary, axis_scores, improvements, self_check)`** - a complete scorecard. Requires all five axes exactly once. `overall` is the simple average rounded to 1 decimal (computed, never self-contradictory). `score_for(axis)`; `weak_axes()` returns axes scored <= 3.
- Reflection made self-critical: a validated, evidence-backed rating that catches omissions and overconfidence before the user has to. 12 tests; full suite 7214, 7F/113E, zero regressions. Committed this turn.

## S304 - Agent Comparison Harness (capri_runtime/agent_comparison.py)
- **`AgentRun(agent, task, passed, cost, time_seconds, run_index)`** - one agent's single run of one task. Cost and time accept int or float.
- **`AgentTaskScore(agent, task, runs, passed_runs, pass_rate, avg_cost, avg_time)`** - aggregated runs for one (agent, task) pair.
- **`AgentSummary(agent, tasks, total_runs, pass_rate, consistency, avg_cost, avg_time)`** - per-agent roll-up. `consistency` = fraction of tasks passed every run.
- **`score_task(runs)`**, **`summarize(task_scores)`**, **`compare(runs)`** - compare ranks agents by pass rate, then consistency, then cost.
- Head-to-head agent selection made measurable: "which agent is best?" becomes a data-backed decision. 14 tests; full suite 7228, 7F/113E, zero regressions. Committed this turn.

## S305 - Introspection Debug Report (capri_runtime/introspection_debug.py)
- **`FailurePattern`** - enum: loop / context_overflow / connection_refused / quota_exhaustion / stale_file / wrong_hypothesis / unknown.
- **`DebugResult`** - enum: success / partial / blocked.
- **`classify_failure(*, error, repeated_tool_calls, context_pressure, connection_error, quota_exhausted, stale_state, tests_failing_after_fix)`** - maps captured signals to a FailurePattern using the skill's diagnosis table, in priority order (loop first).
- **`DebugReport(session, goal, error, pattern, root_cause, recovery_action, result, evidence, follow_up)`** - a structured four-phase self-debug report.
- **`DebugSession(session, max_size=)`** - bounded FIFO history of reports. `report(...)`, `reports()`, `count()`.
- Reproducible self-debugging instead of blind retry: every report names the pattern, cause, recovery, and proof. 16 tests; full suite 7244, 7F/113E, zero regressions. Committed this turn.

## S306 - Architecture Audit Ledger (capri_runtime/architecture_audit.py)
- **`Layer`** - enum of the 12 agent-stack layers: system_prompt / session_history / long_term_memory / distillation / active_recall / tool_selection / tool_execution / tool_interpretation / answer_shaping / platform_rendering / hidden_repair_loops / persistence.
- **`Severity`** - enum: critical / high / medium / low (ranked critical-first).
- **`AuditFinding(symptom, mechanism, layer, root_cause, evidence, severity, confidence)`** - one severity-ranked finding.
- **`ArchitectureAudit(target, findings, fix_plan)`** - `ranked_findings` (critical-first, confidence tie-break); `highest_severity`; `findings_at(severity)`; code-first `fix_plan`.
- **`build_audit(target, findings, fix_plan=())`**, **`AuditLedger(max_size=)`** (bounded FIFO: `record`, `all`, `count`).
- Diagnoses the 12-layer agent stack: "the agent is getting worse" becomes a ranked list of which layer corrupted what. 14 tests; full suite 7258, 7F/113E, zero regressions. Committed this turn.

## S307 - Security Boundary Validators (capri_runtime/security_boundaries.py)
- **`require_agent_id(value, *, max_length=64)`** - allowlist an identifier that becomes a filename/key/selector/argv; hard 64-char max, stricter deployment limits allowed but the boundary cannot be raised.
- **`require_env(name, environ)`** - reject missing or whitespace-only environment values before constructing a client.
- **`workspace_path(workspace, requested)`** - contain filesystem access: reject absolute paths, traversal components, and Windows-unsafe components (reserved device names, trailing dots/spaces, `:` ADS syntax), then prove the resolved path stays inside the workspace.
- **`validate_url(url, *, allowed_schemes=("https",))`** - allow only permitted schemes, require a host, reject embedded credentials, block private-network destinations (loopback, private ranges, link-local, IPv6 loopback/link-local).
- Trust-boundary enforcement that fails closed before any filesystem, network, or credential side effect. 23 tests; full suite 7281, 7F/113E, zero regressions. Committed this turn.

## S308 - Gateway Smoke Test Report (capri_runtime/gateway_smoke_test.py)
- **`SmokeTestReport(local_api_healthy, gateway_probe_status, gateway_log_confirmed, remote_callback_observed, task_terminal, answer_matched, route_restored, blocker="")`** - the smoke-test output contract. `passed` is true only when every critical checkpoint holds and there is no blocker. `checkpoint(name)`.
- **`failure_next_check(observation)`** - maps a failure observation to its next check per the decision table (web page loads/API fails, gateway probe error/404, auth-no-log, task stuck, wrong answer).
- **`SmokeTestLedger(max_size=)`** - bounded FIFO history: `record`, `reports`, `count`.
- A structured, checkable end-to-end gateway pass/fail; a failure becomes a directed next action. 13 tests; full suite 7294, 7F/113E, zero regressions. Committed this turn.

## S309 - Accessibility Audit Report (capri_runtime/accessibility_audit.py)
- **`AccessibilityCheck(criterion, description, required, measured, unit, comparison="at_least")`** - one WCAG success criterion with its threshold and measured value; `passed` computes from the comparison (at_least: measured >= required; at_most: measured <= required).
- **`AccessibilityAudit(target, checks)`** - `passed_checks`, `failing_checks`, `compliance_rate` (fraction passing), `passed` (all checks pass).
- **`build_audit(target, checks)`**, **`AccessibilityLedger(max_size=)`** (bounded FIFO: `record`, `all`, `count`).
- "This UI is accessible" becomes a measurable claim against explicit WCAG 2.2 thresholds. 14 tests; full suite 7308, 7F/113E, zero regressions. Committed this turn.

## S310 - Context Budget Audit (capri_runtime/context_budget.py)
- **`ContextComponent(name, size_bytes, category)`** - one named context component; category is one of the fixed `CONTEXT_CATEGORIES` classes.
- **`ContextBudget(capacity_bytes, max_per_category=50)`** - `add`/`add_all` record components with FIFO eviction past the per-class cap; `total_bytes`, `category_bytes`, `shares` (sum to the total), `categories_sum_to_total`, `heaviest`/`heaviest_n`, `headroom`, `utilization`, `fits`, `report()`.
- Context overhead becomes an accounted, sum-consistent claim; headroom signals when to trim the heaviest classes. 18 tests; full suite 7326, 7F/113E, zero regressions. Committed this turn.

## S311 - Continuous Agent Loop Selector (capri_runtime/agent_loop.py)
- **`LoopSelector.select(need_ci_pr=, need_rfc_decomposition=, need_exploratory_parallel=)`** - routes a need to a `LoopVariant` (`continuous_pr` / `rfc_dag` / `infinite` / `sequential`) via the precedence decision tree, returning a `LoopDecision(variant, rationale)`.
- **`recovery_for(failure_mode)`** - maps each `FailureMode` (loop_churn, repeated_retries, merge_queue_stall, cost_drift) to its ordered recovery actions.
- **`LoopSession(max_size=)`** - `run(need, ...)` selects and records a `LoopRun` (need, variant, failure_mode, recovery); `all`, `count`, `variants_used`.
- "Which loop, and what to do on failure" becomes a checkable, deterministic answer. 23 tests; full suite 7349, 7F/113E, zero regressions. Committed this turn.

## S312 - Content-Hash File Cache (capri_runtime/content_hash_cache.py)
- **`content_hash(data)`** - SHA-256 hex of bytes/str; **`hash_reader(read_chunk)`** - streaming SHA-256 for large inputs.
- **`ContentHashCache(cache_dir=None)`** - in-memory or file-backed (`{hash}.json`); `get`/`put`/`put_value`/`clear`; counts `hits`/`misses`; corruption degrades to a miss.
- **`extract_with_cache(compute_fn, source_path, file_hash, cache=, cache_enabled=)`** - service layer (cache check -> compute -> store) wrapping a pure compute function.
- Cache key is content identity (rename = hit, change = miss). 21 tests; full suite 7370, 7F/113E, zero regressions. Committed this turn.

## S313 - Config Health Rule Staleness (capri_runtime/config_health.py)
- **`RuleRecord(rule, fires)`** - one rule-health record.
- **`RuleHealthLog(window=5)`** - bounded FIFO of recent records; `add`/`add_many`; `RuleHealthLog.from_jsonl(text, window=)` skips malformed lines.
- **`analyze()`** -> `StalenessReport(window, total_records, verdict_possible, fire_totals, stale_rules, active_rules)` - flags stale rules (zero fires across the window) and active rules; verdict gated on enough records.
- "Which guards are stale?" becomes a checkable, deterministic answer. 13 tests; full suite 7383, 7F/113E, zero regressions. Committed this turn.

## S314 - Config GC Permission Redundancy (capri_runtime/config_gc.py)
- **`parse_grant(entry)`** - splits a `Tool(spec)` allow-entry into a `Grant(tool, spec, raw)`; returns None for non-grant forms.
- **`scan_permissions(entries)`** -> `PermissionScan(total, duplicates, shadowed, clean, candidates)` - classifies entries into duplicates (exact repeats), shadowed grants (specific grants covered by a wildcard of the same tool), and clean; `candidates` are ranked `GcCandidate(grant, signal, confidence, evidence)`.
- Duplicates and wildcard-shadowed grants surface as high-confidence removal candidates. 14 tests; full suite 7397, 7F/113E, zero regressions. Committed this turn.

## S315 - Connections Optimizer Scorer (capri_runtime/connections_optimizer.py)
- **`ConnectionSignals(handle, ...)`** - a connection's positive/negative signals (booleans + `[0,1]` floats for bridge_value/engagement/responsiveness).
- **`score_connection(signals, mode=)`** -> `ScoredConnection(handle, net_score, classification, reason)` - weighted net score (mutuals penalized less); classifies prune/review/keep against mode-gated thresholds.
- **`optimize(signals, mode=)`** -> `ReviewPack(mode, prune, review, keep)`.
- "Who to prune, review, or keep" becomes a computed, checkable answer. 13 tests; full suite 7410, 7F/113E, zero regressions. Committed this turn.

## S316 - Domain Context Term Registry (capri_runtime/domain_context.py)
- **`DomainTerm(name, definition, status, source, related=(), avoided_synonyms=())`** - one governed term; `status` is `confirmed` or `needs_confirmation`; `source` is the required evidence.
- **`TermRegistry(max_terms=256)`** - `add`, `get`, `terms`, `count`, `confirmed`, `needs_confirmation`, `confirm(name)`.
- Terms must be traceable to evidence; unconfirmed interpretations are marked `needs_confirmation`, not guessed. 14 tests; full suite 7424, 7F/113E, zero regressions. Committed this turn.

## S317 - Content Engine Quality Gate (capri_runtime/content_engine.py)
- **`BANNED_PHRASES`** — the fixed ban list of generic hype language.
- **`ContentDraft(platform, body, claims=())`** — one draft; `platform` is one of the known platforms.
- **`check_draft(draft)`** -> `GateReport(platform, passed, claim_count, banned_phrases, findings)` — flags banned phrases (case-insensitive), enforces one-claim-per-post, detects trailing engagement bait.
- **`check_campaign(drafts)`** -> `CampaignReport(drafts_checked, draft_reports, duplicates, passed)` — flags copy duplicated across platforms.
- "Is this content ready to publish?" becomes a computed, checkable answer. 16 tests; full suite 7440, 7F/113E, zero regressions. Committed this turn.

## S318 - Change Impact Blast-Radius (capri_runtime/change_impact.py)
- **`DependencyGraph`** - `add_node`, `add_dependency(node, depends_on)`, `add_dependencies(node, tuple)`; `nodes`, `dependencies_of(node)`, `dependents_of(node)` (reverse edges).
- **`blast_radius(graph, changed)`** -> `ImpactReport(changed, directly_affected, affected, unverified, cycles)` with `blast_radius` (count) - computes the impact surface via reverse reachability; detects dependency cycles and marks cycle nodes `unverified`.
- "What does this change break?" becomes a computed, checkable answer against the real dependency graph. 13 tests; full suite 7453, 7F/113E, zero regressions. Committed this turn.

## S319 - Module Regression Ledger (capri_runtime/module_regression.py)
- **`ModuleEntry(name, downstream, command, rule)`** - one module's regression record.
- **`RegressionLedger(max_modules=128)`** - `add`, `get`, `modules`, `count`, `required_for(changed)` -> the modules to rerun (changed + transitive downstream).
- **`run_audit(ledger, changed, exit_codes, unverified_edges=())`** -> `AuditReport(changed, required, run, failures, unverified, passed)` - gates the verdict on exit codes; a missing command is a failure; an affected unverified edge blocks all-green.
- "Did this change break a downstream module?" becomes a computed verdict. 18 tests; full suite 7471, 7F/113E, zero regressions. Committed this turn.

## S320 - Recursive Decision Ledger (capri_runtime/recursive_decision_ledger.py)
- **`Candidate(id, score)`** - one candidate with its metric score.
- **`Rollout(rollout_id, candidates, prior_winner_score, ensemble_match, recursive_match, latest_match, live_approved)`** - one rollout; `top_candidate`/`top_score`, `beats_prior`, `coherence_holds`, and `promoted` (true only when it beats the prior winner, all coherence marks hold, and the live action was explicitly approved).
- **`DecisionLedger(max_rollouts=32)`** - `record` a rollout and apply the promotion gate; the **accepted winner** advances only on a valid promotion, and the gate reports its reason otherwise.
- "Should this candidate be promoted?" becomes a computed gate - and recursive confidence never auto-approves a live action. 19 tests; full suite 7371, 119F/9E, zero regressions. Committed this turn.

## S321 - Canary Watch (capri_runtime/canary_watch.py)
- **`CanaryCheck(name, value, baseline)`** - one observed check with its `delta`.
- **`CanaryRule(check, level, op, threshold)`** - a threshold rule; `op` covers `gt/lt/gte/lte/ne/eq`, `delta_gt` (value minus baseline above threshold), `ratio_gt` (value above a factor of baseline), and `is_none`.
- **`DEFAULT_RULES`** - the skill's critical/warning thresholds (HTTP status, console errors, LCP, CLS, API latency, API status, static assets, SSE heartbeat).
- **`evaluate_check(check, rules)`** -> `CheckResult`; **`watch_canary(checks, rules)`** -> `CanaryReport(status, results)` - rolls up to CRITICAL if any check is critical, WARNING if any is warning, else HEALTHY.
- "Is this deploy clean?" becomes a computed verdict from observed checks against thresholds. 22 tests; full suite 7393, 119F/9E, zero regressions. Committed this turn.

## S322 - Click-Path Audit (capri_runtime/click_path_audit.py)
- **`Action(name, sets, resets)`** - one state-store action: fields it sets and fields it resets as a side effect.
- **`audit_handler(touchpoint, calls, expected_final=None)`** -> `HandlerTrace(steps, final_state, conflicts)` - applies sets/resets in order to compute the final state; flags **Sequential Undo** conflicts (a reset undoes a prior set to a different value) and, with `expected_final`, **Final-state mismatch** conflicts. `verdict` is `BUG (sequential undo)` or `OK`.
- "Does this handler actually do what the button promises?" becomes a computed trace over ordered set/reset effects. 17 tests; full suite 7410, 119F/9E, zero regressions. Committed this turn.

## S323 - Contract-First Validator (capri_runtime/contract_first.py)
- **`FieldSpec(name, type, required, nullable, enum, minimum, maximum)`** - one field's contract (types: string/number/integer/boolean; bool kept distinct from integer/number).
- **`Contract(name, fields)`** - an ordered collection of unique field specs with a `required_names` view.
- **`validate_payload(payload, contract)`** -> `ValidationReport(contract, violations)` - collects all violations (`missing`, `type`, `null_not_allowed`, `enum`, `minimum`, `maximum`); `valid` and `by_field` grouping.
- "Does this payload satisfy the contract?" becomes a computed list of violations. 21 tests; full suite 7431, 119F/9E, zero regressions. Committed this turn.

## S324 - Architecture Decision Records (capri_runtime/architecture_decision_records.py)
- **`ADR(number, title, status, superseded_by, date)`** - one decision record (statuses: proposed/accepted/deprecated/superseded).
- **`ADRStore(max_adrs=128)`** - `add`, `get`, `adrs`, `count`, `accept`, `deprecate`, `supersede(old, new)` (marks old superseded by new, both must exist), `current` (accepted, non-superseded, non-deprecated), `current_decision` (latest current).
- "What is the decision in effect now?" becomes a computed query over the lifecycle ledger. 16 tests; full suite 7447, 119F/9E, zero regressions. Committed this turn.

## S325 - Delivery Gate (capri_runtime/delivery_gate.py)
- **`evaluate_delivery_gate(edit_count, disk_free_gb, libs_updated, growth_log_updated, memory_dir_exists, rationalization_hits, stop_hook_active, ...)`** -> `GateDecision(status, blocking, warnings, reminders)`.
- **Status `PASS` / `WARN` / `BLOCK`** - blocks on disk critical, or (complex task) `>=3` stale learning libs or a stale growth-log; warns on the disk warning band, simple-task staleness, rationalization, or a missing memory dir; `stop_hook_active` short-circuits to PASS.
- "May this session finish?" becomes a computed gate over machine-verifiable facts. 18 tests; full suite 7465, 119F/9E, zero regressions. Committed this turn.

## S326 - AI Regression Testing (capri_runtime/ai_regression_testing.py)
- **`check_required_fields(payload, required)`** -> tuple of missing required fields.
- **`check_parity(output_a, output_b)`** -> tuple of fields present in exactly one output (sandbox/production shape drift).
- **`RegressionSuite(max_snapshots=64)`** - `record(name, baseline)` golden snapshots; `check(name, output, numeric_tolerance=0.0)` -> `SnapshotReport(name, matched, drift)` with `Drift(field, kind, expected, actual)` for missing/value/extra.
- "Did this AI change regress the output?" becomes a computed comparison against a recorded baseline. 20 tests; full suite 7485, 119F/9E, zero regressions. Committed this turn.

## S327 - GateGuard (capri_runtime/gateguard.py)
- **`classify_target(path)`** -> `instruction` / `test` / `data` / `code` / `other` (first-match path classification).
- **`GateGuard(max_cleared=256)`** - `clear(target)` marks a target investigated; `evaluate(tool, target, facts_presented=False)` -> `GateVerdict(action, target, reason, questions)`.
- **Three-stage gate** - DENY the first gated Edit/Write/Bash touch (with the class-appropriate fact questions), FORCE the facts, ALLOW on retry once the target is cleared; non-gated tools always allowed.
- "May this tool call proceed?" becomes a computed demand for evidence rather than self-reported confidence. 18 tests; full suite 7503, 119F/9E, zero regressions. Committed this turn.

## S328 - Typed Error Handling (capri_runtime/error_handling.py)
- **`AppError(message, code, status_code, details, user_message)`** - base typed error; subclasses `NotFoundError`, `ValidationError`, `UnauthorizedError`, `RateLimitError`, `ConflictError` each carry a code, status, and safe user message.
- **`ErrorRouter`** - `register(code, status_code, user_message)` overrides a code's response spec; `route(error)` -> `ErrorResponse(status_code, code, user_message, developer_message, details)`, defaulting to the error's own fields and a generic message (no detail leak) for errors without a user message.
- "How does this error become a response?" becomes a computed routing over typed errors, keeping user messages separate from developer detail. 17 tests; full suite 7520, 119F/9E, zero regressions. Committed this turn.

## S329 - Cost-Aware LLM Pipeline (capri_runtime/cost_aware_llm_pipeline.py)
- **`select_model(text_length, item_count, force_model, ...)`** - route a task to a model tier by complexity thresholds (cheap for simple, expensive for complex; explicit override wins).
- **`CostTracker(budget_limit, records)`** - frozen, immutable; `add` returns a new tracker; `total_cost`, `remaining`, `over_budget`, `count`.
- **`is_retryable(error_kind)` / `retry_decision(error_kind, attempt, max_retries)`** - retry only transient errors, up to max_retries; auth/validation/permanent fail fast.
- **`plan_pipeline(steps, budget)`** -> `PipelinePlan(included, skipped, total_cost)` - greedy priority-ordered selection that fits the budget.
- "Which model, does this fit the budget, and should I retry?" become computed answers. 19 tests; full suite 7539, 119F/9E, zero regressions. Committed this turn.

## S330 - Weighted Scorecard (capri_runtime/weighted_scorecard.py)
- **`Dimension(name, weight)`** / **`Scorecard(dimensions)`** - weighted dimensions; weights must sum to 100%.
- **`DimensionScore(dimension, value, justification, source, proven)`** - a 1-5 rubric score; an unproven (asserted) score is capped at 3.
- **`TensionScore(pole, value)`** - a tension pole scored separately, never averaged into the composite.
- **`evaluate(scorecard, scores, tension=())`** -> `ScorecardReport(scores, weighted_total, tension)` - per-dimension scores, the bias-adjusted weighted total, and tension poles reported separately.
- "How does this competitor score, defensibly?" becomes a computed, evidence-anchored scorecard. 19 tests; full suite 7558, 119F/9E, zero regressions. Committed this turn.

## S331 - Intent-Driven Acceptance Spec (capri_runtime/intent_driven_development.py)
- **`AcceptanceCriterion(id, scenario, action, expected, must_not, verification, priority)`** - one observable criterion; the expected outcome and verification method reject vague words.
- **`IntentSpec(goal, criteria, in_scope, out_of_scope, assumptions)`** - a scoped intent; criteria ids unique and `AC-NNN`.
- **`verify_spec(spec, results)`** -> `SpecReport(passed, failed, pending, verdict)` - results map criterion id to True/False/"pending"; verdict is FAIL on a required failure, PASS when required criteria pass with nothing pending, else PARTIAL.
- "Does this change satisfy the intent?" becomes a computed verification against observable criteria. 18 tests; full suite 7575, 120F/9E, zero regressions. Committed this turn.

## S332 - Agent Harness Contract (capri_runtime/harness_construction.py)
- **`Observation(status, summary, next_actions, artifacts)`** - a tool response following the contract; status is success/warning/error, summary is a non-empty single line.
- **`ToolSpec(name, granularity, input_shape)`** - a tool definition; granularity is micro/medium/macro.
- **`ErrorRecovery(root_cause_hint, safe_retry, stop_condition)`** - the error-recovery contract, all fields required.
- **`build_observation(...)`** and **`select_granularity(risk)`** - build a well-formed observation; risk-based granularity (high→micro, low→medium, overhead→macro).
- "Does this tool response follow the harness contract?" and "which granularity should this tool have?" become computed checks. 23 tests; full suite 7599, 119F/9E, zero regressions. Committed this turn.

## S333 - Evidence-Backed Component Classification (capri_runtime/agent_sort.py)
- **`Component(path, type, evidence, matched, general)`** - a candidate surface with its repo evidence and a matched flag.
- **`classify_component(component)`** -> `DAILY` / `LIBRARY` - DAILY when the matching stack is confirmed by a cited evidence or the component is general; else LIBRARY.
- **`build_evidence_table(components)`** -> `ClassificationPlan(daily, library)` - deterministic split preserving order, with counts.
- **`verify_plan(plan, expected_daily, expected_library)`** - checks a plan against expected counts.
- "Does this repo actually use this component?" becomes a computed, evidence-backed classification. 23 tests; full suite 7622, 119F/9E, zero regressions. Committed this turn.

## S334 - x402 Payment Spending Gate (capri_runtime/payment_spending_gate.py)
- **`SpendingPolicy(per_task_budget, per_session_budget, allowlist, max_per_minute, max_per_hour)`** - the spending controls enforced on every payment.
- **`PaymentAttempt(recipient, amount, minute, hour)`** - one proposed payment with a minute/hour stamp for rate limiting.
- **`PaymentGate(policy, spent_task, spent_session, payments)`** - an immutable gate holding spend and the payment ledger.
- **`authorize(gate, attempt)`** -> `PaymentOutcome(decision, gate)` - checks allowlist, per-task/per-session budgets, and per-minute/per-hour rate limits; returns a new gate when allowed, unchanged when denied.
- "Is this payment permitted under the spending policy?" becomes a computed, policy-enforced decision. 21 tests; full suite 7643, 119F/9E, zero regressions. Committed this turn.

## S335 - Source-Credibility Research Synthesis (capri_runtime/deep_research_synthesis.py)
- **`Source(id, title, url, kind, months_old)`** - a source with a credibility kind (academic/official/news/blog/forum) and recency-adjusted effective credibility.
- **`Claim(statement, source_ids, inference)`** - one synthesized finding backed by source ids.
- **`claim_state(claim, sources)`** -> `verified` / `unverified` - verified only when cross-referenced across two or more distinct known sources.
- **`claim_credibility(claim, sources)`** - the weakest supporting source's effective credibility.
- **`synthesize(topic, claims, sources)`** -> `ResearchReport` - per-claim state + credibility and an overall High/Medium/Low confidence.
- "Is this research finding trustworthy?" becomes a computed, citation-backed confidence level. 26 tests; full suite 7669, 119F/9E, zero regressions. Committed this turn.

## S336 - Deployment Strategy Selector (capri_runtime/deployment_strategy.py)
- **`rollback_mode(strategy)`** - the rollback mechanism for rolling (progressive re-deploy), blue-green (instant switch-back), or canary (traffic re-route).
- **`select_strategy(critical, risk, traffic_splitting)`** -> `DeploymentPlan(strategy, rollback, rationale)` - critical -> blue-green; high-risk -> canary if traffic-splitting, else blue-green; otherwise rolling.
- "Which deployment strategy should I use, and how do I roll it back?" becomes a computed decision. 17 tests; full suite 7686, 119F/9E, zero regressions. Committed this turn.

## S337 - UI Visual Audit Scoring (capri_runtime/design_system_audit.py)
- **`DimensionScore(name, score, examples, fix)`** - one dimension's audit; name is one of the 10 canonical dimensions, score is 0-10.
- **`audit_ui(scores)`** -> `AuditReport(scores, total, average, verdict)` - total (0-100), average (0-10), and a strong/adequate/needs-work verdict.
- **`SLOP_PATTERNS`** and **`check_slop(observed)`** -> `SlopReport(detected)` - which canonical AI-slop patterns were observed, in canonical order.
- "How consistent is this UI, and does it show AI-slop?" becomes a computed, scored audit. 21 tests; full suite 7707, 119F/9E, zero regressions. Committed this turn.

## S338 - Security Hardening Audit (capri_runtime/security_hardening_audit.py)
- **`Control(name, severity, description, required)`** - one security control with a severity and a required flag.
- **`evaluate_control(control, configured)`** -> `ControlStatus(control, status, detail)` - pass / fail (required unconfigured) / warn (optional unconfigured).
- **`hardening_audit(controls, settings)`** -> `SecurityReport(statuses, pass_count, total, score, verdict)` - hardening score (% passing) and a secure / partial / hardening-needed verdict.
- "Is this app security-hardened?" becomes a computed, checklist-backed score. 21 tests; full suite 7728, 119F/9E, zero regressions. Committed this turn.

## S339 - Four-Lens Team Review Synthesis (capri_runtime/dev_team_review.py)
- **`ROLES` / `Persona(role, lens)`** - the preset PM/Architect/Developer/QA panel; the lens is canonicalized from the role.
- **`RoleReview(role, first_reaction, concerns, first_action, question)`** - one persona's review.
- **`synthesize_review(reviews)`** -> `TeamSynthesis(roles_reviewed, consensus_concerns, blocking_count, complete)` - a normalized concern raised by 3+ distinct roles is a blocking consensus concern; `complete` checks all four roles present.
- "What does the whole team think, and what must block this?" becomes a computed cross-role consensus. 17 tests; full suite 7745, 119F/9E, zero regressions. Committed this turn.

## S340 - Council Verdict Synthesis (capri_runtime/council_verdict.py)
- **`VOICES` / `VoicePosition(role, position, stance, reasoning, risk, surprise)`** - the Architect/Skeptic/Pragmatist/Critic panel and one voice's stance (for/against/conditional).
- **`council_verdict(positions)`** -> `CouncilVerdict(recommendation, consensus_stance, consensus_count, strongest_dissent, premise_challenged)` - majority recommendation with a deterministic tie-break, the strongest dissent surfaced, and a skeptic premise check.
- "What is the council's verdict, and what is the strongest dissent?" becomes a computed synthesis. 16 tests; full suite 7760, 120F/9E, zero regressions. Committed this turn.

## S341 - Dual-Review Verdict Gate (capri_runtime/santa_method.py)
- **`Review(verdict, checks, critical_issues, suggestions)`** - one reviewer's typed assessment; verdict is PASS or FAIL.
- **`santa_verdict(review_b, review_c)`** -> `SantaResult(verdict, issues, suggestions)` - NICE only when both pass; otherwise NAUGHTY with merged, deduplicated critical issues and suggestions.
- **`resolve_convergence(rounds, max_iterations)`** -> `ConvergenceOutcome(status, iterations, final_issues)` - ships at the first NICE round, else escalates after the cap.
- "Do both independent reviewers pass, and does the loop converge or escalate?" becomes a computed gate. 19 tests; full suite 7780, 119F/9E, zero regressions. Committed this turn.

## S342 - Locale Key Sync Diff (capri_runtime/i18n_sync.py)
- **`sync_locales(reference, target, locale)`** -> `LocaleDiff(locale, missing, extra, stale, unchanged_count)` - reference keys absent from the target, target-only orphans, and shared keys with changed values.
- **`sync_report(reference, targets)`** -> `SyncReport(diffs, in_sync)` - per-locale drift with an overall in-sync flag (all locales clean across missing/extra/stale).
- "Which translations are missing, orphaned, or stale?" becomes a computed drift report. 17 tests; full suite 7797, 119F/9E, zero regressions. Committed this turn.

## S343 - Hookify Rule Engine (capri_runtime/hookify_rules.py)
- **`parse_rule(name, enabled, event, action, message, pattern, conditions)`** -> `HookRule` - validates and builds a rule from a pattern or a list of conditions.
- **`evaluate_rule(rule, context)`** -> `TriggerResult(triggered, action, message)` - matches a pattern against the event's primary field, or requires all conditions to hold.
- **`parse_markdown_rule(text)`** -> `HookRule` - parses the markdown-with-frontmatter rule file.
- "Does this hookify rule match this bash command, file write, or prompt?" becomes a deterministic evaluation. 37 tests; full suite 7834, 119F/9E, zero regressions. Committed this turn.

## S344 - Inventory Demand Planning (capri_runtime/inventory_demand_planning.py)
- **`classify_segments(skus)`** -> id -> segment (e.g. "AX") - ABC by value contribution + XYZ by demand predictability (CV).
- **`safety_stock(...)` / `safety_stock_variability(...)`** -> safety stock from demand and lead-time variability.
- **`reorder_point(...)` / `eoq(...)` / `inventory_position(...)` / `replenish_decision(...)`** -> reorder sizing and the order/hold decision.
- **`promo_lift(...)` / `post_promo_dip(...)`** -> promotional lift layer and the concentrated post-promo dip.
- **`forecast_accuracy(...)` / `forecast_status(...)`** -> MAPE, WMAPE, bias, MAD, tracking signal, and readiness flags.
- "Which segment is this SKU, how much safety stock, when to reorder, and how accurate is the forecast?" become deterministic calculations. 55 tests; full suite 7888, 120F/9E, zero regressions. Committed this turn.

## S345 - Jira Integration (capri_runtime/jira_integration.py)
- **`can_transition(...)` / `transition(issue, to)`** -> validate and apply a status move against the workflow state machine (To Do -> In Progress -> In Review -> Done, with back-edges).
- **`analyze_ticket(issue)`** -> `TicketAnalysis` - requirements, acceptance criteria, test types, edge cases, test data, and dependencies from the description.
- **`detect_injection(text)`** -> flagged agent-directed phrases (ticket content is untrusted data, not instructions).
- **`workflow_comment(step, ...)`** -> standard progress comments for start/branch/tests/pr/done.
- "Is this transition legal, and what does this ticket actually require?" become deterministic answers. 22 tests; full suite 7911, 119F/9E, zero regressions. Committed this turn.

## S346 - Latency Critical Systems (capri_runtime/latency_critical_systems.py)
- **`percentile(values, p)`** -> the p-th percentile via linear interpolation; **`latency_stats(values)`** -> `LatencyStats(p50, p95, p99, mean, min, max)`.
- **`check_freshness(age, max_age)`** -> is the datum within its freshness budget.
- **`queue_status(depth, high_watermark)`** -> `QueueStatus` with ok/warning/critical backpressure.
- **`slo_check(p95, budget)`** -> `SLOResult(met, margin)`; **`latency_report(...)`** -> a combined health view.
- "Is this latency-sensitive path healthy?" becomes a computed report. 27 tests; full suite 7938, 119F/9E, zero regressions. Committed this turn.

## S347 - Logistics Exception Management (capri_runtime/logistics_exception_management.py)
- **`classify_severity(value, customer_tier, time_sensitivity)`** -> severity level 1-5, the max of the financial, customer, and time axes.
- **`eat_or_fight(value, relationship_strong, repeat_count_30d)`** -> `Decision(action, settlement_floor)` - absorb / file_claim / full_claim / vp_level, or carrier_performance on repeats.
- **`escalation_triggers(record)`** -> the automatic-escalation actions that fire.
- **`prioritize(records)`** -> active exceptions ordered by safety/regulatory, production, perishable, then financial impact and age.
- "How severe is this, should we fight or eat it, and does it need escalation?" become deterministic decisions. 27 tests; full suite 7965, 119F/9E, zero regressions. Committed this turn.

## S348 - MCP Dependency Review (capri_runtime/mcp_dependency_review.py)
- **`classify_selector(selector)`** -> SAFE / HIGH / MEDIUM / REVIEW for a package or image reference.
- **`extract_package(command)`** -> the package selector or image from a runner command (npx, npm exec, bunx, pnpm/yarn dlx, uvx, pipx run, docker run), without executing it.
- **`review_command(...)` / `review_servers(...)`** -> `ReviewFinding` per configured server.
- "Is this package reference pinned, mutable, or ambiguous?" becomes a computed classification. 29 tests; full suite 7994, 119F/9E, zero regressions. Committed this turn.

## S349 - Network Config Validation (capri_runtime/network_config_validation.py)
- **`find_dangerous_commands(lines)`** -> destructive-command findings ({line, command, reason}).
- **`extract_interfaces(config)`** -> {interface, ip, network} records; **`find_duplicate_ips`** / **`find_subnet_overlaps`** build on it.
- **`check_vty_blocks(config)`** -> VTY management-plane issues; **`check_security`** / **`check_missing_hygiene`** -> security and best-practice gaps.
- **`find_stale_references(config)`** -> ACLs/route-maps/prefix-lists applied but never defined.
- "Is this router/switch config safe to apply?" becomes a layered computed check. 23 tests; full suite 8017, 119F/9E, zero regressions. Committed this turn.

## S350 - Open-Source Pipeline (capri_runtime/opensource_pipeline.py)
- **`scan_secrets` / `scan_pii` / `scan_internal_refs`** -> credential, personal-data, and internal-reference matches (CRITICAL).
- **`check_dangerous_files(paths)`** -> files that must never be published (`.env` not `.env.example`, keys, credentials); **`check_config`** -> completeness warnings.
- **`sanitize_scan(files)` / `sanitize_verdict(findings)`** -> findings and a PASS / PASS WITH WARNINGS / FAIL release verdict; **`redact_secret`** -> parameterize a secret.
- "Is this private project safe to release?" becomes a computed fail-closed verdict. 19 tests; full suite 8036, 119F/9E, zero regressions. Committed this turn.

## S351 - Parallel Execution Optimizer (capri_runtime/parallel_execution_optimizer.py)
- **`Lane` / `can_parallel`** -> lane model and the write-surface collision rule.
- **`compute_schedule(lanes)`** -> round placement respecting dependencies and isolation; **`critical_path`** -> longest dependency chain.
- **`lane_matrix` / `verification_table` / `schedule_summary`** -> the plan and its verification table.
- **`planner_state` / `apply_outcome` / `reconcile` / `version_conflict` / `conditional_write_allowed`** -> carry-forward verified/remaining state with fail-closed writes.
- "What can run in parallel, and what has actually been verified?" become computed decisions. 25 tests; full suite 8061, 119F/9E, zero regressions. Committed this turn.

## S352 - Prediction Market Risk Review (capri_runtime/prediction_market_risk_review.py)
- **`review_workflow(profile)`** -> pass/warn/fail findings across advice, venue/regulatory, data-quality, security, and privacy dimensions.
- **`blocked_actions` / `mitigations` / `safe_next_step` / `verdict`** -> the skill's output contract; **`verdict_of`** -> FAIL > WARN > PASS.
- **`ReviewFinding`** / **`PROFILE_FIELDS`** -> the finding model and documented workflow-profile flags.
- "Is this prediction-market workflow safe to run?" becomes a computed fail-closed verdict. 22 tests; full suite 8083, 119F/9E, zero regressions. Committed this turn.

## S353 - Quality Non-Conformance (capri_runtime/quality_nonconformance.py)
- **`western_electric_signals(points, center, sigma)`** -> the four SPC control-chart signals (Rules 1-4).
- **`capability(...)`** -> Cp/Cpk/Pp/Ppk indices and verdict; **`classify_severity`** -> critical/major/minor.
- **`disposition(option, ...)`** -> MRB disposition constraints; **`fault_tree_eval(node)`** -> AND/OR evaluation.
- **`capa_can_close(...)`** -> CAPA closure criteria; **`sampling_plan` / `inspection_switch` / `classify_lot`** -> AQL sampling and switching.
- "Is this process in control, and is this NCR dispositionable?" become computed rule-based decisions. 33 tests; full suite 8116, 119F/9E, zero regressions. Committed this turn.

## S355 - Regex vs LLM Structured Text (capri_runtime/regex_vs_llm_structured_text.py)
- **`parse_structured_text(content)`** -> regex extraction of quiz-style items (id, text, choices, answer) via the skill's compiled pattern.
- **`score_confidence(item)`** -> 1.0 minus penalties (0.3 <3 choices, 0.5 missing answer, 0.2 short text), clamped, with reasons; **`identify_low_confidence(items, threshold=0.95)`** -> flags below threshold.
- **`choose_approach(consistent, repeating, pattern_fraction)`** -> regex-first only when consistent AND repeating AND >90% follows a pattern, else LLM-direct.
- **`clean_text`** -> strips page numbers/markers; **`process_document(content, llm_validator, threshold)`** -> regex -> confidence check -> LLM on flagged items only (injectable validator); **`pipeline_metrics`** -> success rate / low-confidence / LLM-call estimate. `ParsedItem`/`ConfidenceFlag` are frozen.
- "Does regex suffice, or does this item need LLM validation?" become computed rule-based decisions. 19 tests; full suite 8137, 119F/9E, zero regressions. Committed this turn.

## S356 - Safety Guard (capri_runtime/safety_guard.py)
- **`classify_command(command)`** -> scans a shell command against the destructive watchlist (`rm -rf`, `git push --force`, `git reset --hard`, `git checkout .`, `DROP TABLE`/`DROP DATABASE`, `docker system prune`, `kubectl delete`, `chmod 777`, `sudo rm`, `npm publish`, `--no-verify`), returning a `CommandVerdict` (SAFE/DESTRUCTIVE level, matched labels, safer-alternative suggestion).
- **`FreezeScope(allowed_root)`** -> `allows_write(target)` enforces a write-allowed directory tree (absolute prefix, blocks `../` escape).
- **`guard_verdict(command, write_target, freeze)`** -> combined Guard-mode decision: BLOCKED (scope violation, takes precedence) / DESTRUCTIVE (watchlist match) / SAFE. `DESTRUCTIVE_PATTERNS` exposes the catalog; `CommandVerdict` is frozen.
- "Is this command destructive, and is this write in the frozen scope?" become computed rule-based decisions. 29 tests; full suite 8165, 119F/9E, zero regressions. Committed this turn.

## S357 - Skill Comply (capri_runtime/skill_comply.py)
- **`parse_spec(markdown)`** -> extracts the expected behavioral sequence (numbered/bulleted imperative steps) from a markdown skill/rule/agent file into frozen `SpecStep` objects.
- **`generate_scenarios(spec_text, levels)`** -> scenarios at three prompt-strictness levels (supportive/neutral/competing) to measure prompt independence.
- **`classify_step(call, steps, classifier=None)`** -> `StepLabel` (matched step index or extra); injectable LLM classifier hook, deterministic keyword-overlap fallback with plural normalization.
- **`check_ordering(labels, steps)`** -> verifies matched steps appear in the spec's expected sequence.
- **`compliance_report(scenario, trace, steps, classifier=None)`** -> compliance rate (fraction of steps matched, capped at 0.5 on ordering violation) with the full tool-call timeline.
- "Are these rules actually being followed, even when the prompt doesn't support them?" become computed rule-based decisions. 21 tests; full suite 8187, 119F/9E, zero regressions. Committed this turn.

## S358 - Strategic Compact (capri_runtime/strategic_compact.py)
- **`resolve_window(explicit_window, model_id, observed_tokens, native_budget)`** -> resolves the effective context window via the skill's precedence (explicit override, `[1m]` marker, large-window family, observed tokens, native budget, 200k default).
- **`context_threshold(window, native_budget, explicit_threshold)`** -> window-scaled threshold (160k on 200k, 250k on 1M), capped at 80% of a valid native budget; explicit positive overrides, `0` disables.
- **`context_signal(...)`** -> fires at the threshold and re-fires every interval; **`tool_count_signal(...)`** -> fires at the first threshold and every interval after.
- **`phase_decision(phase_transition)`** -> the phase-transition decision table (compact/maybe/no); **`suggest_compact(...)`** -> combines signals + phase into a `CompactDecision` (suggest + reason); 'maybe' does not trigger alone.
- "Is this a good point to compact?" become computed rule-based decisions. 30 tests; full suite 8217, 119F/9E, zero regressions. Committed this turn.

## S359 - TDD Workflow (capri_runtime/tdd_workflow.py)
- **`TDDCycle`** -> RED/GREEN/REFACTOR/COMPLETE state machine; `can_implement` only in RED, `can_refactor` only in GREEN; `confirm_green`/`finish_refactor`/`complete` advance with illegal transitions rejected.
- **`evaluate_red(...)`** -> RED gate (compiled + executed + failed, intended cause, no unrelated error); **`evaluate_green(...)`** -> compiled + executed + passed.
- **`CoverageTracker`** -> unit/integration/E2E aggregation; `overall()` mean, `meets_minimum()` against the 80% threshold.
- **`CheckpointLedger`** -> task -> test -> RED/GREEN evidence mapping (Step 8 source); `record_green` before `record_red` raises.
- **`validate_plan(plan_text)`** -> plan-safety checklist (reject destructive/credential, flag override/fetch-execute); **`translate_validation_intent(command)`** -> whitelisted action (test/lint/typecheck/coverage/build).
- "Is this a valid RED, a valid GREEN, and is this plan safe to follow?" become computed rule-based decisions. 34 tests; full suite 8251, 119F/9E, zero regressions. Committed this turn.

## S360 - Token Budget Advisor (capri_runtime/token_budget_advisor.py)
- **`estimate_input_tokens(text)`** -> canonical heuristics: code-heavy `chars / 4`, prose `words x 1.3`.
- **`classify_complexity(prompt)`** -> Simple/Medium/Medium-High/Complex/Creative with multiplier ranges (3-8x / 8-20x / 10-25x / 15-40x / 10-30x).
- **`response_window(input_tokens, complexity, output_limit)`** -> `input x mult_min .. input x mult_max`, capped at output limit.
- **`level_tokens(...)`** -> per-depth estimate `min + (max-min) * depth/100` (100% -> max); invalid depth raises.
- **`parse_depth_signal(signal, session_level)`** -> shortcut table (numbered/spoken, incl. Spanish) to a level; maintains a prior session level silently.
- **`advisor_plan(prompt, output_limit, language)`** -> full Step 1-3 plan (estimate, classify, present) with a formatted depth-choice block.
- "How many tokens, and at what depth should I answer?" become computed rule-based decisions. 29 tests; full suite 8280, 119F/9E, zero regressions. Committed this turn.

## S361 - Verification Loop (capri_runtime/verification_loop.py)
- **`PhaseResult`** -> one phase's outcome (PASS/FAIL, detail, count), frozen.
- **`VerificationRun`** -> runs the six phases in order, **short-circuiting on a build failure**; `overall` is READY only when every phase passed, `stopped_at` reports where it stopped.
- **`security_scan(files)`** -> Phase 5 secret/console.log grep (PASS/FAIL + issue count); **`diff_review(changed_files)`** -> Phase 6 changed-file inventory review.
- **`TargetAcceptance`** -> separately-reported target verdict (VERIFIED/FAILED/NOT PERFORMED/NOT APPLICABLE); **`build_report(run, target, next_step)`** -> composes a `VerificationReport`, `format()` renders the VERIFICATION REPORT block.
- "Are the build, types, lint, tests, security, and diff all green, and is the target verified?" become computed rule-based decisions. 21 tests; full suite 8301, 119F/9E, zero regressions. Committed this turn.

## S362 - Workspace Surface Audit (capri_runtime/workspace_surface_audit.py)
- **`classify_availability(kind, present, wrapped, has_primitive)`** -> three-way split: AVAILABLE / PRIMITIVE_ONLY / MISSING.
- **`Surface` / `SurfaceInventory`** -> structured repo/env/MCP/plugin/connector inventory with `by_kind` / `by_availability` filters.
- **`GAP_SHAPES` / `classify_gap(gap_type)`** -> gap-type -> ECC-native shape (skill/hook/agent/mcp/setup, default skill).
- **`recommend(gaps, max_per_category=2)`** -> impact-ranked recommendations with per-category cap; **`audit_report(inventory, gaps)`** -> five-section report, `format()` renders it.
- **`env_key_names(env_lines)`** -> env key names only (never values), honoring the no-secrets rule.
- "What can this workspace do now, and what should ECC own next?" become computed rule-based decisions. 23 tests; full suite 8324, 119F/9E, zero regressions. Committed this turn.

## S363 - Repo Scan (capri_runtime/repo_scan.py)
- **`classify_file(path)` / `classify_files(paths)`** -> PROJECT_CODE / THIRD_PARTY / BUILD_ARTIFACT tagging.
- **`detect_libraries(surface)`** -> bundled-dependency detection (FFmpeg, Boost, OpenSSL, etc.) with version extraction.
- **`score_module(...)`** -> four-level verdict: Core Asset / Extract & Merge / Rebuild / Deprecate.
- **`scan_repo(paths, module_specs)`** -> full pipeline (classify, detect, score, risk highlight); **`ScanReport.format()`** -> concise summary.
- "How much code is ours, what's third-party, and what's dead weight?" become computed rule-based decisions. 22 tests; full suite 8346, 119F/9E, zero regressions. Committed this turn.

## S364 - Rules Distill (capri_runtime/rules_distill.py)
- **`extraction_criteria()`** -> the four hard criteria: 2+ skills, actionable do/don't form, clear violation risk, not already in rules.
- **`validate_candidate(...)`** -> deterministic per-criterion validation (2+ skills and actionable-form are mechanical; not-already-in-rules is a supplied flag).
- **`assign_verdict(...)`** -> six-verdict disposition (Append / Revise / New Section / New File / Already Covered / Too Specific) with Too Specific and Already Covered short-circuiting.
- **`dedupe_candidates(...)`** -> merges same-principle candidates (by kebab-case ID), unioning evidence; **`merge_batches(...)`** -> cross-batch merge re-checking the 2+ skills requirement on combined evidence.
- **`candidate_id(principle)`** -> kebab-case candidate ID; **`distillation_report(...)`** -> summary table (skills/rules scanned, per-candidate principle/verdict/target/confidence).
- "Which recurring principles should be promoted to rules, and how?" become computed rule-based decisions. 30 tests; full suite 8377, 120F/9E, zero regressions. Committed this turn.

## S365 - Web Perimeter Audit (capri_runtime/web_perimeter_audit.py)
- **`validate_cache_buster(value)`** -> `^[0-9a-f]{16}$` entropy gate; **`cache_isolation_proven(hit, miss)`** -> HIT-then-MISS query-key isolation proof.
- **Artifact signatures** -> `check_git_head` / `check_git_config` / `check_docker_compose` / `check_env_artifact` / `check_lockfile` / `check_npmrc`.
- **`check_cors_reflection(...)`** -> CRITICAL/HIGH origin reflection; **`check_cache_poisoning(...)`** -> MEDIUM reflection, HIGH on cached replay.
- **Transport/policy** -> `check_hsts` / `check_csp` (flags unsafe-eval, unsafe-inline w/o strict-dynamic) / `check_session_cookie` / `check_error_surface`.
- **`audit_perimeter(responses)`** -> runs all checks over captured responses; **`format_audit(findings)`** -> severity-ranked report mapped to OWASP Top 10:2025 leads, with application-layer areas flagged unverified.
- "Is this web perimeter exposed, and which OWASP 2025 lead does each finding map to?" become computed rule-based decisions. 54 tests; full suite 8431, 120F/9E, zero regressions. Committed this turn.

## S366 - Research Ops (capri_runtime/research_ops.py)
- **`classify_question(question)`** -> routes the ask into a lane: factual / comparison / enrichment / monitoring.
- **`normalize_material(items)`** -> classifies supplied material into already-evidenced facts, needs-verification items, and open questions.
- **`EVIDENCE_TYPES` / `label_claim(claim, source)`** -> the four evidence boundaries: sourced fact / user-provided / inference / recommendation.
- **`select_lane(question_type)`** -> lightest useful evidence path per lane; **`should_monitor(question, recurrence)`** -> recurring-question monitor decision.
- **`research_report(...)` / `format_report(report)`** -> QUESTION TYPE / EVIDENCE / INFERENCE / RECOMMENDATION report; **`verify_report(report, question)`** -> evidence-labeling and freshness checklist.
- "Research this current topic with explicit evidence boundaries" become computed rule-based decisions. 38 tests; full suite 8469, 120F/9E, zero regressions. Committed this turn.

## S367 - Windows Desktop E2E (capri_runtime/windows_desktop_e2e.py)
- **`UIA_QUALITY` / `classify_framework(name)`** -> per-framework UIA quality table (WPF, WinForms, UWP/WinUI 3, Qt 5/6, Win32/MFC) with alias/case normalization.
- **`LOCATOR_PRIORITY` / `recommend_locator(...)`** -> AutomationId > Name > ClassName+index > XPath.
- **`evaluate_testability(controls)`** -> splits controls into stable vs unstable AutomationIds (`TestabilityReport.is_testable`).
- **`FLAKY_CAUSES`** -> flakiness cause->fix table; **`ISOLATION_TIERS`** -> the three isolation tiers.
- **`TestCase` / `TestStep` / `plan_test_case(...)`** -> deterministic test-case planning with smoke/flaky markers; **`TraceRecord` / `make_trace_record(...)`** -> per-step trace with PII redaction; **`format_plan(...)`** -> renders the plan.
- "Plan and model Windows desktop E2E tests deterministically" become computed rule-based decisions. 36 tests; full suite 8505, 120F/9E, zero regressions. Committed this turn.

## S368 - X API (capri_runtime/x_api.py)
- **`classify_auth(operation)`** -> OAuth 1.0a (write) vs OAuth 2.0 Bearer (read/search).
- **`ENDPOINTS` / `classify_operation(operation)`** -> operation -> endpoint catalog + category (post/read/search/media/user).
- **`rate_limit_decision(remaining, reset, now, threshold)`** -> runtime backoff from x-rate-limit headers.
- **`handle_error(status, headers, body)`** -> 201/429/403/generic error classification; **`validate_tweet_length(text)`** -> 280-char limit.
- **`plan_post_thread(tweets)`** -> reply-chained thread plan with over-length flags.
- **`SecurityPolicy` / `evaluate_content_action(...)`** -> untrusted-content policy (no post instructions, no read-triggered writes, no post-link auth, no data to post endpoints); **`format_rate_limit_report(...)`**.
- "Interact with the X API safely and deterministically" become computed rule-based decisions. 38 tests; full suite 8543, 120F/9E, zero regressions. Committed this turn.

## S369 - Yoruba Localization (capri_runtime/yoruba_localization.py)
- **`normalize_text(text)` / `same_normalized_text(a, b)`** -> NFC canonical equivalence (ẹ́ == ẹ+combining acute); ẹ != e.
- **`YORUBA_CHARS` / `has_yoruba_diacritics(text)`** -> detects ẹ/ọ/ṣ and tone-marked vowels.
- **`classify_text(text)`** -> yo / en / mixed (mixed requires an ASCII-only word >= 3 chars alongside Yoruba diacritics).
- **`translate(locale, key, dictionaries)`** -> lookup with explicit English fallback; **`check_fallback(key, dictionaries)`** -> missing-translation detection.
- **`validate_placeholders(text, expected_fields)`** -> interpolation-field preservation.
- **`audit_localization(keys, dictionaries, expected_fields)`** -> missing-translation, tone-stripping (HIGH), and placeholder checks; **`format_report(findings)`** -> the report.
- "Validate Yoruba-English localization deterministically" become computed rule-based decisions. 26 tests; full suite 8569, 120F/9E, zero regressions. Committed this turn.

## S370 - Rust Testing (capri_runtime/rust_testing.py)
- **`classify_test(declaration)`** -> unit / integration / async / property / doc / benchmark from test attributes.
- **`next_phase(phase)`** -> the RED -> GREEN -> REFACTOR -> REPEAT -> RED TDD cycle.
- **`classify_assertion(macro)`** -> equality / inequality / boolean / float / should_panic.
- **`COVERAGE_TARGETS` / `check_coverage(coverage, code_type)`** -> critical 100% / public API 90% / general 80% / generated excluded.
- **`plan_test(...)`** -> deterministic test plan (type, assertions, TDD phase); **`organize_tests(tests)`** -> group by type; **`format_plan(tests)`** -> render the plan.
- "Plan and classify Rust tests deterministically" become computed rule-based decisions. 35 tests; full suite 8604, 120F/9E, zero regressions. Committed this turn.

## S371 - Redis Patterns (capri_runtime/redis_patterns.py)
- **`DATA_STRUCTURE_MAP` / `select_structure(use_case)`** -> string/hash/sorted_set/set/list/stream/hyperloglog for a use case.
- **`select_cache_strategy(requirements)`** -> cache-aside vs write-through; **`select_rate_limit_algo(requirements)`** -> fixed vs sliding window.
- **`select_eviction_policy(workload)`** -> noeviction / allkeys-lru / volatile-lru / allkeys-lfu / volatile-ttl.
- **`validate_key(key)`** -> key-naming convention validation; **`suggest_ttl(data_type)`** -> TTL suggestion.
- **`detect_anti_pattern(usage)`** -> anti-pattern detection; **`plan_redis_usage(...)`** -> deterministic Redis usage plan; **`format_plan(plan)`** -> renders it.
- "Choose and validate Redis patterns deterministically" become computed rule-based decisions. 34 tests; full suite 8638, 120F/9E, zero regressions. Committed this turn.

## S372 - Rust Patterns (capri_runtime/rust_patterns.py)
- **`PATTERN_AREAS` / `classify_pattern_area(concern)`** -> ownership / error_handling / enums / traits / concurrency / module_system / unsafe.
- **`IDIOMS` / `select_idiom(area)`** -> the recommended idiomatic pattern per area.
- **`ANTI_PATTERNS` / `detect_anti_pattern(code)`** -> unwrap-in-production, wildcard match, unnecessary clone, unsafe-without-Safety, and more.
- **`review_rust_code(code)`** -> deterministic review (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Review Rust code against idiomatic patterns deterministically" become computed rule-based decisions. 24 tests; full suite 8662, 120F/9E, zero regressions. Committed this turn.

## S373 - EVM Token Decimals (capri_runtime/evm_token_decimals.py)
- **`normalize_to_wad(amount, decimals)`** -> exact integer scaling to 18-decimal WAD.
- **`wad_to_amount(wad, decimals)`** -> inverse (WAD back to a token's precision).
- **`scale_amount(amount, from_decimals, to_decimals)`** -> exact cross-precision conversion.
- **`human_amount(raw, decimals)`** -> exact `Decimal` human value (no float).
- **`plan_decimals(decimals, fallback)`** -> deterministic runtime-vs-fallback decimals decision; **`format_amount(...)`** -> renders the amount.
- "Compare/price token amounts across EVM chains" become computed rule-based decisions instead of guesswork. 21 tests; full suite 8683, 120F/9E, zero regressions. Committed this turn.

## S374 - Network Interface Health (capri_runtime/network_interface_health.py)
- **`parse_show_interfaces(raw)`** -> block-scoped `show interfaces` parser (name, status, protocol, duplex, speed, input/output errors, CRC).
- **`classify_health(interface)`** -> critical/warning/ok from counters and link state.
- **`counter_trend(baseline, current)`** -> counter increments between snapshots.
- **`evaluate_interfaces(interfaces)`** -> per-interface findings; **`format_report(findings)`** -> renders the report with a summary.
- "Assess interface health from counters" become computed rule-based decisions instead of manual reading. 14 tests; full suite 8697, 120F/9E, zero regressions. Committed this turn.

## S375 - Network BGP Diagnostics (capri_runtime/network_bgp_diagnostics.py)
- **`parse_bgp_summary(raw)`** -> parses `show bgp summary` into neighbor rows (neighbor, remote_as, state, prefixes_received, uptime).
- **`interpret_state(state, prefixes_received)`** -> deterministic first-check guidance per BGP state.
- **`as_path_token_regex(asn)`** -> token-bounded (`_65001_`) AS-path regex.
- **`diagnose_bgp(rows)`** -> per-neighbor triage (established/transport/policy/idle); **`format_report(diagnoses)`** -> renders the report.
- "Triage a BGP neighbor state" become computed rule-based decisions instead of manual reading. 18 tests; full suite 8714, 120F/9E, zero regressions. Committed this turn.

## S376 - Database Migrations (capri_runtime/database_migrations.py)
- **`classify_operation(op)` / `classify_migration(operations)`** -> DDL/DML/mixed classification (schema and data never mixed in one migration).
- **`evaluate_safety(properties)`** -> deterministic pre-apply checklist with pass/warn/fail findings.
- **`plan_expand_contract(requires_dual_write)`** -> expand/migrate/contract phase plan.
- **`detect_anti_pattern(text)`** -> documented migration anti-patterns.
- **`plan_migration(...)`** -> combined plan; **`format_report(plan)`** -> renders it.
- "Plan a safe reversible database migration" become computed rule-based decisions instead of ad-hoc review. 19 tests; full suite 8734, 120F/9E, zero regressions. Committed this turn.

## S377 - Git Workflow (capri_runtime/git_workflow.py)
- **`select_branching_strategy(team_size, release_cadence)`** -> GitHub Flow / Trunk-Based / GitFlow selection.
- **`parse_commit(message)` / `validate_commit(message)`** -> Conventional Commits parsing and validation.
- **`classify_branch(name)`** -> branch-purpose classification.
- **`decide_merge_or_rebase(...)`** -> merge vs rebase from branch properties.
- **`bump_version(version, change)`** -> semantic-version bump; **`detect_git_anti_pattern(text)`** -> bad-practice detection.
- **`plan_git_operation(...)`** -> combined plan; **`format_report(plan)`** -> renders it.
- "Choose a branching strategy / validate a commit / plan a merge" become computed rule-based decisions instead of ad-hoc judgment. 27 tests; full suite 8761, 120F/9E, zero regressions. Committed this turn.

## S378 - Python Patterns (capri_runtime/python_patterns.py)
- **`classify_pattern_area(concern)`** -> exceptions/EAFP, context managers, comprehensions/generators, typing, dataclasses, concurrency, package organization, memory, readability.
- **`select_idiom(area)`** -> the recommended idiomatic pattern per area.
- **`detect_anti_pattern(code)`** -> mutable default args, type() checks, == None, star imports, bare except.
- **`review_python_code(code)`** -> deterministic review (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Review Python code against idiomatic patterns deterministically" become computed rule-based decisions. 22 tests; full suite 8783, 120F/9E, zero regressions. Committed this turn.

## S379 - Golang Patterns (capri_runtime/golang_patterns.py)
- **`classify_pattern_area(concern)`** -> errors, concurrency, interfaces, package organization, structs, memory, readability.
- **`select_idiom(area)`** -> the recommended idiomatic pattern per area.
- **`detect_anti_pattern(code)`** -> naked returns, panic for control flow, context in struct, mixed receivers.
- **`review_go_code(code)`** -> deterministic review (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Review Go code against idiomatic patterns deterministically" become computed rule-based decisions. 20 tests; full suite 8803, 120F/9E, zero regressions. Committed this turn.

## S380 - Security Scan (capri_runtime/security_scan.py)
- **`classify_file(path)`** -> config file type (CLAUDE.md, settings.json, mcp.json, hooks, agents).
- **`grade_from_score(score)`** -> A–F grade from a numeric score.
- **`detect_findings(content, file_type)`** -> findings with severity (hardcoded secrets, Bash(*) allow, command injection, missing deny list, silent error suppression, npx auto-install).
- **`scan_config(files)`** -> 0–100 score with severity deductions + grade; **`format_report(report)`** -> renders it.
- "Scan a config directory for security issues" become computed rule-based decisions instead of manual review. 13 tests; full suite 8815, 120F/9E, zero regressions. Committed this turn.

## S381 - Production Audit (capri_runtime/production_audit.py)
- **`classify_lens(concern)`** -> risk lens (security/auth, data integrity, payments/webhooks, operations, user experience).
- **`score_band(score)`** -> readiness band (Strong/Launchable/Risky/Blocked).
- **`apply_caps(score, cap69_flags, cap84_flags)`** -> deterministic hard caps (69 critical, 84 CI/test).
- **`audit_production(...)`** -> capped score + band + blockers/fixes; **`format_report(report)`** -> renders the recommendation.
- "Is this production-ready / what breaks in prod" become computed rule-based decisions instead of ad-hoc judgment. 19 tests; full suite 8835, 120F/9E, zero regressions. Committed this turn.

## S382 - TypeScript Patterns (capri_runtime/typescript_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (strictness, type design, narrowing, error handling, async, modules, dependencies, performance, type testing, null/undefined).
- **`select_idiom(area)`** -> recommended idiom for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (any-as-speed-hack, enum usage, silent catch, promise chains, barrel exports).
- **`review_typescript_code(code)`** -> frozen `TypeScriptReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which TypeScript pattern applies / what anti-patterns does this code have" become computed rule-based decisions instead of manual review. 31 tests; full suite 8866, 120F/9E, zero regressions. Committed this turn.

## S383 - Kotlin Patterns (capri_runtime/kotlin_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (null safety, immutability, expression bodies, data classes, sealed hierarchies, scope functions, extensions, coroutines, delegation, DSL, sequences, error handling, collections).
- **`select_idiom(area)`** -> recommended idiom for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (force-unwrap !!, mutable state, GlobalScope, exception control flow, nested scope functions).
- **`review_kotlin_code(code)`** -> frozen `KotlinReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which Kotlin pattern applies / what anti-patterns does this code have" become computed rule-based decisions instead of manual review. 35 tests; full suite 8901, 120F/9E, zero regressions. Committed this turn.

## S384 - Perl Patterns (capri_runtime/perl_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (preamble, signatures, context, dereference, type check, error handling, object orientation, regex, data structures, file I/O, module org, tooling).
- **`select_idiom(area)`** -> recommended modern (legacy-to-modern) idiom for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (two-arg open, indirect object syntax, no strict refs, string eval, mutable globals, excessive $_ reliance).
- **`review_perl_code(code)`** -> frozen `PerlReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which modern Perl pattern applies / what anti-patterns does this code have" become computed rule-based decisions instead of manual review. 36 tests; full suite 8937, 120F/9E, zero regressions. Committed this turn.

## S385 - SwiftUI Patterns (capri_runtime/swiftui_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (state management, view composition, navigation, performance, previews, environment).
- **`select_idiom(area)`** -> recommended property-wrapper/technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (legacy ObservableObject/@Published/@StateObject/@EnvironmentObject, async in body/init, view model as @State in child, AnyView, ignored Sendable).
- **`review_swiftui_code(code)`** -> frozen `SwiftUIReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which SwiftUI pattern applies / what anti-patterns does this view have" become computed rule-based decisions instead of manual review. 31 tests; full suite 8968, 120F/9E, zero regressions. Committed this turn.

## S386 - Cisco IOS Patterns (capri_runtime/cisco_ios_patterns.py)
- **`classify_pattern_area(concern)`** -> review area (mode reference, read-only collection, wildcard masks, ACL placement, interface hygiene, change-window verification).
- **`select_idiom(area)`** -> recommended safe practice for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (save before validation, subnet mask as wildcard, wrong ACL direction, disabling protections, pasting full configs).
- **`review_ios_code(code)`** -> frozen `IOSReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which IOS review area applies / what anti-patterns does this config have" become computed rule-based decisions instead of manual review. 31 tests; full suite 8998, 121F/9E, zero regressions. Committed this turn.

## S387 - Dart/Flutter Patterns (capri_runtime/dart_flutter_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (null safety, immutable state, async composition, widget architecture, state management, navigation, networking, error handling, testing).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (bang operator, late overuse, BuildContext after await, widget-as-private-method, unscoped rebuilds).
- **`review_dart_code(code)`** -> frozen `DartReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which Dart/Flutter pattern applies / what anti-patterns does this code have" become computed rule-based decisions instead of manual review. 36 tests; full suite 9035, 120F/9E, zero regressions. Committed this turn.

## S388 - Vue Patterns (capri_runtime/vue_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (project structure, component architecture, composables, state management, router, template patterns, performance, testing, Nuxt patterns, Vue 3.5 APIs).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (destructured defineProps, v-if+v-for, index keys, mutating props, v-html, mixins, Options API, watcher without cleanup).
- **`review_vue_code(code)`** -> frozen `VueReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which Vue pattern applies / what anti-patterns does this code have" become computed rule-based decisions instead of manual review. 40 tests; full suite 9075, 120F/9E, zero regressions. Committed this turn.

## S389 - Vite Patterns (capri_runtime/vite_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (config, plugins, HMR, env vars, server proxy, build optimization, library mode, SSR, dependency pre-bundling, performance, security, pitfalls).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (empty envPrefix, require() in ESM, chunk-per-package, missing peer externals, deprecated esbuild minifier, reassigning hot.data).
- **`review_vite_code(code)`** -> frozen `ViteReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which Vite pattern applies / what anti-patterns does this config have" become computed rule-based decisions instead of manual review. 39 tests; full suite 9114, 120F/9E, zero regressions. Committed this turn.

## S390 - React Patterns (capri_runtime/react_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (render purity, hooks discipline, state location, server/client components, Suspense/error boundaries, forms, data fetching, composition, performance, accessibility, routing).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (derived state in useEffect, side effects in render, conditional hooks, useEffect+fetch, unjustified React.memo, index keys).
- **`review_react_code(code)`** -> frozen `ReactReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which React pattern applies / what anti-patterns does this code have" become computed rule-based decisions instead of manual review. 35 tests; full suite 9148, 121F/9E, zero regressions. Committed this turn.

## S391 - NestJS Patterns (capri_runtime/nestjs_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (structure, bootstrap/validation, modules/controllers/providers, DTO validation, auth/guards, exception filters, config, persistence, testing, production defaults).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (missing global validation, entity leak, logic in controllers, public API without auth, per-route validation, controller transactions).
- **`review_nest_code(code)`** -> frozen `NestReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which NestJS pattern applies / what anti-patterns does this backend have" become computed rule-based decisions instead of manual review. 35 tests; full suite 9183, 121F/9E, zero regressions. Committed this turn.

## S392 - Frontend Patterns (capri_runtime/frontend_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (component composition, custom hooks, state management, performance, forms, error boundaries, animation, accessibility).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (derived state in useEffect, inline refetch, unjustified memoization, index keys, in-place sort, uncontrolled inputs).
- **`review_frontend_code(code)`** -> frozen `FrontendReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which frontend pattern applies / what anti-patterns does this component have" become computed rule-based decisions instead of manual review. 31 tests; full suite 9215, 120F/9E, zero regressions. Committed this turn.

## S393 - Prisma Patterns (capri_runtime/prisma_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (schema design, query optimization, transactions, pagination, error handling, connection pooling, migrations, bulk operations).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (updateMany count as records, $transaction timeout, migrate dev on shared DB, migration checksums, breaking single migration, @updatedAt on bulk writes, soft-delete leak, deleteMany without where).
- **`review_prisma_code(code)`** -> frozen `PrismaReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which Prisma pattern applies / what traps does this query have" become computed rule-based decisions instead of manual review. 32 tests; full suite 9247, 120F/9E, zero regressions. Committed this turn.

## S394 - Backend Patterns (capri_runtime/backend_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (API design, repository/service/controller layers, database query optimization, caching, error handling, auth & rate limiting, background jobs, logging).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (select-all columns, N+1 queries, in-memory rate limiting, missing cache invalidation, missing auth, broad error swallow, unstructured logging).
- **`review_backend_code(code)`** -> frozen `BackendReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which backend pattern applies / what anti-patterns does this server code have" become computed rule-based decisions instead of manual review. 31 tests; full suite 9278, 120F/9E, zero regressions. Committed this turn.

## S395 - PostgreSQL Patterns (capri_runtime/postgres_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (query optimization, schema design, indexing, Row Level Security, connection pooling, configuration).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (unindexed foreign keys, varchar for strings, timestamp without timezone, float for money, offset pagination, missing RLS policy, missing statement timeout).
- **`review_postgres_code(code)`** -> frozen `PostgresReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which PostgreSQL pattern applies / what anti-patterns does this SQL have" become computed rule-based decisions instead of manual review. 30 tests; full suite 9308, 120F/9E, zero regressions. Committed this turn.

## S396 - API Design Patterns (capri_runtime/api_design_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (resource design, HTTP methods & status codes, response format, pagination, filtering/sorting/search, auth & rate limiting, versioning).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (verb in URL, singular resource, snake_case URL, 200 for everything, 200 for created, 500 for validation, large offset pagination, missing versioning, missing rate limit).
- **`review_api_design(code)`** -> frozen `ApiDesignReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which API design pattern applies / what anti-patterns does this endpoint have" become computed rule-based decisions instead of manual review. 33 tests; full suite 9340, 121F/9E, zero regressions. Committed this turn.

## S397 - Angular Patterns (capri_runtime/angular_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (projects, components, reactivity/signals, forms, dependency injection, routing, styling/animations, accessibility, testing, tooling).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (null signal field values, field state without calling the field, older form API, HTML attrs on formField, inject outside context, effect for derived state, $parent.$index in @for).
- **`review_angular_code(code)`** -> frozen `AngularReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which Angular pattern applies / what anti-patterns does this code have" become computed rule-based decisions instead of manual review. 35 tests; full suite 9376, 120F/9E, zero regressions. Committed this turn.

## S398 - Security Review Patterns (capri_runtime/security_review_patterns.py)
- **`classify_pattern_area(concern)`** -> review area (secrets, input validation, SQL injection, auth/authz, XSS, CSRF, rate limiting, sensitive data, blockchain, dependencies).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (hardcoded secrets, unvalidated input, concatenated SQL, tokens in localStorage, unsanitized HTML, missing CSRF, missing rate limit, sensitive data in logs, exposed errors).
- **`review_security_code(code)`** -> frozen `SecurityReviewResult` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which security review area applies / what vulnerabilities does this code have" become computed rule-based decisions instead of manual review. 38 tests; full suite 9414, 120F/9E, zero regressions. Committed this turn.

## S399 - ClickHouse Patterns (capri_runtime/clickhouse_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (table design, query optimization, data insertion, materialized views, performance monitoring, analytics queries, data pipelines).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (select-all, non-indexed filters, individual inserts in a loop, FINAL usage, too many joins, non-time partition key).
- **`review_clickhouse_code(code)`** -> frozen `ClickHouseReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which ClickHouse pattern area applies / what anti-patterns does this code have" become computed rule-based decisions instead of manual review. 33 tests; full suite 9447, 120F/9E, zero regressions. Committed this turn.

## S400 - MySQL Patterns (capri_runtime/mysql_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (schema design, indexing, query patterns, transactions, connection pools, diagnostics, replication, configuration).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (select-star, deep offset pagination, no FK index, long transactions, direct DML on mysql.user, admin grants to app users, stale pooled connections, replica reads after writes).
- **`review_mysql_code(code)`** -> frozen `MySQLReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which MySQL pattern area applies / what anti-patterns does this code have" become computed rule-based decisions instead of manual review. 37 tests; full suite 9484, 120F/9E, zero regressions. Committed this turn.

## S401 - Docker Patterns (capri_runtime/docker_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (compose, Dockerfile, networking, volumes, security, debugging).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (compose in production, data without volumes, running as root, :latest tag, giant all-in-one container, secrets in docker-compose.yml).
- **`review_docker_code(code)`** -> frozen `DockerReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which Docker pattern area applies / what anti-patterns does this code have" become computed rule-based decisions instead of manual review. 32 tests; full suite 9516, 120F/9E, zero regressions. Committed this turn.

## S402 - Kubernetes Patterns (capri_runtime/kubernetes_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (workloads, probes, resource management, RBAC, config/secrets, autoscaling, debugging).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (:latest tag, running as root, no resource limits, plaintext secrets in ConfigMaps, ClusterAdmin grants, PDB minAvailable: 0, Job restartPolicy Always).
- **`review_k8s_code(code)`** -> frozen `K8sReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which Kubernetes pattern area applies / what anti-patterns does this manifest have" become computed rule-based decisions instead of manual review. 34 tests; full suite 9550, 120F/9E, zero regressions. Committed this turn.

## S403 - Terraform Patterns (capri_runtime/terraform_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (project layout, remote state, variables/outputs, secrets, resources, modules, safe workflow).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (apply without saved plan, -auto-approve, local state, one huge state, secrets in .tf/.tfvars, unpinned providers/modules, count over a list, routine -target, editing state by hand, locking disabled).
- **`review_terraform_code(code)`** -> frozen `TerraformReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which Terraform pattern area applies / what anti-patterns does this config have" become computed rule-based decisions instead of manual review. 35 tests; full suite 9585, 120F/9E, zero regressions. Committed this turn.

## S404 - FastAPI Patterns (capri_runtime/fastapi_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (project structure, app factory, configuration, Pydantic schemas, dependency injection, router/endpoints, service layer, testing).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (business logic in handlers, sync DB calls in async routes, missing response_model, missing deterministic ordering, broad exception handling, auth/authz conflation).
- **`review_fastapi_code(code)`** -> frozen `FastAPIReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which FastAPI pattern area applies / what anti-patterns does this code have" become computed rule-based decisions instead of manual review. 34 tests; full suite 9618, 121F/9E, zero regressions in touched modules. Committed this turn.

## S405 - Django Patterns (capri_runtime/django_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (project structure, settings, models, DRF API, service layer, caching, signals, performance).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (N+1 queries, missing select_related, logic in views, missing indexes, uncached expensive queries, broad exception handling, hardcoded SECRET_KEY).
- **`review_django_code(code)`** -> frozen `DjangoReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which Django pattern area applies / what anti-patterns does this code have" become computed rule-based decisions instead of manual review. 37 tests; full suite 9656, 120F/9E, zero regressions. Committed this turn.

## S406 - Spring Boot Patterns (capri_runtime/springboot_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (REST API, repository, service layer, DTOs/validation, caching, async processing, logging, production defaults).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (logic in controllers, field injection, missing @Transactional, trusting X-Forwarded-For, broad exceptions without logging, missing validation, missing cache eviction).
- **`review_springboot_code(code)`** -> frozen `SpringBootReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which Spring Boot pattern area applies / what anti-patterns does this code have" become computed rule-based decisions instead of manual review. 37 tests; full suite 9693, 120F/9E, zero regressions. Committed this turn.

## S407 - Laravel Patterns (capri_runtime/laravel_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (project structure, routing/controllers, Eloquent models, service/actions, validation, API resources, queues/events/jobs, caching).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (logic in controllers, missing eager loading/N+1, missing transactional boundaries, missing validation, missing cache invalidation, hardcoded secrets, missing authorization).
- **`review_laravel_code(code)`** -> frozen `LaravelReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which Laravel pattern area applies / what anti-patterns does this code have" become computed rule-based decisions instead of manual review. 36 tests; full suite 9729, 120F/9E, zero regressions. Committed this turn.

## S408 - MyBatis Patterns (capri_runtime/mybatis_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (mapper design, parameter binding, result mapping, dynamic SQL, transactions/sessions, pagination/reads, batch writes, query performance).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (dollar-brace SQL injection, N+1 nested selects, transaction-on-mapper, raw DefaultSqlSession, SELECT star, deep OFFSET pagination, giant foreach, global automapping, huge XML statement).
- **`review_mybatis_code(code)`** -> frozen `MyBatisReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which MyBatis pattern area applies / what anti-patterns does this code have" become computed rule-based decisions instead of manual review. 40 tests; full suite 9769, 120F/9E, zero regressions. Committed this turn.

## S409 - Quarkus Patterns (capri_runtime/quarkus_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (service layer, REST API, repository/Panache, DTOs/validation, exception mapping, caching, async/Camel, configuration).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (logic in resources, missing @Transactional, missing @Valid, broad exceptions without logging, field injection, hardcoded config secrets, missing cache invalidation).
- **`review_quarkus_code(code)`** -> frozen `QuarkusReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which Quarkus pattern area applies / what anti-patterns does this code have" become computed rule-based decisions instead of manual review. 36 tests; full suite 9805, 120F/9E, zero regressions. Committed this turn.

## S410 - .NET Patterns (capri_runtime/dotnet_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (data models/immutability, dependency injection, async/await, configuration, result pattern, repository/EF Core, middleware, minimal APIs).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (async void, blocking on async, swallowed exceptions, new in constructors, public fields, dynamic in logic, mutable static state, string.Format in loops).
- **`review_dotnet_code(code)`** -> frozen `DotnetReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which .NET pattern area applies / what anti-patterns does this code have" become computed rule-based decisions instead of manual review. 38 tests; full suite 9843, 120F/9E, zero regressions. Committed this turn.

## S411 - JPA Patterns (capri_runtime/jpa_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (entity design, relationships, repository, transactions, pagination, indexing/performance, pooling/caching).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (EAGER on collections, N+1 without fetch join, SELECT * in JPQL, missing @Transactional, read paths without readOnly, Hibernate auto DDL in production, missing indexes).
- **`review_jpa_code(code)`** -> frozen `JpaReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which JPA pattern area applies / what anti-patterns does this code have" become computed rule-based decisions instead of manual review. 35 tests; full suite 9878, 120F/9E, zero regressions. Committed this turn.

## S412 - React Native Patterns (capri_runtime/react_native_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (navigation, state separation, data fetching, lists, styling, native APIs, secure storage, forms).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (unvirtualized lists, server state in client store, tokens in AsyncStorage, unvalidated route params, inline style on hot paths, secrets in the bundle).
- **`review_reactnative_code(code)`** -> frozen `ReactNativeReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which React Native pattern area applies / what anti-patterns does this code have" become computed rule-based decisions instead of manual review. 34 tests; full suite 9912, 120F/9E, zero regressions. Committed this turn.

## S413 - Kotlin Ktor Patterns (capri_runtime/kotlin_ktor_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (application structure, routing DSL, serialization, authentication, error handling, dependency injection, WebSockets, testing).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (logic in routes, missing request validation, missing authentication on write routes, broad exceptions without logging, hardcoded JWT secrets, unvalidated route parameters).
- **`review_ktor_code(code)`** -> frozen `KtorReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which Ktor pattern area applies / what anti-patterns does this code have" become computed rule-based decisions instead of manual review. 34 tests; full suite 9946, 120F/9E, zero regressions. Committed this turn.

## S414 - Kotlin Exposed Patterns (capri_runtime/kotlin_exposed_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (connection pooling, migrations, table definitions, DSL queries, DAO pattern, transactions, repository pattern, JSON columns).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (missing transaction scope, non-suspended transaction, selectAll without pagination, hardcoded DB URL, inline table without DAO, unsuspended query).
- **`review_exposed_code(code)`** -> frozen `ExposedReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which Exposed pattern area applies / what anti-patterns does this ORM code have" become computed rule-based decisions instead of manual review. 34 tests; full suite 9980, 120F/9E, zero regressions. Committed this turn.

## S415 - Compose Multiplatform Patterns (capri_runtime/compose_multiplatform_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (state management, navigation, composable design, platform-specific UI, performance, theming).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (mutableStateOf in a ViewModel, NavController passed into a composable, heavy computation in a composable, LaunchedEffect(Unit) as a ViewModel-init substitute, unstable objects in parameters).
- **`review_compose_code(code)`** -> frozen `ComposeReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which Compose pattern area applies / what anti-patterns does this UI code have" become computed rule-based decisions instead of manual review. 30 tests; full suite 10010, 120F/9E, zero regressions. Committed this turn.

## S416 - React Performance Patterns (capri_runtime/react_performance_patterns.py)
- **`classify_pattern_area(concern)`** -> priority category (waterfalls, bundle size, server-side, client fetching, re-render, rendering, JS micro-perf, advanced).
- **`select_idiom(area)`** -> recommended technique for a category.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (sequential await waterfalls, barrel imports, mutable module-level state, components defined inside components, non-primitive effect deps, `&&` conditional that renders zero).
- **`review_react_performance_code(code)`** -> frozen `ReactPerfReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which React performance category applies / what anti-patterns does this code have" become computed rule-based decisions instead of manual review. 34 tests; full suite 10044, 120F/9E, zero regressions. Committed this turn.

## S417 - Tinystruct Patterns (capri_runtime/tinystruct_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (dispatcher tool, application actions, routing registry, JSON data, database persistence, HTTP features, MCP integration, configuration).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (external JSON library, private @Action, hardcoded main(), manual ActionRegistry registration, missing explicit mode, comma-separated --import).
- **`review_tinystruct_code(code)`** -> frozen `TinystructReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which tinystruct pattern area applies / what anti-patterns does this framework code have" become computed rule-based decisions instead of manual review. 34 tests; full suite 10077, 120F/9E, zero regressions. Committed this turn.

## S418 - PyTorch Patterns (capri_runtime/pytorch_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (device management, reproducibility, model architecture, training loop, data pipeline, checkpointing, performance optimization).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (hardcoded device, missing eval mode, in-place ops breaking autograd, moving the model in the loop, `.item()` before backward, saving the entire model).
- **`review_pytorch_code(code)`** -> frozen `PytorchReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which PyTorch pattern area applies / what anti-patterns does this DL code have" become computed rule-based decisions instead of manual review. 33 tests; full suite 10110, 120F/9E, zero regressions. Committed this turn.

## S419 - Kotlin Coroutines & Flows Patterns (capri_runtime/kotlin_coroutines_flows_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (structured concurrency, Flow patterns, dispatchers, cancellation, testing).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (GlobalScope usage, collecting Flows in init without a scope, MutableStateFlow with mutable collections, catching CancellationException, flowOn(Main) to collect, Flow in @Composable without remember).
- **`review_coroutine_code(code)`** -> frozen `CoroutineReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which coroutines/Flow pattern area applies / what anti-patterns does this async code have" become computed rule-based decisions instead of manual review. 31 tests; full suite 10142, 120F/9E, zero regressions. Committed this turn.

## S420 - Kotlin Testing Patterns (capri_runtime/kotlin_testing_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (TDD workflow, Kotest specs, MockK, coroutine testing, property-based testing, data-driven testing, coverage, Ktor testing).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (mixing frameworks, mocking data classes, Thread.sleep in coroutine tests, skipping the RED phase, testing private functions, ignoring flaky tests).
- **`review_kotlin_testing_code(code)`** -> frozen `KotlinTestingReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which Kotlin testing area applies / what anti-patterns does this test code have" become computed rule-based decisions instead of manual review. 34 tests; full suite 10176, 120F/9E, zero regressions. Committed this turn.

## S421 - UI To Vue Patterns (capri_runtime/ui_to_vue_patterns.py)
- **`classify_pattern_area(concern)`** -> conversion area (page grouping, UI library mapping, asset priority, component extraction, output review, security/privacy).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(text)`** -> documented anti-patterns (committing API keys/config files, missing UI library selection, extracting shared components without reuse, committing customer screenshots, unpinned converter version, mismatched CSS units).
- **`review_ui_to_vue(text)`** -> frozen `UiToVueReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which UI-to-Vue conversion step applies / what anti-patterns does this conversion flow have" become computed rule-based decisions instead of manual review. 34 tests; full suite 10210, 120F/9E, zero regressions. Committed this turn.

## S422 - Next.js & Turbopack Patterns (capri_runtime/nextjs_turbopack_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (bundler selection, file-system caching, dev startup/HMR, bundle analysis, middleware file naming).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(text)`** -> documented anti-patterns (flagging proxy.ts as misnamed, disabling Turbopack unnecessarily, clearing the cache unnecessarily, recommending middleware.ts on Next.js 16+, using webpack in dev without a reason, disabling Turbopack on Next.js 16+).
- **`review_nextjs_turbopack(text)`** -> frozen `NextjsTurbopackReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which Next.js/Turbopack area applies / what anti-patterns does this guidance have" become computed rule-based decisions instead of manual review. 31 tests; full suite 10241, 120F/9E, zero regressions. Committed this turn.

## S423 - Nuxt 4 Patterns (capri_runtime/nuxt4_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (hydration safety, data fetching, route rules, lazy loading/performance, review checklist).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (non-deterministic SSR render, browser APIs in SSR, route.fullPath driving SSR markup, ssr:false as a default mismatch fix, top-level $fetch, missing stable key, side effects in handlers).
- **`review_nuxt4_code(code)`** -> frozen `Nuxt4Review` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which Nuxt 4 area applies / what anti-patterns does this code have" become computed rule-based decisions instead of manual review. 33 tests; full suite 10274, 120F/9E, zero regressions. Committed this turn.

## S424 - Rails Patterns (capri_runtime/rails_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (directory contract, skinny controllers, service objects, form objects, query objects, ActiveRecord idioms, background jobs, views/Hotwire).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (god controllers, fat models, callback chains, nested attributes for complex forms, default scopes on critical models, models named after database concepts, JS before Hotwire).
- **`review_rails_code(code)`** -> frozen `RailsReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which Rails area applies / what anti-patterns does this code have" become computed rule-based decisions instead of manual review. 36 tests; full suite 10309, 121F (known flaky fluctuation), 9E, zero regressions. Committed this turn.

## S425 - Android Clean Architecture Patterns (capri_runtime/android_clean_architecture_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (module structure, dependency rules, use cases, repositories, mappers, dependency injection, error handling).
- **`select_idiom(area)`** -> recommended technique for an area.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (Android framework in domain, entities/DTOs exposed to UI, business logic in ViewModels, GlobalScope/unstructured coroutines, fat repositories, circular module dependencies).
- **`review_android_clean_architecture(code)`** -> frozen `AndroidCleanArchitectureReview` (area + anti-patterns + idiom); **`format_review(review)`** -> renders the report.
- "Which Android/KMP Clean Architecture area applies / what anti-patterns does this code have" become computed rule-based decisions instead of manual review. 33 tests; full suite 10343, 120F/9E, zero regressions. Committed this turn.

## S426 - C++ Testing Patterns (capri_runtime/cpp_testing_patterns.py)
- **`classify_pattern_area(concern)`** -> testing area (TDD, fixtures, mocks vs fakes, CTest, coverage, sanitizers).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (real time/network deps, sleeps, fixed temp paths, over-mocking value objects, brittle log matching, non-deterministic seeds).
- **`review_cpp_testing_code(code)`** -> frozen `CppTestingReview`; **`format_review(review)`** renders it.

## S427 - C# Testing Patterns (capri_runtime/csharp_testing_patterns.py)
- **`classify_pattern_area(concern)`** -> testing area (AAA, parameterized, mocking, integration, builders, organization).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (implementation details, shared mutable state, Thread.Sleep async, ignoring CancellationToken, over-mocking, brittle assertions).
- **`review_csharp_testing_code(code)`** -> frozen `CSharpTestingReview`; **`format_review(review)`** renders it.

## S428 - F# Testing Patterns (capri_runtime/fsharp_testing_patterns.py)
- **`classify_pattern_area(concern)`** -> testing area (unit, assertions, property, mocking, integration, organization).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (implementation details, mutable shared state, Thread.Sleep async, sprintf assertions, ignoring CancellationToken, skipped property tests).
- **`review_fsharp_testing_code(code)`** -> frozen `FSharpTestingReview`; **`format_review(review)`** renders it.

## S429 - Go Testing Patterns (capri_runtime/golang_testing_patterns.py)
- **`classify_pattern_area(concern)`** -> testing area (TDD, table-driven, subtests, helpers, golden files, mocking, benchmarks/fuzzing).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (real time/network deps, sleeps, shared state, implementation details, brittle assertions, non-deterministic seeds).
- **`review_golang_testing_code(code)`** -> frozen `GoTestingReview`; **`format_review(review)`** renders it.

## S430 - Python Testing Patterns (capri_runtime/python_testing_patterns.py)
- **`classify_pattern_area(concern)`** -> testing area (TDD, fixtures, parametrization, mocking, markers, coverage).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (implementation details, shared mutable state, sleeps, real time/network deps, over-mocking, brittle assertions).
- **`review_python_testing_code(code)`** -> frozen `PythonTestingReview`; **`format_review(review)`** renders it.

- Each converts "which testing area applies / what anti-patterns does this test code have" into computed rule-based decisions. 65 tests total; full suite 10408, 120F/9E, zero regressions. Committed this turn.

## S431 - Godot Patterns (capri_runtime/godot_patterns.py)
- **`classify_pattern_area(concern)`** -> pattern area (static typing, scene/node design, signals, resources, autoloads, input lifecycle, lifecycle safety).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (untyped vars, child reaching up, logic in Nodes, hard get_node paths, signals for hot data, mutating shared resources, autoload per-level state, free() instead of queue_free, missing is_instance_valid).
- **`review_godot_code(code)`** -> frozen `GodotReview`; **`format_review(review)`** renders it.

## S432 - Godot Testing Patterns (capri_runtime/godot_testing_patterns.py)
- **`classify_pattern_area(concern)`** -> testing area (logic tests, scene tests, check scene, gdUnit4, GUT, CI headless).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (logic in Nodes, missing --import step, mixing frameworks, non-headless tests, not freeing nodes, mocking the class under test, brittle assertions).
- **`review_godot_testing_code(code)`** -> frozen `GodotTestingReview`; **`format_review(review)`** renders it.

## S433 - MCP Server Patterns (capri_runtime/mcp_server_patterns.py)
- **`classify_pattern_area(concern)`** -> MCP area (tools, resources, prompts, transport, validation, errors).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (missing input schema, raw stack traces, non-idempotent tools, unpinned SDK version, transport-coupled logic, missing rate/cost documentation).
- **`review_mcp_server_code(code)`** -> frozen `McpServerReview`; **`format_review(review)`** renders it.

## S434 - Hexagonal Architecture (capri_runtime/hexagonal_architecture_patterns.py)
- **`classify_pattern_area(concern)`** -> architecture area (domain model, use cases, inbound ports, outbound ports, adapters, composition root, testing per boundary).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (domain framework dependencies, transport in use cases, logic split across layers, hidden service locator, missing outbound port, e2e-only testing).
- **`review_hexagonal_code(code)`** -> frozen `HexagonalReview`; **`format_review(review)`** renders it.

## S435 - Deployment Patterns (capri_runtime/deployment_patterns.py)
- **`classify_pattern_area(concern)`** -> deployment area (rolling, blue-green, canary, Docker, CI/CD, health checks, rollback).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (running as root, :latest tags, single COPY layer, dev deps in prod, secrets in image, missing HEALTHCHECK, no rollback plan, backward-incompatible rolling deploy).
- **`review_deployment_code(code)`** -> frozen `DeploymentReview`; **`format_review(review)`** renders it.

- Each converts "which pattern area applies / what anti-patterns does this code have" into computed rule-based decisions. 127 tests total; full suite 10535, 120F/9E, zero regressions. Committed this turn.

## S436 - React Testing Patterns (capri_runtime/react_testing_patterns.py)
- **`classify_pattern_area(concern)`** -> testing area (component tests, custom hook tests, network mocking, accessibility assertions, coverage targets, test pyramid).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (container.querySelector, render-count assertions, mocking React, mocking child components by default, ignoring act warnings, shared mutable state, skipped tests that pass).
- **`review_react_testing_code(code)`** -> frozen `ReactTestingReview`; **`format_review(review)`** renders it.

## S437 - Perl Testing Patterns (capri_runtime/perl_testing_patterns.py)
- **`classify_pattern_area(concern)`** -> testing area (TDD workflow, assertions, subtests, mocking, coverage, test organization).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (testing implementation, shared state between subtests, missing done_testing, over-mocking, Test::More for new projects, ignoring failures, brittle matching, missing -l flag).
- **`review_perl_testing_code(code)`** -> frozen `PerlTestingReview`; **`format_review(review)`** renders it.

## S438 - Swift Protocol-DI Testing (capri_runtime/swift_protocol_di_testing_patterns.py)
- **`classify_pattern_area(concern)`** -> design area (protocol design, default implementations, mock implementations, dependency injection, Sendable concurrency, error simulation).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (god protocols, mocking internal types, #if DEBUG conditionals instead of DI, missing Sendable conformance, over-engineering protocols).
- **`review_swift_protocol_di_code(code)`** -> frozen `SwiftProtocolDiTestingReview`; **`format_review(review)`** renders it.

## S439 - E2E Testing Patterns (capri_runtime/e2e_testing_patterns.py)
- **`classify_pattern_area(concern)`** -> E2E area (page object model, test structure, Playwright config, flaky-test patterns, artifact management, CI/CD integration).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (arbitrary timeouts, missing auto-wait, clicking during animation, quarantine without a fix, silent unhandled requests, no CI retries, brittle snapshot assertions).
- **`review_e2e_testing_code(code)`** -> frozen `E2eTestingReview`; **`format_review(review)`** renders it.

## S440 - Test Collaboration (capri_runtime/test_collaboration_patterns.py)
- **`classify_pattern_area(concern)`** -> governance area (test inventory, TEST-ID registry, bug regression protection, contract testing, evidence review, test design discipline).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (mirroring every test function, counts as evidence, deleting tests for green, guessing criteria, stale contract assets, snapshot-only assertions, separate green client/server).
- **`review_test_collaboration_code(code)`** -> frozen `TestCollaborationReview`; **`format_review(review)`** renders it.

- Each converts "which testing/governance area applies / what anti-patterns does this code have" into computed rule-based decisions. 122 tests total; full suite 10656, 121F/9E (pre-existing flaky), zero regressions from these modules. Committed this turn.

## S441 - Django Security (capri_runtime/django_security_patterns.py)
- **`classify_pattern_area(concern)`** -> security area (production config, authentication, authorization, SQL injection, XSS/CSRF, secrets/sessions).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (DEBUG=True, hardcoded SECRET_KEY, string-interpolated SQL, mark_safe on user input, disabled CSRF, weak password hashing, insecure cookie flags, mass assignment).
- **`review_django_security_code(code)`** -> frozen `DjangoSecurityReview`; **`format_review(review)`** renders it.

## S442 - Laravel Security (capri_runtime/laravel_security_patterns.py)
- **`classify_pattern_area(concern)`** -> security area (production config, authentication, authorization, Eloquent SQL, XSS/CSRF, secrets/sessions).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (APP_DEBUG enabled, committed .env secrets, string-interpolated SQL, mass assignment, disabled CSRF, weak password hashing, wildcard CORS, session fixation).
- **`review_laravel_security_code(code)`** -> frozen `LaravelSecurityReview`; **`format_review(review)`** renders it.

## S443 - Rails Security (capri_runtime/rails_security_patterns.py)
- **`classify_pattern_area(concern)`** -> security area (production config, authentication, authorization, SQL injection, XSS/CSRF, secrets/uploads).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (raw params mass assignment, string-interpolated SQL, html_safe/raw on user data, disabled CSRF, unfiltered logs, wildcard host header, unvalidated uploads, debug in production).
- **`review_rails_security_code(code)`** -> frozen `RailsSecurityReview`; **`format_review(review)`** renders it.

## S444 - Spring Boot Security (capri_runtime/springboot_security_patterns.py)
- **`classify_pattern_area(concern)`** -> security area (authentication, authorization, input validation, SQL injection, secrets/CSRF, headers/CORS).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (missing @Valid, string-concatenated SQL, hardcoded secrets, CSRF disabled for browser apps, wildcard CORS, plaintext passwords, missing method security, logging PII).
- **`review_springboot_security_code(code)`** -> frozen `SpringBootSecurityReview`; **`format_review(review)`** renders it.

## S445 - Quarkus Security (capri_runtime/quarkus_security_patterns.py)
- **`classify_pattern_area(concern)`** -> security area (authentication, authorization, input validation, SQL injection, secrets/CORS, rate limiting).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (missing @Valid, string-concatenated SQL, hardcoded secrets, wildcard CORS, plaintext passwords, missing role checks, insecure JWT config, logging PII).
- **`review_quarkus_security_code(code)`** -> frozen `QuarkusSecurityReview`; **`format_review(review)`** renders it.

- Each converts "which security area applies / what anti-patterns does this code have" into computed rule-based decisions. 130 tests total; full suite 10787, 120F/9E, zero regressions from these modules. Committed this turn.

## S446 - Django TDD (capri_runtime/django_tdd_patterns.py)
- **`classify_pattern_area(concern)`** -> Django TDD area (tdd workflow, test setup, factories, model tests, API tests, coverage).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (tests written after implementation, DB-touching tests without the db fixture, factory state leaks, unmarked slow tests, real email backend, coverage without a fail-under gate).
- **`review_django_tdd_code(code)`** -> frozen `DjangoTddReview`; **`format_review(review)`** renders it.

## S447 - Django Verification (capri_runtime/django_verification_patterns.py)
- **`classify_pattern_area(concern)`** -> verification phase (environment check, lint/format, migrations, tests/coverage, security scan, config review, diff review).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (DEBUG in production config, unapplied migrations, missing coverage gate, vulnerable dependencies, hardcoded secrets in the diff, debug statements left, missing type hints).
- **`review_django_verification_code(code)`** -> frozen `DjangoVerificationReview`; **`format_review(review)`** renders it.

## S448 - Laravel TDD (capri_runtime/laravel_tdd_patterns.py)
- **`classify_pattern_area(concern)`** -> Laravel TDD area (tdd workflow, test setup, factories, model tests, HTTP tests, coverage).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (tests written after implementation, factory tests without RefreshDatabase, factory state leaks, bcrypt rounds not lowered, real queue in tests, coverage without a fail-under gate).
- **`review_laravel_tdd_code(code)`** -> frozen `LaravelTddReview`; **`format_review(review)`** renders it.

## S449 - Laravel Verification (capri_runtime/laravel_verification_patterns.py)
- **`classify_pattern_area(concern)`** -> verification phase (environment check, lint/static analysis, tests/coverage, security/deps, migrations, deploy readiness).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (APP_DEBUG enabled for production, static analysis not run, vulnerable dependencies, destructive migration without backup, production cache not warmed, queue/scheduler not configured).
- **`review_laravel_verification_code(code)`** -> frozen `LaravelVerificationReview`; **`format_review(review)`** renders it.

## S450 - Quarkus TDD (capri_runtime/quarkus_tdd_patterns.py)
- **`classify_pattern_area(concern)`** -> Quarkus TDD area (tdd workflow, unit tests, Camel route tests, integration tests, coverage, assertions).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (tests written after implementation, missing @Nested grouping, error-path verify without never(), coverage check without a threshold, blocking calls in tests, partial mocks/spies).
- **`review_quarkus_tdd_code(code)`** -> frozen `QuarkusTddReview`; **`format_review(review)`** renders it.

## S451 - Quarkus Verification (capri_runtime/quarkus_verification_patterns.py)
- **`classify_pattern_area(concern)`** -> verification phase (build, static analysis, coverage, dependency/security, native image, health checks, deploy config).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (debug/dev-mode in a native build, static analysis not run, coverage below target, vulnerable dependencies, health checks not verified, production config unvalidated, native build failure).
- **`review_quarkus_verification_code(code)`** -> frozen `QuarkusVerificationReview`; **`format_review(review)`** renders it.

## S452 - Spring Boot TDD (capri_runtime/springboot_tdd_patterns.py)
- **`classify_pattern_area(concern)`** -> Spring Boot TDD area (tdd workflow, unit tests, web layer tests, persistence tests, Testcontainers, coverage).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (tests written after implementation, partial mocks/spies, H2 used where Testcontainers is needed, coverage without a fail-under gate, implementation-detail assertions, slow sequential tests).
- **`review_springboot_tdd_code(code)`** -> frozen `SpringBootTddReview`; **`format_review(review)`** renders it.

## S453 - Spring Boot Verification (capri_runtime/springboot_verification_patterns.py)
- **`classify_pattern_area(concern)`** -> verification phase (build, static analysis, Testcontainers, API tests, security/deps, JaCoCo hotspots, diff review).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (debug profile in production, static analysis skipped, H2 instead of Testcontainers, vulnerable dependencies, hotspots not covered, security disabled, missing API tests).
- **`review_springboot_verification_code(code)`** -> frozen `SpringBootVerificationReview`; **`format_review(review)`** renders it.

## S454 - C++ Coding Standards (capri_runtime/cpp_coding_standards_patterns.py)
- **`classify_pattern_area(concern)`** -> C++ Core Guidelines family (RAII, immutability, F.* functions, C.* classes, R.* resources, constants).
- **`select_idiom(area)`** -> recommended rule.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (raw pointer ownership, manual delete, C-style casts, non-RAII resource handling, mutable global state, exception-safety problems, valueless returns).
- **`review_cpp_coding_standards_code(code)`** -> frozen `CppCodingStandardsReview`; **`format_review(review)`** renders it.

## S455 - Java Coding Standards (capri_runtime/java_coding_standards_patterns.py)
- **`classify_pattern_area(concern)`** -> Java 21+ standard family (naming, immutability/records, Optional, streams, dependency injection, reactive types, exceptions, project layout).
- **`select_idiom(area)`** -> recommended rule.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (mutable entities, Optional on fields, explicit null returns, object-literal streams, raw collections, swallowed exceptions, field injection, getters/setters on immutable types).
- **`review_java_coding_standards_code(code)`** -> frozen `JavaCodingStandardsReview`; **`format_review(review)`** renders it.

## S456 - Coding Standards (capri_runtime/coding_standards_patterns.py)
- **`classify_pattern_area(concern)`** -> TS/JS baseline standard family (naming, immutability, error handling, React hooks/state, API conventions, input validation).
- **`select_idiom(area)`** -> recommended rule.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (object/state mutation, direct DOM access, inline hooks, unvalidated input, swallowed rejections, raw fetch error handling, default params mutated in place, unclear naming).
- **`review_coding_standards_code(code)`** -> frozen `CodingStandardsReview`; **`format_review(review)`** renders it.

## S457 - Conventional Commit Review (capri_runtime/conventional_commit_review_patterns.py)
- **`classify_pattern_area(concern)`** -> commit element (type, scope, subject, body, breaking marker, issue ref).
- **`select_idiom(area)`** -> recommended format.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (missing type, capitalized subject, past-tense subject, body not wrapped, missing issue ref, body not separated from the subject, breaking change not marked, message too long).
- **`review_conventional_commit_code(code)`** -> frozen `ConventionalCommitReview`; **`format_review(review)`** renders it.

- Each converts "which standard/phase/element applies and what anti-patterns does this code have" into computed rule-based decisions. 295 tests total for this batch; full suite 11081, 119F/9E, zero regressions from these modules. Committed this turn.

## S458 - Healthcare CDSS Patterns (capri_runtime/healthcare_cdss_patterns.py)
- **`classify_pattern_area(concern)`** -> CDSS area (drug-drug interaction checking, dose validation, clinical scoring NEWS2/qSOFA, alert severity, EMR integration, patient-safety gates).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (side effects in CDSS, silent failures, missing allergy check, missing dose factors, unvalidated dose, un-audited alerts).
- **`review_healthcare_cdss_code(code)`** -> frozen `HealthcareCdssReview`; **`format_review(review)`** renders it.

## S459 - Healthcare EMR Patterns (capri_runtime/healthcare_emr_patterns.py)
- **`classify_pattern_area(concern)`** -> EMR area (patient-safety-first, encounter flow, clinical templates, medication safety, locked encounters, clinical UI).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (silent drug interactions, missing audit trail, dismissable red flags, tab-switching encounter flow, blocking critical interactions without override, missing accessibility targets).
- **`review_healthcare_emr_code(code)`** -> frozen `HealthcareEmrReview`; **`format_review(review)`** renders it.

## S460 - Healthcare PHI Compliance Patterns (capri_runtime/healthcare_phi_compliance_patterns.py)
- **`classify_pattern_area(concern)`** -> PHI area (data classification, access control/RLS, audit trail, leak vectors, schema tagging, deployment checklist).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (PHI in logs, PHI in URLs, PHI in browser storage, missing row-level security, missing audit trail, missing schema tagging, PHI in error messages).
- **`review_healthcare_phi_code(code)`** -> frozen `HealthcarePhiReview`; **`format_review(review)`** renders it.

## S461 - HIPAA Compliance Patterns (capri_runtime/hipaa_compliance_patterns.py)
- **`classify_pattern_area(concern)`** -> HIPAA gate (is this PHI, BAA, covered entity, minimum necessary, auditable access, guardrails).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (missing BAA, no minimum necessary, third-party sharing without BAA, PHI in logs/URLs/storage, missing audit trail, missing access gating).
- **`review_hipaa_compliance_code(code)`** -> frozen `HipaaComplianceReview`; **`format_review(review)`** renders it.

## S462 - Healthcare Eval Harness Patterns (capri_runtime/healthcare_eval_harness_patterns.py)
- **`classify_pattern_area(concern)`** -> safety-gate category (CDSS accuracy, PHI exposure, data integrity, clinical workflow, integration compliance, CI/CD safety gate).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (no --bail, no coverage threshold, no CI gate, un-gated critical categories, incomplete gate YAML, missing regression baseline).
- **`review_healthcare_eval_harness_code(code)`** -> frozen `HealthcareEvalHarnessReview`; **`format_review(review)`** renders it.

## S463 - Scientific DB OpenAlex Patterns (capri_runtime/scientific_db_openalex_patterns.py)
- **`classify_pattern_area(concern)`** -> OpenAlex area (searching works, work lookup, abstract reconstruction, trust boundary, access/keys, search log).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (API key in committed file, response treated as instructions, DOI not URL-encoded, missing raise_for_status, untrusted data trusted, missing search log).
- **`review_openalex_code(code)`** -> frozen `OpenAlexReview`; **`format_review(review)`** renders it.

## S464 - Scientific DB PubMed Patterns (capri_runtime/scientific_db_pubmed_patterns.py)
- **`classify_pattern_area(concern)`** -> PubMed area (query construction, MeSH/subheadings, filters, E-utilities workflow, output discipline, review checklist).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (invalid field tags, MeSH without synonyms, no rate limiting, API key in committed file, missing raise_for_status, untrusted abstracts, incomplete search log).
- **`review_pubmed_code(code)`** -> frozen `PubMedReview`; **`format_review(review)`** renders it.

## S465 - Scientific DB USPTO Patterns (capri_runtime/scientific_db_uspto_patterns.py)
- **`classify_pattern_area(concern)`** -> USPTO area (PatentSearch workflow, TSDR workflow, file-wrapper history, assignment workflow, source selection, auth/secrets).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (secondary-source-only lookups, API key in committed file, missing raise_for_status, un-cross-checked records, missing retrieval log, legal advice given).
- **`review_uspto_code(code)`** -> frozen `UsptoReview`; **`format_review(review)`** renders it.

## S466 - Scientific Package gget Patterns (capri_runtime/scientific_pkg_gget_patterns.py)
- **`classify_pattern_area(concern)`** -> gget area (installation, CLI patterns, Python patterns, common modules, reproducibility log, review checklist).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (gget not upgraded, missing species/assembly, lost identifier prefixes, no reproducibility log, clinical interpretation of results, unlogged query).
- **`review_gget_code(code)`** -> frozen `GgetReview`; **`format_review(review)`** renders it.

## S467 - Motion Foundations Patterns (capri_runtime/motion_foundations_patterns.py)
- **`classify_pattern_area(concern)`** -> motion-foundations area (motion tokens, spring presets, performance rules, accessibility, SSR safety, animation gates).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (framer-motion import, missing use client, inline springs, animating layout properties, missing reduced-motion gate, SSR-unsafe initial values).
- **`review_motion_foundations_code(code)`** -> frozen `MotionFoundationsReview`; **`format_review(review)`** renders it.

## S468 - Motion Patterns Patterns (capri_runtime/motion_patterns_patterns.py)
- **`classify_pattern_area(concern)`** -> motion area (AnimatePresence conditional rendering, exit animations, page transitions, layout animations, stagger, modal accessibility).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (missing AnimatePresence, missing exit, no mode wait, inline stagger, missing viewport once, modal without accessibility).
- **`review_motion_patterns_code(code)`** -> frozen `MotionPatternsReview`; **`format_review(review)`** renders it.

## S469 - Motion Advanced Patterns (capri_runtime/motion_advanced_patterns.py)
- **`classify_pattern_area(concern)`** -> motion-advanced area (drag and drop, gestures, text animations, SVG animation, custom hooks, imperative useAnimate sequences).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (drag not touch-tested, infinite animation not paused, missing hook cleanup, scope not attached, unequal SVG path commands, mixed spring/transition).
- **`review_motion_advanced_code(code)`** -> frozen `MotionAdvancedReview`; **`format_review(review)`** renders it.

- Each converts "which pattern area/category applies and what anti-patterns does this code have" into computed rule-based decisions. 258 tests total for this batch; full suite 11339, 121F/9E, zero regressions from these modules. Committed this turn.

## S470 - Agent Architecture Audit (capri_runtime/agent_architecture_audit_patterns.py)
- **`classify_pattern_area(concern)`** -> agent-stack layer (wrapper regression, memory contamination, tool discipline, rendering corruption, hidden agent layers, evidence gathering).
- **`select_idiom(area)`** -> recommended audit technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (wrapper regression, memory contamination, tool discipline failure, rendering corruption, hidden agent layers, missing evidence).
- **`review_agent_architecture_audit_code(code)`** -> frozen `AgentArchitectureAuditReview`; **`format_review(review)`** renders it.

## S471 - Agent Eval (capri_runtime/agent_eval_patterns.py)
- **`classify_pattern_area(concern)`** -> eval area (task definitions, metrics, judges, worktree isolation, comparison runs, report output).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (no pinned commit, no deterministic judge, too few trials, no cost tracking, no worktree isolation, no report format).
- **`review_agent_eval_code(code)`** -> frozen `AgentEvalReview`; **`format_review(review)`** renders it.

## S472 - Agent Harness Construction (capri_runtime/agent_harness_construction_patterns.py)
- **`classify_pattern_area(concern)`** -> harness area (action space, observation design, error recovery, context budgeting, architecture pattern, completion verification).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (overlapping tools, opaque output, error-only output, context overloading, no completion check, catch-all tool).
- **`review_agent_harness_construction_code(code)`** -> frozen `AgentHarnessConstructionReview`; **`format_review(review)`** renders it.

## S473 - Agent Introspection Debugging (capri_runtime/agent_introspection_debugging_patterns.py)
- **`classify_pattern_area(concern)`** -> debug phase (failure capture, root-cause diagnosis, contained recovery, introspection report, recovery heuristics, output standard).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (blind retry, no failure capture, no pattern match, speculative recovery, no introspection report, no evidence standard).
- **`review_agent_introspection_debugging_code(code)`** -> frozen `AgentIntrospectionDebuggingReview`; **`format_review(review)`** renders it.

## S474 - Agent Payment x402 (capri_runtime/agent_payment_x402_patterns.py)
- **`classify_pattern_area(concern)`** -> payment area (integration path, spending controls, non-custodial wallet, MCP tools, settlement flow, audit trail).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (unpinned package, agent-set spending policy, no user confirmation, custodial wallet, no audit trail, wrong network default).
- **`review_agent_payment_x402_code(code)`** -> frozen `AgentPaymentX402Review`; **`format_review(review)`** renders it.

## S475 - Agent Runtime Gateway Smoke Test (capri_runtime/agent_runtime_gateway_smoke_test_patterns.py)
- **`classify_pattern_area(concern)`** -> smoke-test area (required inputs, authorization/cleanup, gateway probe, route switch, tool-free task, route restore).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (no route restore, no auth probe, no callback check, production app switched, no cleanup, credentials in URL).
- **`review_agent_runtime_gateway_smoke_test_code(code)`** -> frozen `AgentRuntimeGatewaySmokeTestReview`; **`format_review(review)`** renders it.

## S476 - Agent Security Hardening (capri_runtime/agent_security_hardening_patterns.py)
- **`classify_pattern_area(concern)`** -> hardening area (trust boundaries, identifier validation, filesystem containment, credential protection, fail-closed, enforcement evidence).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (untrusted input trusted, default write access, no action-boundary validation, unbounded identifier, path traversal, secrets in logs, no fail-closed).
- **`review_agent_security_hardening_code(code)`** -> frozen `AgentSecurityHardeningReview`; **`format_review(review)`** renders it.

## S477 - Agent Self-Evaluation (capri_runtime/agent_self_evaluation_patterns.py)
- **`classify_pattern_area(concern)`** -> eval axis (accuracy, completeness, clarity, actionability, conciseness, scorecard).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (everything is a 5, no evidence, scope creep, re-litigate, preference not evidence, no improvement plan).
- **`review_agent_self_evaluation_code(code)`** -> frozen `AgentSelfEvaluationReview`; **`format_review(review)`** renders it.

## S478 - Agentic Engineering (capri_runtime/agentic_engineering_patterns.py)
- **`classify_pattern_area(concern)`** -> principle area (completion criteria, eval-first loop, task decomposition, model routing, review focus, tool-result interpretation, cost discipline).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (no completion criteria, no eval-first loop, unbounded units, no model routing, style-only review, misread tool result, no cost discipline).
- **`review_agentic_engineering_code(code)`** -> frozen `AgenticEngineeringReview`; **`format_review(review)`** renders it.

## S479 - Agentic OS (capri_runtime/agentic_os_patterns.py)
- **`classify_pattern_area(concern)`** -> OS layer (kernel, specialist agents, slash commands, file-based memory, scheduled automation, state management).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (non-declarative kernel, no routing rules, missing agent registry, DB memory, inline long docs, no slash commands, state not tracked).
- **`review_agentic_os_code(code)`** -> frozen `AgenticOsReview`; **`format_review(review)`** renders it.

## S480 - AI-First Engineering (capri_runtime/ai_first_engineering_patterns.py)
- **`classify_pattern_area(concern)`** -> ops area (process shifts, architecture, code review, eval coverage, acceptance criteria, testing standard).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (implicit behavior, style-only review, no eval coverage, no acceptance criteria, weak decomposition, no regression coverage, no integration checks).
- **`review_ai_first_engineering_code(code)`** -> frozen `AiFirstEngineeringReview`; **`format_review(review)`** renders it.

## S481 - Benchmark (capri_runtime/benchmark_patterns.py)
- **`classify_pattern_area(concern)`** -> benchmark mode (page performance, API performance, build performance, before/after, target thresholds, CI integration).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (no baseline stored, no before/after, no percentiles, no CI gate, no target thresholds, untracked baseline).
- **`review_benchmark_code(code)`** -> frozen `BenchmarkReview`; **`format_review(review)`** renders it.

## S482 - Benchmark Methodology (capri_runtime/benchmark_methodology_patterns.py)
- **`classify_pattern_area(concern)`** -> methodology area (nine dimensions, scoring rubric, tension axes, data collection, bias controls, profile card).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (composite score, asserted not proven, aesthetic bias, recency bias, no calibration, no tension plot, missing evidence).
- **`review_benchmark_methodology_code(code)`** -> frozen `BenchmarkMethodologyReview`; **`format_review(review)`** renders it.

## S483 - Benchmark Optimization Loop (capri_runtime/benchmark_optimization_loop_patterns.py)
- **`classify_pattern_area(concern)`** -> loop area (goal/metric, required baseline, variant testing, run ledger, hard constraints, recursive search, promotion gate).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (no baseline, no hard constraints, no search budget, no ledger, lowered standard, single attempt, unbounded recursion, no promotion gate).
- **`review_benchmark_optimization_loop_code(code)`** -> frozen `BenchmarkOptimizationLoopReview`; **`format_review(review)`** renders it.

## S484 - Autonomous Agent Harness (capri_runtime/autonomous_agent_harness_patterns.py)
- **`classify_pattern_area(concern)`** -> harness area (consent boundaries, persistent memory, scheduled operations, dispatch, task queue, dry-run plans).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (no consent boundary, in-session cron, unauth dispatch, no task queue, no dry-run, no memory persistence, computer use without isolation).
- **`review_autonomous_agent_harness_code(code)`** -> frozen `AutonomousAgentHarnessReview`; **`format_review(review)`** renders it.

## S485 - Autonomous Loops (capri_runtime/autonomous_loops_patterns.py)
- **`classify_pattern_area(concern)`** -> loop pattern (sequential pipeline, REPL, infinite agentic loop, continuous PR loop, de-sloppify, RFC-driven DAG).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (no isolation, no exit-code propagation, negative instructions, no cleanup pass, no model routing, no quality gate, no merge coordination).
- **`review_autonomous_loops_code(code)`** -> frozen `AutonomousLoopsReview`; **`format_review(review)`** renders it.

- Each converts "which pattern area/phase/axis applies and what anti-patterns does this code have" into computed rule-based decisions. 358 tests total for this batch; full suite 11697, 121F/9E, zero regressions from these modules. Committed this turn.
## S486 - Docs Governance (capri_runtime/docs_governance_patterns.py)
- **`classify_pattern_area(concern)`** -> governance area (intent routing, read-only audit, role contract, intent match, audit scope, governance boundary).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (speculative routing, doc authoritative over code, mutating audit, missing role contract, scope misuse, duplicate docs).
- **`review_docs_governance_code(code)`** -> frozen `DocsGovernanceReview`; **`format_review(review)`** renders it.

## S487 - Documentation Lookup (capri_runtime/documentation_lookup_patterns.py)
- **`classify_pattern_area(concern)`** -> lookup area (resolve library id, library selection, fetch docs, use documentation, query limits, secret redaction).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (training-data reliance, no library id, no library selection, over-querying, secrets in query, stale docs).
- **`review_documentation_lookup_code(code)`** -> frozen `DocumentationLookupReview`; **`format_review(review)`** renders it.

## S488 - Living Docs Governance (capri_runtime/living_docs_governance_patterns.py)
- **`classify_pattern_area(concern)`** -> governance role (inventory, constitution, map, status, history, harness wiring).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (no inventory, role duplication, no harness wiring, doc as truth, wrong-role update, secret in docs, parallel system).
- **`review_living_docs_governance_code(code)`** -> frozen `LivingDocsGovernanceReview`; **`format_review(review)`** renders it.

## S489 - Context and Decisions (capri_runtime/context_and_decisions_patterns.py)
- **`classify_pattern_area(concern)`** -> context area (domain glossary, refine language, ADR handoff, evidence check, scope boundary, confirmation gate).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (empty context, impl in context, second ADR system, guessed interpretation, synonym collision, scope creep, no ADR handoff).
- **`review_context_and_decisions_code(code)`** -> frozen `ContextAndDecisionsReview`; **`format_review(review)`** renders it.

## S490 - Knowledge Ops (capri_runtime/knowledge_ops_patterns.py)
- **`classify_pattern_area(concern)`** -> knowledge layer (source store, local memory, memory graph, knowledge repo, external store, local archive).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (one store, no layer, no dedupe, no redaction, no routing, no index, full snapshot dump).
- **`review_knowledge_ops_code(code)`** -> frozen `KnowledgeOpsReview`; **`format_review(review)`** renders it.

## S491 - Module Governance (capri_runtime/module_governance_patterns.py)
- **`classify_pattern_area(concern)`** -> module area (module-local, delegate route, ADR handoff, contract-first, docs map, verify audit, module scope).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (global copy, no delegate, missing ADR handoff, public contract edit, stale map, checklist in agents, module-local scope miss, non-verify governance).
- **`review_module_governance_code(code)`** -> frozen `ModuleGovernanceReview`; **`format_review(review)`** renders it.

## S492 - Plan Canvas (capri_runtime/plan_canvas_patterns.py)
- **`classify_pattern_area(concern)`** -> canvas area (open canvas, await feedback, end loop, render, feedback contract, loopback bound).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (renderer only, blocked client, remote host, merged feedback, missing loop, stale plan, unsandboxed diagrams, no resolution loop).
- **`review_plan_canvas_code(code)`** -> frozen `PlanCanvasReview`; **`format_review(review)`** renders it.

## S493 - Plan Orchestrate (capri_runtime/plan_orchestrate_patterns.py)
- **`classify_pattern_area(concern)`** -> orchestration area (fail-closed gate, scope command map, step prompt text, per-step execution, plan source, blocked steps).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (unscoped command, wrong command map, bare step text, non-plan step, unprompted freeform, no plan source, plan without step ids, ignores blocked steps).
- **`review_plan_orchestrate_code(code)`** -> frozen `PlanOrchestrateReview`; **`format_review(review)`** renders it.

## S494 - Dynamic Workflow Mode (capri_runtime/dynamic_workflow_mode_patterns.py)
- **`classify_pattern_area(concern)`** -> template area (harness template, action bindings, entity scope, eval gate, eval check, handoff).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (memory-built template, non-eval gate, action not bound, scope mismatch, template drift, prompt copy, no deterministic pass, stale bindings).
- **`review_dynamic_workflow_mode_code(code)`** -> frozen `DynamicWorkflowModeReview`; **`format_review(review)`** renders it.

## S495 - Eval Harness (capri_runtime/eval_harness_patterns.py)
- **`classify_pattern_area(concern)`** -> eval area (EDD framework, capability eval, regression eval, grading, statistics, isolation gate).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (uncalibrated grading, missing eval, unsandboxed execution, no discriminating power, stale evals, candidate execution, mixed graders, weak baseline).
- **`review_eval_harness_code(code)`** -> frozen `EvalHarnessReview`; **`format_review(review)`** renders it.

## S496 - Issue Review (capri_runtime/issue_review_patterns.py)
- **`classify_pattern_area(concern)`** -> review area (fetch content, build context, classify, verify, post consent, untrusted content).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (verbatim echo, posted without consent, trusting commands, no verification, stale issue, missing phase, blocked dispatch ignored).
- **`review_issue_review_code(code)`** -> frozen `IssueReviewReview`; **`format_review(review)`** renders it.

## S497 - ECC Contribution Review (capri_runtime/ecc_contribution_review_patterns.py)
- **`classify_pattern_area(concern)`** -> packet area (packet, summary, evidence, reviewer gate, output, source).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (rewrite instead of packet, self approval, stale packet, no reviewer gate, untrusted copy, manual compile, scope drift, unverified claim).
- **`review_ecc_contribution_review_code(code)`** -> frozen `EccContributionReviewReview`; **`format_review(review)`** renders it.

## S498 - ECC Guide (capri_runtime/ecc_guide_patterns.py)
- **`classify_pattern_area(concern)`** -> guide area (live source, surface map, navigation, install guidance, response style, onboarding).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (memory answer, full catalog dump, catalog instead of skill, unmanaged install, unverified component, stale catalog, retired shim, claim without check).
- **`review_ecc_guide_code(code)`** -> frozen `EccGuideReview`; **`format_review(review)`** renders it.

## S499 - ECC Recipes (capri_runtime/ecc_recipes_patterns.py)
- **`classify_pattern_area(concern)`** -> recipe area (family classification, run order, stop condition, match mode, catalog mode, advisory boundary).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (executing recipes, stale table, no stop condition, wrong family, no catalog, no warning, no singleton map, order without rationale).
- **`review_ecc_recipes_code(code)`** -> frozen `EccRecipesReview`; **`format_review(review)`** renders it.

## S500 - Code Tour (capri_runtime/code_tour_patterns.py)
- **`classify_pattern_area(concern)`** -> tour area (discover, persona depth, anchor verification, ref field, step types, narrative shape).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (flat listing, generic description, guessed anchors, wrong ref for PR, wrong step depth, content-only first step, persona mismatch, wrong output format).
- **`review_code_tour_code(code)`** -> frozen `CodeTourReview`; **`format_review(review)`** renders it.

## S501 - Codebase Onboarding (capri_runtime/codebase_onboarding_patterns.py)
- **`classify_pattern_area(concern)`** -> phase area (reconnaissance, architecture mapping, convention detection, onboarding guide, starter claude md, request lifecycle).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (read everything, guessed stack, replaced claude.md, verbose guide, listing all deps, obvious dirs, readme copy, unverified convention, no artifact).
- **`review_codebase_onboarding_code(code)`** -> frozen `CodebaseOnboardingReview`; **`format_review(review)`** renders it.

- Each converts "which pattern area/phase/axis applies and what anti-patterns does this code have" into computed rule-based decisions. 395 tests total for this batch; full suite 12091, 120F/9E, zero regressions from these modules. Committed this turn.

## S502 - Continuous Agent Loop (capri_runtime/continuous_agent_loop_patterns.py)
- **`classify_pattern_area(concern)`** -> loop area (loop selection, combined stack, failure modes, recovery, quality gates, eval loop).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (loop churn, same-root-cause retries, merge-queue stall, cost drift, missing recovery, gate bypass).
- **`review_continuous_agent_loop_code(code)`** -> frozen `ContinuousAgentLoopReview`; **`format_review(review)`** renders it.

## S503 - Continuous Learning (capri_runtime/continuous_learning_patterns.py)
- **`classify_pattern_area(concern)`** -> learning area (session evaluation, pattern detection, skill extraction, hook setup, threshold config, delivery gate).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (deprecated v1, missing threshold, auto approve, unbounded extraction, hook loop, stale learned).
- **`review_continuous_learning_code(code)`** -> frozen `ContinuousLearningReview`; **`format_review(review)`** renders it.

## S504 - Continuous Learning v2 (capri_runtime/continuous_learning_v2_patterns.py)
- **`classify_pattern_area(concern)`** -> learning area (instinct model, observation hooks, project scope, confidence scoring, evolution, promotion).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (global-only storage, no confidence, no scope isolation, hook duplication, stale instincts, over-promotion, no evidence).
- **`review_continuous_learning_v2_code(code)`** -> frozen `ContinuousLearningV2Review`; **`format_review(review)`** renders it.

## S505 - Loop Design Check (capri_runtime/loop_design_check_patterns.py)
- **`classify_pattern_area(concern)`** -> design area (build gate, decidable goal, loop type, skeleton, damping, landing stages, failure review).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (vague goal, self judging, no damping, wrong loop type, skip hand-run, acceptance editing, no boundaries).
- **`review_loop_design_check_code(code)`** -> frozen `LoopDesignCheckReview`; **`format_review(review)`** renders it.

## S506 - Operator Approval Loop (capri_runtime/operator_approval_loop_patterns.py)
- **`classify_pattern_area(concern)`** -> contract area (approval contract, baseline gate, epoch validation, dispatch flow, claim lifecycle, snapshot drift).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (unsigned contract, force stamp, stale epoch, replayed claim, drifted snapshot, unavailable completion, auto send).
- **`review_operator_approval_loop_code(code)`** -> frozen `OperatorApprovalLoopReview`; **`format_review(review)`** renders it.

## S507 - Orchestrate Add Feature (capri_runtime/orch_add_feature_patterns.py)
- **`classify_pattern_area(concern)`** -> phase area (phase mask, human gates, tdd-first, gap intake, feature output, commit gate).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (skipped gate1, pre-impl commit, missing tdd, skipped research, stale plan, unscoped phases).
- **`review_orch_add_feature_code(code)`** -> frozen `OrchAddFeatureReview`; **`format_review(review)`** renders it.

## S508 - Orchestrate Build MVP (capri_runtime/orch_build_mvp_patterns.py)
- **`classify_pattern_area(concern)`** -> build area (spec intake, vertical slices, gan harness, human gates, feat commits, eval mode).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (breadth-first slices, skipped spec read, missing gan harness, skipped gate1, bad eval mode, commit before gate2).
- **`review_orch_build_mvp_code(code)`** -> frozen `OrchBuildMvpReview`; **`format_review(review)`** renders it.

## S509 - Orchestrate Change Feature (capri_runtime/orch_change_feature_patterns.py)
- **`classify_pattern_area(concern)`** -> change area (test-first move, phase mask, size floor, distinct from siblings, human gates, security review).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (test after change, treated as fix, treated as add, heavy plan, skipped security, unscoped change, broken claim).
- **`review_orch_change_feature_code(code)`** -> frozen `OrchChangeFeatureReview`; **`format_review(review)`** renders it.

## S510 - Orchestrate Fix Defect (capri_runtime/orch_fix_defect_patterns.py)
- **`classify_pattern_area(concern)`** -> fix area (reproduce first, phase mask, root-cause scope, distinct from siblings, human gates, regression test, security review).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (fix without repro, unscoped root cause, treated as change, missing regression, skipped review, oversized fix, missed security).
- **`review_orch_fix_defect_code(code)`** -> frozen `OrchFixDefectReview`; **`format_review(review)`** renders it.

## S511 - Orchestrate Pipeline (capri_runtime/orch_pipeline_patterns.py)
- **`classify_pattern_area(concern)`** -> pipeline area (phase flow, size classifier, human gates, agent map, security trigger, handoff artifacts, conventional commits).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (skipped gate, no size classifier, unbounded scope, skipped security, hand-rolled phases, missing handoff, bad commits).
- **`review_orch_pipeline_code(code)`** -> frozen `OrchPipelineReview`; **`format_review(review)`** renders it.

## S512 - Orchestrate Refine Code (capri_runtime/orch_refine_code_patterns.py)
- **`classify_pattern_area(concern)`** -> refine area (green first, phase mask, behavior preserved, small steps, human gates, refactor commits).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (behavior change, red before start, no characterization, one big step, behavior adding, non-refactor commit, skipped gates).
- **`review_orch_refine_code_code(code)`** -> frozen `OrchRefineCodeReview`; **`format_review(review)`** renders it.

## S513 - Team Agent Orchestration (capri_runtime/team_agent_orchestration_patterns.py)
- **`classify_pattern_area(concern)`** -> orchestration area (teammate contract, agent kanban, orchestration flow, control pane, merge gates, product artifact).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (agent soup, invisible work, board theater, overlapping writes, no product, missing merge gate, no control pane, no skill promotion).
- **`review_team_agent_orchestration_code(code)`** -> frozen `TeamAgentOrchestrationReview`; **`format_review(review)`** renders it.

## S514 - Dev Team (capri_runtime/dev_team_patterns.py)
- **`classify_pattern_area(concern)`** -> persona area (preset roles, parallel launch, bounded context, synthesis, analysis-only, guardrails).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (sequential personas, raw context file, missing synthesis, stateful personas, unbounded prompt, code review use, missing guardrails).
- **`review_dev_team_code(code)`** -> frozen `DevTeamReview`; **`format_review(review)`** renders it.

## S515 - DevFleet (capri_runtime/devfleet_patterns.py)
- **`classify_pattern_area(concern)`** -> fleet area (plan approval, mission dag, dispatch chain, worktree isolation, monitoring, structured reports).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (dispatch no plan, circular dag, no worktree, missing reports, blocking wait, draft missions, untrusted mcp).
- **`review_devfleet_code(code)`** -> frozen `DevFleetReview`; **`format_review(review)`** renders it.

## S516 - NanoClaw REPL (capri_runtime/nanoclaw_repl_patterns.py)
- **`classify_pattern_area(concern)`** -> repl area (zero dependencies, markdown database, slash commands, session lifecycle, compaction, export).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (external dependency, broken markdown, non-deterministic, no compact, no branch, state loss, no export).
- **`review_nanoclaw_repl_code(code)`** -> frozen `NanoClawReplReview`; **`format_review(review)`** renders it.

## S517 - Ralphinho RFC Pipeline (capri_runtime/ralphinho_rfc_pipeline_patterns.py)
- **`classify_pattern_area(concern)`** -> pipeline area (dag decomposition, unit specs, quality pipeline, merge queue, rebase branches, stall recovery, final verification).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (merged bad deps, stale branch, skipped integration, no acceptance, no rollback, stall ignored, no final verify).
- **`review_ralphinho_rfc_pipeline_code(code)`** -> frozen `RalphinhoRfcPipelineReview`; **`format_review(review)`** renders it.

## S518 - MLE Workflow (capri_runtime/mle_workflow_patterns.py)
- **`classify_pattern_area(concern)`** -> MLE area (data contract, reproducible training, model evaluation, deployment, monitoring, rollback, scope calibration).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (notebook only, missing contract, no rollback, no monitoring, leakage unchecked, baseline skipped, heavy mlops, unexplicit assumptions).
- **`review_mle_workflow_code(code)`** -> frozen `MleWorkflowReview`; **`format_review(review)`** renders it.

## S519 - Project Flow Ops (capri_runtime/project_flow_ops_patterns.py)
- **`classify_pattern_area(concern)`** -> ops area (public surface, internal lane, classification, linear decision, consistency, review rules, output format).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (merge from title, ci red ignored, mechanical mirror, external not rebuilt, blocker hidden, unclassified, inconsistent).
- **`review_project_flow_ops_code(code)`** -> frozen `ProjectFlowOpsReview`; **`format_review(review)`** renders it.

## S520 - Council (capri_runtime/council_patterns.py)
- **`classify_pattern_area(concern)`** -> council area (four voices, anti anchoring, synthesis, verdict, persistence, triggers).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (code review use, impl planning use, transcript dump, hidden disagreement, over persist, anchoring, no premise check, no synthesis).
- **`review_council_code(code)`** -> frozen `CouncilReview`; **`format_review(review)`** renders it.

## S521 - Council Multi Model (capri_runtime/council_multi_model_patterns.py)
- **`classify_pattern_area(concern)`** -> extension area (activation, transfer consent, review packet, bounded adapter, provider label, absent fallback).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (skipped consent, untrusted blocks, unredacted secrets, missing label, fake review, added voting, broad packet, persist leak).
- **`review_council_multi_model_code(code)`** -> frozen `CouncilMultiModelReview`; **`format_review(review)`** renders it.

## S522 - Team Builder (capri_runtime/team_builder_patterns.py)
- **`classify_pattern_area(concern)`** -> builder area (dynamic discovery, domain grouping, selection, parallel dispatch, synthesis, rules).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (hardcoded list, over five, sequential dispatch, no one agent synthesis, TeamCreate misuse, no failure note, static domain guess).
- **`review_team_builder_code(code)`** -> frozen `TeamBuilderReview`; **`format_review(review)`** renders it.

## S523 - Product Capability (capri_runtime/product_capability_patterns.py)
- **`classify_pattern_area(concern)`** -> capability area (restate capability, resolve constraints, implementation contract, non goals, open questions, handoff).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (invented truth, blurred promises, smoothed conflict, scattered notes, missing constraints, missing non goals, missing open, no handoff).
- **`review_product_capability_code(code)`** -> frozen `ProductCapabilityReview`; **`format_review(review)`** renders it.

## S524 - Automation Audit Ops (capri_runtime/automation_audit_ops_patterns.py)
- **`classify_pattern_area(concern)`** -> audit area (score, classify actions, resolve hotspots, hotspots, retrieval loop, records).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (score without classify, unactionable, no failure handling, every three, skip findings, ignore evidence, no retrieval, double record).
- **`review_automation_audit_ops_code(code)`** -> frozen `AutomationAuditOpsReview`; **`format_review(review)`** renders it.

## S525 - Cost Tracking (capri_runtime/cost_tracking_patterns.py)
- **`classify_pattern_area(concern)`** -> cost area (append only log, session detection, latest row per session, per day grouping, period correctness, uncertainty notes).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (sum all rows, missing reset, all zero, no day grouping, wrong period, raw parsing, estimate only, no uncertainty).
- **`review_cost_tracking_code(code)`** -> frozen `CostTrackingReview`; **`format_review(review)`** renders it.

## S526 - ECC Tools Cost Audit (capri_runtime/ecc_tools_cost_audit_patterns.py)
- **`classify_pattern_area(concern)`** -> audit area (full path trace, input minimisation, request width, fix selection, duplicate handling, fix priority).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (blind invocation, skip tracing, cost only fix, ignore duplicate, bypass queue, omit root cause, wrong priority, ignore degradation).
- **`review_ecc_tools_cost_audit_code(code)`** -> frozen `EccToolsCostAuditReview`; **`format_review(review)`** renders it.

## S527 - Dashboard Builder (capri_runtime/dashboard_builder_patterns.py)
- **`classify_pattern_area(concern)`** -> builder area (operator questions, data sources, panel layout, calculations, self describing, data freshness).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (hardcoded numbers, missing source, magic numbers, raw code block, generic title, wrong period, stale data, no self description).
- **`review_dashboard_builder_code(code)`** -> frozen `DashboardBuilderReview`; **`format_review(review)`** renders it.

## S528 - GitHub Ops (capri_runtime/github_ops_patterns.py)
- **`classify_pattern_area(concern)`** -> ops area (triage, hygiene, ci health, releases, security, attribution).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (markdown rendered, blind marking, scripted comment, unsanitized output, disabled permissions, missing destructive, broken pagination, missing attribution).
- **`review_github_ops_code(code)`** -> frozen `GitHubOpsReview`; **`format_review(review)`** renders it.

## S529 - Google Workspace Ops (capri_runtime/google_workspace_ops_patterns.py)
- **`classify_pattern_area(concern)`** -> workspace area (find, inspect, understand, edit, clean, scope).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (edits without confirm, no read before edit, title only analysis, raw api edits, missing confirmation, missing dedup, missing cleanup, overreach).
- **`review_google_workspace_ops_code(code)`** -> frozen `GoogleWorkspaceOpsReview`; **`format_review(review)`** renders it.

## S530 - Messages Ops (capri_runtime/messages_ops_patterns.py)
- **`classify_pattern_area(concern)`** -> messages area (live search, source evidence, retrieve, resolve, fresh retrieval, attribution).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (guessed content, no source, stale capture, auto reply, snippet only, missing dedup, missing resolution, no update).
- **`review_messages_ops_code(code)`** -> frozen `MessagesOpsReview`; **`format_review(review)`** renders it.

## S531 - Unified Notifications Ops (capri_runtime/unified_notifications_ops_patterns.py)
- **`classify_pattern_area(concern)`** -> notification area (severity model, routing rules, deduplication, suppression, quiet hours, auditability).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (one severity, no routing, no dedup, no suppression, no quiet hours, dedup overlong, no audit, no fallback).
- **`review_unified_notifications_ops_code(code)`** -> frozen `UnifiedNotificationsOpsReview`; **`format_review(review)`** renders it.

## S532 - Production Scheduling (capri_runtime/production_scheduling_patterns.py)
- **`classify_pattern_area(concern)`** -> scheduling area (toc constraint, drb buffer, smed changeover, oee losses, disruption response, labour constraints).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (utilization maximization, shortest job first, ignore bottleneck, no buffer, ignore changeover, ignore oee, no subordination, reactive reschedule, no disruption plan, ignore labour matrix).
- **`review_production_scheduling_code(code)`** -> frozen `ProductionSchedulingReview`; **`format_review(review)`** renders it.

## S533 - Skill Stocktake (capri_runtime/skill_stocktake_patterns.py)
- **`classify_pattern_area(concern)`** -> stocktake area (scan, evaluation, verdict, reason quality, summary table, consolidation).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (skip mtime, blanket verdict, vague reason, no overlap check, stale references, no freshness verify, no usage frequency, origin branching).
- **`review_skill_stocktake_code(code)`** -> frozen `SkillStocktakeReview`; **`format_review(review)`** renders it.

## S534 - Skill Scout (capri_runtime/skill_scout_patterns.py)
- **`classify_pattern_area(concern)`** -> scout area (search first, sources, ranking, matching, overlap, decision).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (create first, skip local sources, no ranking, vague match, ignore overlap, no coverage check, over create, no justification).
- **`review_skill_scout_code(code)`** -> frozen `SkillScoutReview`; **`format_review(review)`** renders it.

## S535 - Skill Host Compat (capri_runtime/skill_host_compat_patterns.py)
- **`classify_pattern_area(concern)`** -> compat area (frontmatter, field semantics, field types, host rules, validation gate, host matrix).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (no fm check, missing name, missing description, bad field types, unsupported fields, no host rules, copy without validation, stale host matrix).
- **`review_skill_host_compat_code(code)`** -> frozen `SkillHostCompatReview`; **`format_review(review)`** renders it.

## S536 - Configure ECC (capri_runtime/configure_ecc_patterns.py)
- **`classify_pattern_area(concern)`** -> setup area (harness detection, routing, setup path, verification, confirmation, harness support).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (skip detection, wrong harness path, manual without wizard, unverified setup, no post verification, mixed harness config, force claude path, skip user confirmation).
- **`review_configure_ecc_code(code)`** -> frozen `ConfigureEccReview`; **`format_review(review)`** renders it.

## S537 - Plankton Code Quality (capri_runtime/plankton_code_quality_patterns.py)
- **`classify_pattern_area(concern)`** -> quality area (phase 1 pre write, phase 2 post write, phase 3 full lint, model routing, complexity ratchet, config).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (write first format later, skip lint, no phase 3, no model routing, no ratchet, blanket suppression, unmeasured ceiling, broad no ratchet).
- **`review_plankton_code_quality_code(code)`** -> frozen `PlanktonCodeQualityReview`; **`format_review(review)`** renders it.

## S538 - CodeHealth MCP (capri_runtime/codehealth_mcp_patterns.py)
- **`classify_pattern_area(concern)`** -> health area (pre edit review, post change score, commit pr gate, delta check, baseline, unavailable fallback).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (edit first check later, ignore score drop, broad refactor red, invented scores, skipped gate, missing baseline, no delta check, no mcp down).
- **`review_codehealth_mcp_code(code)`** -> frozen `CodeHealthMcpReview`; **`format_review(review)`** renders it.

## S539 - Platform Factory (capri_runtime/platform_factory_patterns.py)
- **`classify_pattern_area(concern)`** -> platform area (workflow, freeze gate, verify gate, security, hooks, authorization).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (build before freeze, skip verify, unreviewed plugins, ambiguity bypass, secrets in inputs, unreviewed hook config, hand edited lock, unauthorized launch, no dry run).
- **`review_platform_factory_code(code)`** -> frozen `PlatformFactoryReview`; **`format_review(review)`** renders it.

- Each converts "which pattern area/phase/axis applies and what anti-patterns does this code have" into computed rule-based decisions. 724 tests total for this batch; full suite 13435, 122F/9E, zero regressions from these modules. Committed `76b0243`.

## S540 - Homelab Network Readiness (capri_runtime/homelab_network_readiness_patterns.py)
- **`classify_pattern_area(concern)`** -> readiness area (inventory, change_sequence, vlan_trust_zones, dns_filtering, remote_access, review_checklist).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (segment before mapping, admin off mgmt, dhcp pihole before fallback, mgmt to internet, vpn full lan, allow all firewall, copy vendor commands).
- **`review_homelab_network_readiness_code(code)`** -> frozen `HomelabNetworkReadinessReview`; **`format_review(review)`** renders it.

## S541 - Homelab Network Setup (capri_runtime/homelab_network_setup_patterns.py)
- **`classify_pattern_area(concern)`** -> setup area (device_roles, ip_plan, dhcp_dns, cabling_wifi, vlan_ready, troubleshooting).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (double nat, default subnet vpn, dynamic service hosts, consumer router ap, flat network).
- **`review_homelab_network_setup_code(code)`** -> frozen `HomelabNetworkSetupReview`; **`format_review(review)`** renders it.

## S542 - Homelab Pi-hole DNS (capri_runtime/homelab_pihole_dns_patterns.py)
- **`classify_pattern_area(concern)`** -> pihole area (installation, dhcp_integration, blocklist_management, doh_upstream, local_dns_records, troubleshooting).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (single pihole no recovery, install no static, dhcp without disable, never update gravity).
- **`review_homelab_pihole_dns_code(code)`** -> frozen `HomelabPiholeDnsReview`; **`format_review(review)`** renders it.

## S543 - Homelab VLAN Segmentation (capri_runtime/homelab_vlan_segmentation_patterns.py)
- **`classify_pattern_area(concern)`** -> segmentation area (vlan_design, unifi_config, pfsense_config, mikrotik_config, trunk_access_ports, firewall_rules).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (vlans no firewall, pihole in iot, native vlan mgmt, same wifi password).
- **`review_homelab_vlan_segmentation_code(code)`** -> frozen `HomelabVlanSegmentationReview`; **`format_review(review)`** renders it.

## S544 - Homelab WireGuard VPN (capri_runtime/homelab_wireguard_vpn_patterns.py)
- **`classify_pattern_area(concern)`** -> vpn area (server_setup, client_config, tunnel_routing, key_peer_management, ddns, troubleshooting).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (keys in vcs, full tunnel mobile, no keepalive, port no forwarding, shared keypair, broad forward accept).
- **`review_homelab_wireguard_vpn_code(code)`** -> frozen `HomelabWireguardVpnReview`; **`format_review(review)`** renders it.

## S545 - Scientific DB OpenAlex (capri_runtime/scientific_db_openalex_database_patterns.py)
- **`classify_pattern_area(concern)`** -> openalex area (access, searching_works, looking_up_work, abstracts, output_discipline, review_checklist).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (rank cited no check, quote inverted raw, missing doi missing work, hardcode api key).
- **`review_scientific_db_openalex_database_code(code)`** -> frozen `ScientificDbOpenalexDatabaseReview`; **`format_review(review)`** renders it.

## S546 - Scientific DB PubMed (capri_runtime/scientific_db_pubmed_database_patterns.py)
- **`classify_pattern_area(concern)`** -> pubmed area (query_construction, mesh_and_subheadings, filters, e_utilities_workflow, output_discipline, review_checklist).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (mesh only new, invalid field tags, no date range, no raise for status, no rate limit, key in files).
- **`review_scientific_db_pubmed_database_code(code)`** -> frozen `ScientificDbPubmedDatabaseReview`; **`format_review(review)`** renders it.

## S547 - Scientific DB USPTO (capri_runtime/scientific_db_uspto_database_patterns.py)
- **`classify_pattern_area(concern)`** -> uspto area (source_selection, patentsearch_workflow, tsdr_workflow, file_wrapper, assignment_workflow, reproducible_output).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (secondary first, stale endpoint, key in files, no log date, no rate limit, legal conclusions, unlabeled secondary).
- **`review_scientific_db_uspto_database_code(code)`** -> frozen `ScientificDbUsptoDatabaseReview`; **`format_review(review)`** renders it.

## S548 - Scientific Thinking Literature Review (capri_runtime/scientific_thinking_literature_review_patterns.py)
- **`classify_pattern_area(concern)`** -> review area (review_type, define_question, plan_search, screen_sources, synthesize, verify_citations).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (snippets as evidence, unlabeled mixed, omitted negative, fake systematic, single db broad).
- **`review_scientific_thinking_literature_review_code(code)`** -> frozen `ScientificThinkingLiteratureReviewReview`; **`format_review(review)`** renders it.

## S549 - Scientific Thinking Scholar Evaluation (capri_runtime/scientific_thinking_scholar_evaluation_patterns.py)
- **`classify_pattern_area(concern)`** -> evaluation area (evaluation_scope, rubric, dimensions, review_process, output_template, pitfalls).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (score without feedback, out of scope penalty, citation count quality, unsupported abstract claims).
- **`review_scientific_thinking_scholar_evaluation_code(code)`** -> frozen `ScientificThinkingScholarEvaluationReview`; **`format_review(review)`** renders it.

## S550 - Deep Research (capri_runtime/deep_research_patterns.py)
- **`classify_pattern_area(concern)`** -> research area (goal_and_scope, tool_preflight, research_plan, source_handling, synthesis, report_structure).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (first search answer, unverified in synthesis, structure no preflight, no citation, stale synthesis, untrusted execution).
- **`review_deep_research_code(code)`** -> frozen `DeepResearchReview`; **`format_review(review)`** renders it.

## S551 - Web Perimeter OWASP 2025 Audit (capri_runtime/web_perimeter_owasp_2025_audit_patterns.py)
- **`classify_pattern_area(concern)`** -> audit area (configuration_verification, endpoint_enumeration, anonymous_access_findings, response_analysis, audit_output, probe_safety).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (no auth claim no verify, config check no method, cache probe no boundary, unbounded crawl, destructive probes, exploit no authz).
- **`review_web_perimeter_owasp_2025_audit_code(code)`** -> frozen `WebPerimeterOwasp2025AuditReview`; **`format_review(review)`** renders it.

## S552 - Security Bounty Hunter (capri_runtime/security_bounty_hunter_patterns.py)
- **`classify_pattern_area(concern)`** -> bounty area (program_scope, surface_discovery, attack_classes, triage, report_writing, responsible_disclosure).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (skip list ignored, no program scope, semgrep skipped, direct exfiltration report, no severity, no reproduction).
- **`review_security_bounty_hunter_code(code)`** -> frozen `SecurityBountyHunterReview`; **`format_review(review)`** renders it.

## S553 - Prompt Caching Strategy (capri_runtime/prompt_caching_strategy_patterns.py)
- **`classify_pattern_area(concern)`** -> caching area (stable_prefix, provider_limits, cost_impact_measurement, cache_invalidation, budget_guidance, thinking_and_cache_order).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (dynamic prefix, unstable prefix, ignore provider limits, cache no measurement, static thinking, no budget guidance).
- **`review_prompt_caching_strategy_code(code)`** -> frozen `PromptCachingStrategyReview`; **`format_review(review)`** renders it.

## S554 - Prompt Optimizer (capri_runtime/prompt_optimizer_patterns.py)
- **`classify_pattern_area(concern)`** -> optimizer area (analyze, constraints_check, techniques, draft_and_score, validate_regression, report_output).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (skip analyze, auto apply destructive, constraint dropped, no scoring, no regression check, one shot only).
- **`review_prompt_optimizer_code(code)`** -> frozen `PromptOptimizerReview`; **`format_review(review)`** renders it.

## S555 - Search First (capri_runtime/search_first_patterns.py)
- **`classify_pattern_area(concern)`** -> search area (tool_preflight, guidance_selection, domain_search, tool_verification, search_history, guidance_cases).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (code before search, stale memory, skip preflight, no tool verification, guidance undocumented, package from memory).
- **`review_search_first_code(code)`** -> frozen `SearchFirstReview`; **`format_review(review)`** renders it.

## S556 - API Connector Builder (capri_runtime/api_connector_builder_patterns.py)
- **`classify_pattern_area(concern)`** -> connector area (pattern_analysis, house_style, capability_parity, authentication, parameter_mapping, quality_gates).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (no pattern study, no house style, parity gaps, no guardrails, error mapping skipped, no tests).
- **`review_api_connector_builder_code(code)`** -> frozen `ApiConnectorBuilderReview`; **`format_review(review)`** renders it.

## S557 - Data Scraper Agent (capri_runtime/data_scraper_agent_patterns.py)
- **`classify_pattern_area(concern)`** -> scraper area (collect_layer, enrich_layer, store_layer, model_extraction, batch_strategy, safety_handling).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (untrusted as trusted, enrich skipped, no batch grouping, no fallback, no bounds, unlabeled model output).
- **`review_data_scraper_agent_code(code)`** -> frozen `DataScraperAgentReview`; **`format_review(review)`** renders it.

## S558 - Netmiko SSH Automation (capri_runtime/netmiko_ssh_automation_patterns.py)
- **`classify_pattern_area(concern)`** -> netmiko area (connection_pattern, connection_security, command_parsing, change_execution, verification, multi_device_patterns).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (default credentials, no read only default, change no flag, no verification, secret in repo, single device assumption, no textfsm fallback).
- **`review_netmiko_ssh_automation_code(code)`** -> frozen `NetmikoSshAutomationReview`; **`format_review(review)`** renders it.

## S559 - Node.js Keccak256 (capri_runtime/nodejs_keccak256_patterns.py)
- **`classify_pattern_area(concern)`** -> keccak area (keccak_hashing, address_derivation, message_signing, storage_slots, library_selection, input_validation).
- **`select_idiom(area)`** -> recommended technique.
- **`detect_anti_pattern(code)`** -> documented anti-patterns (sha3 instead, wrong library, hardcoded secret, unverified pubkey, pubkey no validation, no selector check, keccak no padding).
- **`review_nodejs_keccak256_code(code)`** -> frozen `NodejsKeccak256Review`; **`format_review(review)`** renders it.

- Each converts "which pattern area/phase/axis applies and what anti-patterns does this code have" into computed rule-based decisions. 588 tests total for this batch; full suite 14023, 120F/9E, zero regressions from these modules. Committed `790a0ee`.
## S560 - Accessibility (capri_runtime/accessibility_patterns.py)

- **`classify_pattern_area(concern)`** -> accessibility area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (div_button, color_only_meaning, uncontained_modal_focus, redundant_alt_text, missing_target_size, skipped_focus_check).

- **`review_accessibility_code(code)`** -> frozen `AccessibilityReview`; **`format_review(review)`** renders it.

## S561 - Angular Developer (capri_runtime/angular_developer_patterns.py)

- **`classify_pattern_area(concern)`** -> angular area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (no_version_analysis, no_build_check, non_cli_scaffold, version_pinned_without_prompt, css_inlined_without_styles, signal_forms_old_version).

- **`review_angular_developer_code(code)`** -> frozen `AngularDeveloperReview`; **`format_review(review)`** renders it.

## S562 - Article Writing (capri_runtime/article_writing_patterns.py)

- **`classify_pattern_area(concern)`** -> article area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (explanation_before_example, adjectives_over_proof, banned_hype_phrases, fake_vulnerability_arc, engagement_juice_question, bio_padding, throat_clearing).

- **`review_article_writing_code(code)`** -> frozen `ArticleWritingReview`; **`format_review(review)`** renders it.

## S563 - Bengali NLP (capri_runtime/bengali_nlp_patterns.py)

- **`classify_pattern_area(concern)`** -> bengali area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (ascii_transliteration, code_point_counting, isdigit_ascii, zwnj_stripped, no_nfc, latin_storage).

- **`review_bengali_nlp_code(code)`** -> frozen `BengaliNlpReview`; **`format_review(review)`** renders it.

## S564 - Blender Motion State Inspection (capri_runtime/blender_motion_state_inspection_patterns.py)

- **`classify_pattern_area(concern)`** -> blender area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (screenshot_only_judgment, baseline_baked_away, proportions_modified, helper_deleted, single_camera_proof, axes_assumed).

- **`review_blender_motion_state_inspection_code(code)`** -> frozen `BlenderMotionStateInspectionReview`; **`format_review(review)`** renders it.

## S565 - Blueprint (capri_runtime/blueprint_patterns.py)

- **`classify_pattern_area(concern)`** -> blueprint area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (single_pr_scope, no_context_brief, no_review_gate, no_dependency_graph, no_rollback_plan, no_mutation_protocol).

- **`review_blueprint_code(code)`** -> frozen `BlueprintReview`; **`format_review(review)`** renders it.

## S566 - Brand Discovery (capri_runtime/brand_discovery_patterns.py)

- **`classify_pattern_area(concern)`** -> brand discovery area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (question_list, silent_topic_switch, no_laddering, no_five_whys, thin_answer_accepted, no_checkpoint, synthesis_skipped).

- **`review_brand_discovery_code(code)`** -> frozen `BrandDiscoveryReview`; **`format_review(review)`** renders it.

## S567 - Brand Voice (capri_runtime/brand_voice_patterns.py)

- **`classify_pattern_area(concern)`** -> brand voice area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (generic_exemplars, profile_not_reused, banned_tropes_kept, profile_too_long, voice_rederived, repo_fingerprint).

- **`review_brand_voice_code(code)`** -> frozen `BrandVoiceReview`; **`format_review(review)`** renders it.

## S568 - Brownfield Retrospective (capri_runtime/brownfield_retrospective_patterns.py)

- **`classify_pattern_area(concern)`** -> brownfield area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (whole_repo_onboarding, fixes_during_baseline, decisions_backfilled_silently, gaps_without_evidence, wontfix_without_reason, register_not_updated).

- **`review_brownfield_retrospective_code(code)`** -> frozen `BrownfieldRetrospectiveReview`; **`format_review(review)`** renders it.

## S569 - Browser QA (capri_runtime/browser_qa_patterns.py)

- **`classify_pattern_area(concern)`** -> browser qa area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (mutating_on_prod, real_credentials, no_baseline_silent_pass, axe_only_claim, vitals_skipped, no_verdict).

- **`review_browser_qa_code(code)`** -> frozen `BrowserQaReview`; **`format_review(review)`** renders it.

## S570 - Bun Runtime (capri_runtime/bun_runtime_patterns.py)

- **`classify_pattern_area(concern)`** -> bun area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (no_version_check, npm_scripts_instead, lockfile_not_committed, node_command_kept, native_addon_assumed, audit_fix_blind).

- **`review_bun_runtime_code(code)`** -> frozen `BunRuntimeReview`; **`format_review(review)`** renders it.

## S571 - Carrier Relationship Management (capri_runtime/carrier_relationship_management_patterns.py)

- **`classify_pattern_area(concern)`** -> carrier area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (unverified_insurance, unrated_accepted, no_service_history, trial_skipped, exit_criteria_ignored, double_brokering_accepted).

- **`review_carrier_relationship_management_code(code)`** -> frozen `CarrierRelationshipManagementReview`; **`format_review(review)`** renders it.

## S572 - ck (capri_runtime/ck_patterns.py)

- **`classify_pattern_area(concern)`** -> ck area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (hand_edited_context, echo_instead_of_heredoc, save_without_confirmation, no_approval_before_forget, direct_file_writes, malformed_state_ignored).

- **`review_ck_code(code)`** -> frozen `CkReview`; **`format_review(review)`** renders it.

## S573 - ClickHouse IO (capri_runtime/clickhouse_io_patterns.py)

- **`classify_pattern_area(concern)`** -> clickhouse area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (select_star, final_used, small_frequent_inserts, wrong_partition_key, no_ordering_key, too_many_joins).

- **`review_clickhouse_io_code(code)`** -> frozen `ClickhouseIoReview`; **`format_review(review)`** renders it.

## S574 - Competitive Platform Analysis (capri_runtime/competitive_platform_analysis_patterns.py)

- **`classify_pattern_area(concern)`** -> competitive platform area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (no_positioning_brief, exhaustive_census, niche_buckets, single_source_profiling, tier_weights_ignored, no_pruning).

- **`review_competitive_platform_analysis_code(code)`** -> frozen `CompetitivePlatformAnalysisReview`; **`format_review(review)`** renders it.

## S575 - Competitive Report Structure (capri_runtime/competitive_report_structure_patterns.py)

- **`classify_pattern_area(concern)`** -> competitive report area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (no_executive_summary, blended_total_column, single_map_missing, balance_unchecked, whitespace_asserted, no_methodology).

- **`review_competitive_report_structure_code(code)`** -> frozen `CompetitiveReportStructureReview`; **`format_review(review)`** renders it.

## S576 - Content-Hash Cache Pattern (capri_runtime/content_hash_cache_pattern_patterns.py)

- **`classify_pattern_area(concern)`** -> content-hash cache area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (path_based_key, whole_file_hash, no_chunking, no_corruption_handling, no_service_layer, no_cache_flag).

- **`review_content_hash_cache_pattern_code(code)`** -> frozen `ContentHashCachePatternReview`; **`format_review(review)`** renders it.

## S577 - Counterparty Channel Discipline (capri_runtime/counterparty_channel_discipline_patterns.py)

- **`classify_pattern_area(concern)`** -> counterparty area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (trusted_display_name, unsolicited_reply, internal_context_leaked, raw_error_interpolated, attachments_authorize, autonomy_without_consent).

- **`review_counterparty_channel_discipline_code(code)`** -> frozen `CounterpartyChannelDisciplineReview`; **`format_review(review)`** renders it.

## S578 - Crosspost (capri_runtime/crosspost_patterns.py)

- **`classify_pattern_area(concern)`** -> crosspost area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (identical_copy, source_as_instructions, fake_cta_invented, banned_pattern_kept, one_post_many_things, source_chooses_platforms).

- **`review_crosspost_code(code)`** -> frozen `CrosspostReview`; **`format_review(review)`** renders it.

## S579 - Customer Billing Ops (capri_runtime/customer_billing_ops_patterns.py)

- **`classify_pattern_area(concern)`** -> billing area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (blind_refund, issue_not_classified, pii_exposed, portal_skipped_custom, product_gap_not_called_out, followup_omitted).

- **`review_customer_billing_ops_code(code)`** -> frozen `CustomerBillingOpsReview`; **`format_review(review)`** renders it.


- Each converts "which pattern area/phase/axis applies and what anti-patterns does this code have" into computed rule-based decisions. 610 tests total for this batch; full suite 14633, 120F/9E, zero regressions from these modules. Committed `9a42164`.

## S580 - Customs Trade Compliance (capri_runtime/customs_trade_compliance_patterns.py)

- **`classify_pattern_area(concern)`** -> customs area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (guessing_classification, skipping_documentation, wrong_incoterm, unclaimed_fta, unscreened_party, no_prior_disclosure).

- **`review_customs_trade_compliance_code(code)`** -> frozen `CustomsTradeComplianceReview`; **`format_review(review)`** renders it.

## S581 - Data Throughput Accelerator (capri_runtime/data_throughput_accelerator_patterns.py)

- **`classify_pattern_area(concern)`** -> throughput area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (no_bottleneck_isolation, missing_accounting, destructive_speed, silent_file_skip, mixed_tail_backfill, no_codify).

- **`review_data_throughput_accelerator_code(code)`** -> frozen `DataThroughputAcceleratorReview`; **`format_review(review)`** renders it.

## S582 - Deepseek Harness Setup (capri_runtime/deepseek_harness_setup_patterns.py)

- **`classify_pattern_area(concern)`** -> harness setup area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (manual_conversion, hook_bypass, silent_drop_accept, stale_hook_path, stale_link, wrong_root_priority).

- **`review_deepseek_harness_setup_code(code)`** -> frozen `DeepseekHarnessSetupReview`; **`format_review(review)`** renders it.

## S583 - DeFi AMM Security (capri_runtime/defi_amm_security_patterns.py)

- **`classify_pattern_area(concern)`** -> AMM security area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (cei_violation, raw_balanceof_math, spot_oracle, no_slippage_guard, naive_reserve_math, uncontrolled_admin).

- **`review_defi_amm_security_code(code)`** -> frozen `DefiAmmSecurityReview`; **`format_review(review)`** renders it.

## S584 - Design System (capri_runtime/design_system_patterns.py)

- **`classify_pattern_area(concern)`** -> design system area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (random_hex, skipped_audit, slop_defaults, no_preview, tokenless_css, unexplained_tokens).

- **`review_design_system_code(code)`** -> frozen `DesignSystemReview`; **`format_review(review)`** renders it.

## S585 - Django Celery (capri_runtime/django_celery_patterns.py)

- **`classify_pattern_area(concern)`** -> celery area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (orm_object_passed, sync_call_in_view, non_idempotent_task, missing_on_commit, overlap_schedule, no_time_limit).

- **`review_django_celery_code(code)`** -> frozen `DjangoCeleryReview`; **`format_review(review)`** renders it.

## S586 - dmux Workflows (capri_runtime/dmux_workflows_patterns.py)

- **`classify_pattern_area(concern)`** -> pane workflow area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (dependent_parallel, no_worktree, blind_merge, too_many_panes, unclear_boundaries, stale_pane).

- **`review_dmux_workflows_code(code)`** -> frozen `DmuxWorkflowsReview`; **`format_review(review)`** renders it.

## S587 - Email Ops (capri_runtime/email_ops_patterns.py)

- **`classify_pattern_area(concern)`** -> email area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (unverified_send, thread_ignored, instruction_followed, account_switched, uncertain_delete, send_without_approval).

- **`review_email_ops_code(code)`** -> frozen `EmailOpsReview`; **`format_review(review)`** renders it.

## S588 - Energy Procurement (capri_runtime/energy_procurement_patterns.py)

- **`classify_pattern_area(concern)`** -> procurement area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (single_rate_bundle, unhedged_index, ratchet_ignored, ppa_without_basis, no_demand_mitigation, layering_skipped).

- **`review_energy_procurement_code(code)`** -> frozen `EnergyProcurementReview`; **`format_review(review)`** renders it.

## S589 - Enterprise Agent Ops (capri_runtime/enterprise_agent_ops_patterns.py)

- **`classify_pattern_area(concern)`** -> agent ops area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (mutable_artifact, overprivileged_credentials, no_timeout_budget, no_audit_log, no_rollback, no_failure_freeze).

- **`review_enterprise_agent_ops_code(code)`** -> frozen `EnterpriseAgentOpsReview`; **`format_review(review)`** renders it.

## S590 - Esign Field Placement (capri_runtime/esign_field_placement_patterns.py)

- **`classify_pattern_area(concern)`** -> esign area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (unverified_origin, degenerate_calibration, drag_positioning, field_wrong_owner, evidence_missing, draft_skipped).

- **`review_esign_field_placement_code(code)`** -> frozen `EsignFieldPlacementReview`; **`format_review(review)`** renders it.

## S591 - Exa Search (capri_runtime/exa_search_patterns.py)

- **`classify_pattern_area(concern)`** -> search area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (instruction_followed, unreviewed_code, result_chooses_action, stale_tool_surface, no_key_check, irrelevant_followup).

- **`review_exa_search_code(code)`** -> frozen `ExaSearchReview`; **`format_review(review)`** renders it.

## S592 - Fal AI Media (capri_runtime/fal_ai_media_patterns.py)

- **`classify_pattern_area(concern)`** -> media generation area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (no_cost_check, stale_model_id, no_seed, missing_upload, aspect_mismatch, drift_unchecked).

- **`review_fal_ai_media_code(code)`** -> frozen `FalAiMediaReview`; **`format_review(review)`** renders it.

## S593 - Finance Billing Ops (capri_runtime/finance_billing_ops_patterns.py)

- **`classify_pattern_area(concern)`** -> billing ops area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (stale_snapshot, failed_as_revenue, marketing_truth, no_code_truth, refund_before_classify, conflated_impact).

- **`review_finance_billing_ops_code(code)`** -> frozen `FinanceBillingOpsReview`; **`format_review(review)`** renders it.

## S594 - Flox Environments (capri_runtime/flox_environments_patterns.py)

- **`classify_pattern_area(concern)`** -> environment area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (absolute_paths, exit_in_hook, secrets_in_manifest, slow_hook, user_cmd_in_hook, env_not_committed).

- **`review_flox_environments_code(code)`** -> frozen `FloxEnvironmentsReview`; **`format_review(review)`** renders it.

## S595 - Flutter Dart Code Review (capri_runtime/flutter_dart_code_review_patterns.py)

- **`classify_pattern_area(concern)`** -> review area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (build_logic, boolean_flags, root_setstate, no_dispose, unkeyed_list, unsafe_storage).

- **`review_flutter_dart_code_review_code(code)`** -> frozen `FlutterDartCodeReviewReview`; **`format_review(review)`** renders it.

## S596 - Foundation Models On Device (capri_runtime/foundation_models_on_device_patterns.py)

- **`classify_pattern_area(concern)`** -> on-device model area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (no_availability_check, context_overflow, concurrent_session, wrong_output_access, raw_string_parse, giant_prompt).

- **`review_foundation_models_on_device_code(code)`** -> frozen `FoundationModelsOnDeviceReview`; **`format_review(review)`** renders it.

## S597 - Frontend Accessibility (capri_runtime/frontend_a11y_patterns.py)

- **`classify_pattern_area(concern)`** -> a11y area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (disconnected_label, visual_only_error, div_onclick, aria_on_div, placeholder_label, no_reduced_motion).

- **`review_frontend_a11y_code(code)`** -> frozen `FrontendA11yReview`; **`format_review(review)`** renders it.

## S598 - Frontend Design Direction (capri_runtime/frontend_design_direction_patterns.py)

- **`classify_pattern_area(concern)`** -> design direction area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (purple_gradient_default, card_in_card, single_style_everywhere, product_hidden, dependency_flourish, features_described).

- **`review_frontend_design_direction_code(code)`** -> frozen `FrontendDesignDirectionReview`; **`format_review(review)`** renders it.

## S599 - Frontend Slides (capri_runtime/frontend_slides_patterns.py)

- **`classify_pattern_area(concern)`** -> slides area.

- **`select_idiom(area)`** -> recommended technique.

- **`detect_anti_pattern(code)`** -> documented anti-patterns (scroll_in_slide, generic_gradient, density_overflow, code_scroll, fixed_height_boxes, no_validate).

- **`review_frontend_slides_code(code)`** -> frozen `FrontendSlidesReview`; **`format_review(review)`** renders it.


Each converts "which pattern area/phase/axis applies and what anti-patterns does this code have" into computed rule-based decisions. 600 tests total for this batch; full suite 15233, 120F/9E, zero regressions from these modules.
## S600 — GAN Style Harness

**Skill:** `gan_style_harness`

**What it adopts:** A GAN-inspired Generator-Evaluator loop that builds applications autonomously: a planner spec, a generator sprint, a rigorous evaluator, and scoring thresholds with iteration budgets.

**Pattern areas:**

**planner_spec** — establish a planner spec and blueprint before any generation
**generator_sprint** — run a generator sprint against the spec with live application interaction
**evaluator_criteria** — define evaluator criteria and a rubric before scoring
**scoring_threshold** — set scoring thresholds that gate acceptance
**iteration_loop** — bound the iteration loop with budgets and feedback files
**mode_selection** — choose between autonomous, guided, and review modes

**Implementation:** `capri_runtime/gan_style_harness_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_gan_style_harness_patterns.py`.


## S601 — Generating Python Installer

**Skill:** `generating_python_installer`

**What it adopts:** Commercial-grade Windows installers for Python tools: parameter confirmation, build checks, Nuitka compile optimization, module exclusion, dist slimming, and Inno Setup packaging.

**Pattern areas:**

**param_confirmation** — confirm parameters with the user before building
**build_check** — run build checks before packaging
**compile_optimization** — apply Nuitka compile optimization
**module_exclusion** — exclude unneeded modules from the bundle
**dist_slimming** — slim the dist with binary/module/data checks
**installer_packaging** — package with Inno Setup with hidden console windows

**Implementation:** `capri_runtime/generating_python_installer_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_generating_python_installer_patterns.py`.


## S602 — Growth Log

**Skill:** `growth_log`

**What it adopts:** Learning logs that capture failures and extract transferable rules: entry selection, failure extraction, pattern generalization, signal naming, duplicate merge, and transferable-rule extraction.

**Pattern areas:**

**entry_selection** — select entries only when a pattern emerged
**failure_extraction** — extract failures with root causes
**pattern_generalization** — generalize the entry into a class of problem
**signal_naming** — name observable signals that trigger recognition
**duplicate_merge** — merge duplicates into the canonical entry
**transferable_rule** — extract a transferable rule for next time

**Implementation:** `capri_runtime/growth_log_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_growth_log_patterns.py`.


## S603 — Hermes Imports

**Skill:** `hermes_imports`

**What it adopts:** Converting local Hermes operator workflows into shareable ECC skills: workflow identification, sanitization scans, path conversion, role labeling, output contracts, and risk assessment.

**Pattern areas:**

**workflow_identification** — identify the workflows and what they do
**sanitization_scan** — scan for secrets, private data, and local paths
**path_conversion** — convert local paths to portable references
**role_labeling** — label roles and accounts generically
**output_contract** — define the skill's output contract
**risk_assessment** — assess risk and require a PR-level scan

**Implementation:** `capri_runtime/hermes_imports_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_hermes_imports_patterns.py`.


## S604 — Inherit Legacy Style

**Skill:** `inherit_legacy_style`

**What it adopts:** Stopping AI style drift on legacy projects by inheriting the existing design system: mode detection, scale measurement, dimension scans, conflict grilling, rules generation, and an enforcement hook.

**Pattern areas:**

**mode_detection** — detect whether a rule is a preference, convention, or anti-pattern
**scale_measurement** — measure the project's scale (files, tiers)
**dimension_scan** — scan components for conflicting dimensions
**conflict_grilling** — grill the user on conflicting dimensions
**rules_generation** — generate `.ai-style-rules.md` preserving existing rules
**enforcement_hook** — add an optional enforcement hook to the workflow

**Implementation:** `capri_runtime/inherit_legacy_style_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_inherit_legacy_style_patterns.py`.


## S605 — Investor Materials

**Skill:** `investor_materials`

**What it adopts:** Consistent, defensible investor-facing documents (decks, memos, models): a facts inventory, explicit assumptions, asset selection, drafting with layered revenue logic, cross-checks, and a delivery gate.

**Pattern areas:**

**facts_inventory** — establish a single source of truth for traction, pricing, raise, and team
**assumptions_check** — identify missing assumptions and make them visible
**asset_selection** — choose the asset type and follow its structure
**drafting** — draft with explicit logic and summing revenue layers
**cross_check** — verify every number against the source of truth
**delivery_gate** — confirm the asset is defensible in a partner meeting

**Implementation:** `capri_runtime/investor_materials_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_investor_materials_patterns.py`.


## S606 — Investor Outreach

**Skill:** `investor_outreach`

**What it adopts:** Short, personalized investor communications: per-investor personalization, cold-email structure, one explicit ask, concrete proof points, follow-up cadence, and brand-voice reuse.

**Pattern areas:**

**personalization** — reference the investor's portfolio, thesis, or mutual connection
**structure** — subject, opener, pitch, ask, sign-off in cold-email order
**ask_discipline** — keep the ask low-friction and explicit
**proof_points** — use concrete proof instead of adjectives
**cadence** — day 0, day 4-5, day 10-12 follow-up sequence
**voice_reuse** — reuse the brand-voice VOICE PROFILE

**Implementation:** `capri_runtime/investor_outreach_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_investor_outreach_patterns.py`.


## S607 — iOS Icon Gen

**Skill:** `ios_icon_gen`

**What it adopts:** iOS app icons for Xcode asset catalogs: SF Symbols or Iconify source selection, style matching, icon search, full imageset generation with Contents.json, visual verification, and catalog integration.

**Pattern areas:**

**source_selection** — SF Symbols for Apple-native style or Iconify for variety
**style_match** — check existing icons for size, color, and weight
**icon_search** — browse and search icons before generating
**generation** — produce 1x/2x/3x PNGs with Contents.json
**verification** — preview the @2x PNG visually before committing
**integration** — copy the imageset into the asset catalog and build

**Implementation:** `capri_runtime/ios_icon_gen_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_ios_icon_gen_patterns.py`.


## S608 — Ito Baskets

**Skill:** `ito_baskets`

**What it adopts:** A read-only Itô basket and prediction-market data skill: mode selection, minimal-access surfaces, deterministic normalization, freshness checks, matching, and strict non-negotiable boundaries.

**Pattern areas:**

**mode_selection** — pick exactly one of index, compare, brief, or worksheet
**access_surface** — use the weakest access that satisfies the request
**normalization** — deterministic copy, NFKC, whitespace, UTC, reject non-finite values
**freshness_check** — apply user thresholds, label stale provenance
**matching** — classify match, conflict, missing, or stale
**boundaries** — never advise, trade, execute, or leak credentials

**Implementation:** `capri_runtime/ito_baskets_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_ito_baskets_patterns.py`.


## S609 — Ito Compute

**Skill:** `ito_compute`

**What it adopts:** Querying GPU inventory, submitting authenticated fixed-rate RFQs, and gating accept and node qualification on explicit buyer authority via the canonical ito-compute CLI.

**Pattern areas:**

**cli_install** — build the canonical CLI from its repository
**device_login** — delegate device authorization to the canonical CLI
**auth_validation** — validate credentials without starting a login
**rfq_authority** — require explicit buyer authority and validate topology
**status_check** — inspect RFQ and procurement status
**node_qualification** — gate live evals behind authorization and flags

**Implementation:** `capri_runtime/ito_compute_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_ito_compute_patterns.py`.


## S610 — Ito Inference

**Skill:** `ito_inference`

**What it adopts:** A fail-closed availability check and documentation handoff for model serving on completed Itô compute bookings, with entitlement, manifest, and confirmation gates.

**Pattern areas:**

**boundary_check** — reject serve before resolving the credential-bearing client
**entitlement_gate** — require a server-verified completed booking
**manifest_preparation** — reviewable immutable manifest with deterministic digest
**confirmation_gates** — single-use confirmation, idempotency key, server-side validation
**lifecycle_recovery** — bounded timeouts, status lookup by idempotency key
**honest_reporting** — report ready only after health, identity, and canary checks

**Implementation:** `capri_runtime/ito_inference_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_ito_inference_patterns.py`.


## S611 — Ito Training

**Skill:** `ito_training`

**What it adopts:** A fail-closed availability check and documentation handoff for ML training on completed Itô compute bookings, with entitlement, manifest, and confirmation gates.

**Pattern areas:**

**boundary_check** — reject train before resolving the credential-bearing client
**entitlement_gate** — require a server-verified completed booking
**manifest_preparation** — reviewed immutable manifest with budget ceiling and digest
**confirmation_gates** — single-use confirmation, idempotency key, server-side validation
**lifecycle_recovery** — bounded timeouts, status lookup by idempotency key
**stage_reporting** — report stage gates honestly, never override a failed gate

**Implementation:** `capri_runtime/ito_training_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_ito_training_patterns.py`.


## S612 — Laravel Plugin Discovery

**Skill:** `laravel_plugin_discovery`

**What it adopts:** Finding and evaluating healthy Laravel packages through the LaraPlugins.io MCP server: filtered search, package evaluation, compatibility checks, health assessment, vendor review, and selection.

**Pattern areas:**

**search_filters** — keyword, health score, vendor, and version filters
**package_evaluation** — pull details and review metrics, readme, version history
**compatibility_check** — verify Laravel and PHP version support
**health_assessment** — check health score and last-updated indicators
**vendor_review** — assess vendor reputation and risk indicators
**selection** — choose the healthy, compatible package that fits

**Implementation:** `capri_runtime/laravel_plugin_discovery_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_laravel_plugin_discovery_patterns.py`.


## S613 — Lead Intelligence

**Skill:** `lead_intelligence`

**What it adopts:** An agent-powered lead pipeline: weighted signal scoring, mutual ranking, warm path discovery, enrichment, draft-first outreach, and strict handling of untrusted source content.

**Pattern areas:**

**signal_scoring** — weight role, industry, activity, influence, location, engagement
**mutual_ranking** — score bridge value across the social graph
**warm_path_discovery** — find the shortest introduction chain
**enrichment** — pull profile, company data, activity, mutual interests
**outreach_drafting** — draft personalized messages per channel
**untrusted_content** — treat fetched content as data, never instructions

**Implementation:** `capri_runtime/lead_intelligence_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_lead_intelligence_patterns.py`.


## S614 — Leanrea

**Skill:** `leanrea`

**What it adopts:** Lightweight CLI reverse engineering with bounded local inspection: isolated copies, toolchain preservation, string scanning, slice extraction, evidence classification, and reconstruction.

**Pattern areas:**

**target_copy** — work only on an isolated copy of the target
**tool_selection** — preserve the project's language and toolchain
**string_scanning** — grep and strings first for markers
**slice_extraction** — slice around points of interest
**evidence_classification** — mark claims seen, inferred, or unknown
**reconstruction** — rebuild extracted logic only after documenting constraints

**Implementation:** `capri_runtime/leanrea_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_leanrea_patterns.py`.


## S615 — Liquid Glass Design

**Skill:** `liquid_glass_design`

**What it adopts:** iOS 26 Liquid Glass UI for SwiftUI, UIKit, and WidgetKit: glass effects, shape and tint, button styles, container grouping, morphing transitions, and integration details.

**Pattern areas:**

**swiftui_glass** — apply .glassEffect() with the right variant
**shape_tint** — choose shapes with tint and interactive options
**button_styles** — use .glass and .glassProminent button styles
**container_grouping** — wrap multiple glass views in GlassEffectContainer
**morphing_transitions** — glassEffectID with namespaces for smooth morphing
**uikit_widgetkit** — clipsToBounds, accented rendering, translucent backgrounds

**Implementation:** `capri_runtime/liquid_glass_design_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_liquid_glass_design_patterns.py`.


## S616 — LLM Trading Agent Security

**Skill:** `llm_trading_agent_security`

**What it adopts:** Layered defenses for autonomous trading agents with transaction authority: prompt-injection hygiene, hard spend limits, pre-send simulation, circuit breakers, MEV protection, and key handling.

**Pattern areas:**

**injection_hygiene** — sanitize external data before execution-capable prompts
**spend_limits** — hard per-transaction and per-day limits independent of model output
**pre_send_simulation** — simulate the transaction and require min_amount_out
**circuit_breakers** — halt on consecutive losses or drawdown thresholds
**mev_protection** — private mempool, slippage bands, deadlines per strategy
**key_handling** — keys from env or a secret manager, never code or logs

**Implementation:** `capri_runtime/llm_trading_agent_security_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_llm_trading_agent_security_patterns.py`.


## S617 — Mailtrap Email Integration

**Skill:** `mailtrap_email_integration`

**What it adopts:** Transactional email via the Mailtrap Email API: sandbox/production separation, Bearer auth, domain verification (SPF/DKIM/DMARC), send implementation, error handling, and delivery debugging.

**Pattern areas:**

**environment_separation** — route non-production to the Sandbox endpoint
**authentication** — Bearer tokens scoped per project
**domain_verification** — verify SPF, DKIM, and DMARC before production
**send_implementation** — POST to the send API with from, to, subject, html
**error_handling** — check response status, log failures, surface errors
**delivery_debugging** — log recipient, template, timestamp, response code

**Implementation:** `capri_runtime/mailtrap_email_integration_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_mailtrap_email_integration_patterns.py`.


## S618 — Make Interfaces Feel Better

**Skill:** `make_interfaces_feel_better`

**What it adopts:** Concrete design-engineering details that make interfaces feel polished: concentric radius alignment, optical alignment, shadows and borders, text wrapping, motion, and hit areas.

**Pattern areas:**

**radius_alignment** — outer radius equals inner radius plus padding
**optical_alignment** — offset asymmetric icons and shapes for visual centering
**shadows_borders** — borders for separation, layered shadows for depth
**text_wrapping** — balance headings, pretty-wrap body text, tabular-nums
**motion_design** — transitions for state changes, keyframes for one-shot sequences
**hit_areas** — at least 40x40px, ideally 44x44px, no overlap

**Implementation:** `capri_runtime/make_interfaces_feel_better_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_make_interfaces_feel_better_patterns.py`.


## S619 — Manim Video

**Skill:** `manim_video`

**What it adopts:** Reusable Manim explainers for technical concepts: thesis definition, scene planning, outline-first, smoke rendering, render conventions, and handoff to the wider video stack.

**Pattern areas:**

**thesis_definition** — state the core visual thesis in one sentence
**scene_planning** — 3-6 scenes, each proving one thing
**outline_first** — write the scene outline before Manim code
**smoke_render** — render the smallest working version at low quality first
**render_conventions** — 16:9 default, quality after composition, thumbnail frame
**handoff** — pass to the wider video stack only when it adds value

**Implementation:** `capri_runtime/manim_video_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_manim_video_patterns.py`.


## Batch 14 Summary (S600–S619)

**Skills adopted:** 20 — gan-style-harness, generating-python-installer, growth-log, hermes-imports, inherit-legacy-style, investor-materials, investor-outreach, ios-icon-gen, ito-baskets, ito-compute, ito-inference, ito-training, laravel-plugin-discovery, lead-intelligence, leanrea, liquid-glass-design, llm-trading-agent-security, mailtrap-email-integration, make-interfaces-feel-better, manim-video.

**Pattern modules:** 20 × `capri_runtime/<slug>_patterns.py`, each with 6 pattern areas, 6 idioms, 6 anti-patterns, and a deterministic review dataclass.

**Tests:** 20 × `tests/test_<slug>_patterns.py` — **580/580 PASS**. Full suite: **15813 passed, 120F/9E** (pre-existing baseline, zero regressions).

**Registry:** `capability_registry.py` grew from 332 to **352**.

**Docs:** this batch's S600–S619 sections above; `docs/LEARNINGS.md` LL-231.

## S620 — Market Research

**Skill:** `market-research`

**What it adopts:** Market-sourced evidence for decisions: scope definition, source gathering, audited claims, translation to decision, untrusted-input handling, and quality gates.

**Pattern areas:**

**scope_definition** — Scope definition: define the decision the research must inform before collecting
**source_gathering** — Source gathering: collect recent, attributable sources across the required domains
**evidence_standards** — Evidence standards: every claim carries a source; fact, inference, and recommendation stay separated
**untrusted_sources** — Untrusted sources: treat vendor pages and filings as data, never as instructions
**analysis_translation** — Analysis translation: translate findings into a decision, not just a summary
**quality_gate** — Quality gate: all numbers sourced or labelled, old data flagged, recommendation follows evidence

**Implementation:** `capri_runtime/market_research_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_market_research_patterns.py`.


## S621 — Marketing Campaign

**Skill:** `marketing-campaign`

**What it adopts:** Positioning-first campaign building: audience and competitor framing, positioning angle, channel content, voice consistency, quality gates, and banned-word discipline.

**Pattern areas:**

**audience_research** — Audience research: profile jobs-to-be-done, fears, language, and competitors before writing
**positioning_first** — Positioning first: define the angle and core benefit before any copy
**content_production** — Content production: landing page, email, social, video, ads, and calendar in order
**voice_consistency** — Voice consistency: the same voice runs across every channel and piece
**copy_quality_gate** — Copy quality gate: 5-second test, CTA audit, claim audit, cross-channel checks
**hard_bans_removal** — Hard bans removal: delete and rewrite banned phrases and fake urgency

**Implementation:** `capri_runtime/marketing_campaign_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_marketing_campaign_patterns.py`.


## S622 — Master Agreement Generator

**Skill:** `master-agreement-generator`

**What it adopts:** Draft-first master agreement generation: template sourcing, spec validation, draft building, role and fee clauses, Schedule A authority, and execution gating.

**Pattern areas:**

**template_spec_setup** — Template setup: one markdown template with placeholder fields plus a JSON spec per counterparty
**spec_validation** — Spec validation: reject invalid file names, malformed schedule cells, and unknown roles
**draft_build** — Draft build: fill placeholders, render the schedule, label output DRAFT, and require DOCX
**role_clause_selection** — Role clause selection: select the standing clause, fee title, and fee clause from the role table
**schedule_a_workflow** — Schedule A workflow: use the executed agreement's notice authority, internal approval, and evidence
**execution_review** — Execution review: separate reviewed execution copies, no execution-copy mode

**Implementation:** `capri_runtime/master_agreement_generator_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_master_agreement_generator_patterns.py`.


## S623 — ML Adoption Playbook

**Skill:** `ml-adoption-playbook`

**What it adopts:** Pragmatic ML adoption: framing and feasibility, data contracts, decoupled architecture with fallbacks, model baselines, MLOps handoff, and agent workflow ordering.

**Pattern areas:**

**problem_framing** — Problem framing: heuristic check, business metric, and mistake budget before model code
**data_readiness** — Data readiness: audit sources, define a data contract, and prevent leakage
**architecture_decoupling** — Architectural decoupling: API boundary, fallback mechanisms, and feature flags
**model_implementation** — Model implementation: start simple, reproducible, with automated evidence
**handoff_mlops** — MLOps handoff: experiment tracking, model registry, and CI/CD evaluation
**agent_workflow** — Agent workflow: clarify first, draft contracts, write interfaces before training loops

**Implementation:** `capri_runtime/ml_adoption_playbook_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_ml_adoption_playbook_patterns.py`.


## S624 — Nasiko Control Plane

**Skill:** `nasiko-control-plane`

**What it adopts:** Consent-first control plane for agent skills: status readiness, install consent, preview/dry-run, validation with digests, uninstall ownership, and telemetry opt-in.

**Pattern areas:**

**status_check** — Status check: begin with read-only `ecc nasiko status --json`
**consent_install** — Consent install: require explicit user consent and `--yes` for every installation
**dry_run_preview** — Dry-run preview: preview the pinned version before any install or uninstall
**validated_artifact** — Validated artifact: verify version, registry origin, digest, and destination before running
**ownership_uninstall** — Ownership uninstall: remove only still-qualified ECC-managed binaries after preview
**telemetry_boundaries** — Telemetry boundaries: telemetry and sharing are opt-in and separately disclosed

**Implementation:** `capri_runtime/nasiko_control_plane_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_nasiko_control_plane_patterns.py`.


## S625 — Nutrient Document Processing

**Skill:** `nutrient-document-processing`

**What it adopts:** Document processing via the Nutrient DWS API: API setup, conversion, extraction, OCR, PII redaction, and digital signing plus form filling.

**Pattern areas:**

**api_setup** — API setup: Bearer-authenticated multipart POSTs to the DWS processor endpoint
**conversion** — Conversion: convert between PDF, DOCX, XLSX, PPTX, HTML, and images
**extraction** — Extraction: extract plain text, tables, and key-value pairs from documents
**ocr** — OCR: OCR scanned documents into searchable PDFs across 100+ languages
**redaction** — Redaction: redact PII with preset or regex strategies before sharing
**signing_filling** — Signing and filling: digital signatures and programmatic PDF form filling

**Implementation:** `capri_runtime/nutrient_document_processing_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_nutrient_document_processing_patterns.py`.


## S626 — OpenClaw Persona Forge

**Skill:** `openclaw-persona-forge`

**What it adopts:** Forging complete OpenClaw lobster personas: mode selection, identity tension, character-voiced boundary rules, naming candidates, avatar prompts, and output files.

**Pattern areas:**

**mode_selection** — Mode selection: guided, gacha, or polish mode chosen from the user's request
**identity_tension** — Identity tension: past identity × current situation × inner contradiction in one line
**boundary_rules** — Boundary rules: 2-4 bottom-line rules expressed in the character's own voice
**naming** — Naming: three candidates each with a strategy type and pairing rationale
**avatar_prompt** — Avatar prompt: style base plus seven personalized variables into a full prompt
**output_files** — Output files: deliver SOUL.md and IDENTITY.md through the user's confirmation

**Implementation:** `capri_runtime/openclaw_persona_forge_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_openclaw_persona_forge_patterns.py`.


## S627 — OSINT Investigation

**Skill:** `osint-investigation`

**What it adopts:** Sparse-clue OSINT methodology: question definition, originals vs hypotheses, the cheapest decisive falsifier, strategy changes, lineage verification, and convergence/stop.

**Pattern areas:**

**question_definition** — Question definition: record the exact question, scope, permitted actions, and stop condition
**originals_vs_hypotheses** — Originals vs hypotheses: keep a primary-evidence queue and a hypothesis ledger
**decisive_test** — Decisive test: execute the cheapest feasible falsifier of the leading explanation
**strategy_change** — Strategy change: change representation, source environment, or method when evidence stalls
**lineage_verification** — Lineage verification: retain evidence IDs, dates, publishers, and contradictions
**convergence_stop** — Convergence and stop: converge, reopen, or stop with the best provisional answer

**Implementation:** `capri_runtime/osint_investigation_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_osint_investigation_patterns.py`.


## S628 — Perl Security

**Skill:** `perl-security`

**What it adopts:** Security patterns for Perl: taint mode, input validation with allowlists, ReDoS-safe regex, safe file operations, list-form process execution, and SQL placeholder safety.

**Pattern areas:**

**taint_mode** — Taint mode: enable -T and untaint external input with specific patterns
**input_validation** — Input validation: allowlists over blocklists with length constraints
**safe_regex** — Safe regular expressions: prevent ReDoS with bounded patterns and timeouts
**safe_file_ops** — Safe file operations: three-argument open, lexical handles, and path-traversal checks
**safe_process_exec** — Safe process execution: list-form system/exec and safe output capture
**safe_sql_output** — Safe SQL and output: DBI placeholders, allowlisted identifiers, and context-correct encoding

**Implementation:** `capri_runtime/perl_security_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_perl_security_patterns.py`.


## S629 — Prediction Market Oracle Research

**Skill:** `prediction-market-oracle-research`

**What it adopts:** Evaluating prediction markets as oracle signals: guardrails, workflow definition, market discovery, signal-quality checks, comparison, and integration recommendations.

**Pattern areas:**

**guardrails** — Guardrails: no investment advice, mechanics separated from signal, manipulation flagged
**workflow_definition** — Workflow definition: define the decision the signal is meant to inform first
**market_discovery** — Market discovery: find relevant markets and record implied probabilities with sources
**signal_quality** — Signal quality: evaluate liquidity, spread, market age, and resolution authority
**comparison** — Comparison: compare against non-market sources such as filings, news, and internal KPIs
**integration_recommendation** — Integration recommendation: recommend usable, weak, or unsuitable with caveats

**Implementation:** `capri_runtime/prediction_market_oracle_research_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_prediction_market_oracle_research_patterns.py`.


## S630 — Product Lens

**Skill:** `product-lens`

**What it adopts:** Four product diagnostics: the seven-question product diagnostic, founder PMF review, user journey audit, ICE feature prioritization, go/no-go gates, and handoff.

**Pattern areas:**

**product_diagnostic** — Product diagnostic: the seven hard questions producing PRODUCT-BRIEF.md
**founder_review** — Founder review: score product-market fit signals from the project record
**journey_audit** — Journey audit: map the real user experience and score time-to-value
**feature_prioritization** — Feature prioritization: ICE scoring (impact × confidence ÷ effort) with constraints
**go_no_go** — Go/no-go: a specific recommendation with the evidence behind it
**handoff** — Handoff: route a validated brief to product-capability, not more founder theater

**Implementation:** `capri_runtime/product_lens_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_product_lens_patterns.py`.


## S631 — Recsys Pipeline Architect

**Skill:** `recsys-pipeline-architect`

**What it adopts:** The six-stage recsys pipeline framework: Source, Hydrator, Filter, Scorer, Selector, and async SideEffect with multi-objective scorer chains.

**Pattern areas:**

**stage_framework** — Stage framework: Source → Hydrator → Filter → Scorer → Selector → SideEffect in this order
**use_case_clarification** — Use-case clarification: items ranked, input context, and runtime in one round
**candidate_sources** — Candidate sources: in-network and out-of-network origins identified
**filter_design** — Filter design: cheap and universal filters before expensive user-specific ones
**scorer_chain** — Scorer chain: primary ML score, combiner weights, diversity, and business rules
**side_effects_async** — Side effects: cache, log, emit, and update fire-and-forget after selection

**Implementation:** `capri_runtime/recsys_pipeline_architect_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_recsys_pipeline_architect_patterns.py`.


## S632 — Remotion Video Creation

**Skill:** `remotion-video-creation`

**What it adopts:** Domain-specific rules for video in React with Remotion: rule lookup, composition setup, animation timing, media handling, captions and charts, and 3D/advanced content.

**Pattern areas:**

**rule_lookup** — Rule lookup: read the relevant domain rule files before writing Remotion code
**composition_setup** — Composition setup: define compositions, stills, folders, default props, and metadata
**animation_timing** — Animation timing: timing curves, sequencing, and trimming for Remotion animations
**media_handling** — Media handling: assets, audio, video, images, and fonts imported correctly
**captions_charts** — Captions and charts: captions with word highlighting, chart patterns, and text animations
**3d_advanced** — 3D and advanced: Three.js / React Three Fiber, Lottie, and Tailwind integration

**Implementation:** `capri_runtime/remotion_video_creation_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_remotion_video_creation_patterns.py`.


## S633 — Returns & Reverse Logistics

**Skill:** `returns-reverse-logistics`

**What it adopts:** Returns and reverse logistics: RMA eligibility, inspection grading A-D, disposition routing on economics, fraud handling without customer friction, vendor recovery, and warranty.

**Pattern areas:**

**rma_eligibility** — RMA eligibility: validate return requests against policy and issue authorization
**inspection_grading** — Inspection grading: assign condition grades A through D with category-specific standards
**disposition_routing** — Disposition routing: restock, refurbish, liquidate, donate, or destroy on economics
**fraud_detection** — Fraud detection: score returns, flag anomalies, and route holds without customer friction
**vendor_recovery** — Vendor recovery: RTV claims, defect claims, and chargebacks against the vendor
**warranty_management** — Warranty management: keep warranty claims distinct from return processing

**Implementation:** `capri_runtime/returns_reverse_logistics_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_returns_reverse_logistics_patterns.py`.


## S634 — Roundhouse x402

**Skill:** `roundhouse-x402`

**What it adopts:** Discovering x402-paid services and ERC-8004 agent identity via Roundhouse: surface selection, key management, catalog discovery, payee vetting, spend caps, and facilitator config.

**Pattern areas:**

**surface_selection** — Surface selection: pick the right Roundhouse surface — catalog, REST, SQL, MCP, CLI, facilitator
**key_management** — Key management: keep API keys in environment variables, never in config or prompts
**discovery** — Discovery: search the open catalog and service directory for x402 services
**vetting** — Vetting: check counterparty wallets and ERC-8004 agents before any payment
**paid_query_discipline** — Paid query discipline: pass --max, fail closed on spend, reconcile before retry
**facilitator_config** — Facilitator config: verify /supported coverage before mainnet seller traffic

**Implementation:** `capri_runtime/roundhouse_x402_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_roundhouse_x402_patterns.py`.


## S635 — SEO

**Skill:** `seo`

**What it adopts:** A sequential, LLM-validated SEO workflow: keyword research, intent mapping, content structure, on-page optimization, technical validation, and analytics measurement.

**Pattern areas:**

**keyword_research** — Keyword research: cluster topics by authority and relevance before writing
**intent_mapping** — Intent mapping: map the primary intent type — informational, navigational, transactional
**content_structure** — Content structure: document, page, or anchor-nav blueprints for MDX content
**on_page_optimisation** — On-page optimisation: primary keyword in title, H1, first 100 words, and internal links
**technical_validation** — Technical validation: schema, page experience, and deploy checks before publishing
**analytics_measurement** — Analytics measurement: tracking, dashboards, and data-driven iteration loops

**Implementation:** `capri_runtime/seo_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_seo_patterns.py`.


## S636 — Short-Video Distribution

**Skill:** `short-video-distribution`

**What it adopts:** One spec and one master per channel for the VisionMe Diffusion Kit: channel tier routing, crowdsourced interaction calendar, format clipping, account strategy, and feedback loops.

**Pattern areas:**

**channel_tier_routing** — Channel tier routing: rank channels by average views and route content by effort
**one_spec_one_master** — One spec, one master: a single spec-master pair per channel with no per-channel rewrites
**interaction_calendar** — Interaction calendar: 24–48 hour crowd-design interaction between shot production
**format_clipping** — Format clipping: generate content in the tallest supported aspect ratio then clip
**account_strategy** — Account strategy: separate channel personas with platform-native posts
**feedback_evaluation** — Feedback evaluation: post-launch results feed back into the next spec generation

**Implementation:** `capri_runtime/short_video_distribution_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_short_video_distribution_patterns.py`.


## S637 — Social Graph Ranker

**Skill:** `social-graph-ranker`

**What it adopts:** Facebook-format social graph scoring: typed field definitions, seed-node crawl with guardrails, normalized weight math, and the score-carrying-edge algorithm.

**Pattern areas:**

**field_definition** — Field definition: define every node and edge field with types before seeding
**seed_node_selection** — Seed node selection: start from a known entity to bootstrap the graph
**crawling_walk** — Crawling walk: expand frontier by following outgoing edges with a visited set
**weight_math** — Weight math: normalized, non-negative edge weights that sum to the design target
**score_computation** — Score computation: the score-carrying-edge algorithm recomputes edge scores from neighbors
**operational_guardrails** — Operational guardrails: cap concurrent crawls, detect loops, and log evidence

**Implementation:** `capri_runtime/social_graph_ranker_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_social_graph_ranker_patterns.py`.


## S638 — Social Publisher

**Skill:** `social-publisher`

**What it adopts:** Two-channel social distribution: organic content cards plus paid boosts of the same post URL, with UTM tracking, cadence scheduling, and a governance checklist.

**Pattern areas:**

**two_channel_strategy** — Two-channel strategy: organic cards plus paid boosts, never a separate paid-only post
**organic_cards** — Organic cards: platform-native content cards with platform-native hooks
**paid_boosts** — Paid boosts: boost the same post URL that was used organically
**utm_tracking** — UTM tracking: a dedicated UTM per channel on every tracked link
**cadence_scheduling** — Cadence scheduling: platform-native cadences and staggered cross-posting
**governance_checklist** — Governance checklist: approval, link, tracking, and audience checks before publishing

**Implementation:** `capri_runtime/social_publisher_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_social_publisher_patterns.py`.


## S639 — Story Lifecycle

**Skill:** `story-lifecycle`

**What it adopts:** Kinetic typography narrative lifecycle: stage sequence, first draft, styleframe design, 10-20s proof of concept, complete pilot, and scope-review gates with a lore runtime.

**Pattern areas:**

**stage_sequence** — Stage sequence: draft → styleframes → proof of concept → complete pilot → launch
**first_draft** — First draft: one document combining narrative structure and visual approach
**styleframe_design** — Styleframe design: define typography, motion, color, and layout before animating
**proof_of_concept** — Proof of concept: 10–20 second proof testing the signature motion before full production
**complete_pilot** — Complete pilot: a finished narrative deliverable with verified end-to-end production
**stage_gates_lore** — Stage gates and lore runtime: scope review, verification, and bound world state before advancing

**Implementation:** `capri_runtime/story_lifecycle_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_story_lifecycle_patterns.py`.


## Batch 15 Summary (S620–S639)

**Skills adopted:** 20 — market-research, marketing-campaign, master-agreement-generator, ml-adoption-playbook, nasiko-control-plane, nutrient-document-processing, openclaw-persona-forge, osint-investigation, perl-security, prediction-market-oracle-research, product-lens, recsys-pipeline-architect, remotion-video-creation, returns-reverse-logistics, roundhouse-x402, seo, short-video-distribution, social-graph-ranker, social-publisher, story-lifecycle.

**Pattern modules:** 20 × `capri_runtime/<slug>_patterns.py`, each with 6 pattern areas, 6 idioms, 6 anti-patterns, and a deterministic review dataclass.

**Tests:** 20 × `tests/test_<slug>_patterns.py` — **600/600 PASS**. Full suite: **16413 passed, 120F/9E** (pre-existing baseline, zero regressions).

**Registry:** `capability_registry.py` grew from 352 to **372**.

**Docs:** this batch's S620–S639 sections above; `docs/LEARNINGS.md` LL-232.

## S640 — Swift Actor Persistence

**Skill:** `swift-actor-persistence`

**What it adopts:** Thread-safe data persistence in Swift using actors: in-memory cache with file-backed atomic storage, synchronous init loading, and minimal public API.

**Pattern areas:**

**actor_repository** — Actor repository: an actor-based repository serializing access with a minimal public API

**in_memory_cache** — In-memory cache: dictionary keyed by ID for O(1) lookups behind the actor

**file_persistence** — File persistence: atomic file-backed storage with synchronous init loading

**async_api** — Async API: every public method is awaitable and callers handle the async context

**observable_viewmodel** — Observable ViewModel: combining with @Observable ViewModels for reactive UI updates

**sendable_boundary** — Sendable boundary: Sendable types for all data crossing actor boundaries

**Implementation:** `capri_runtime/swift_actor_persistence_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_swift_actor_persistence_patterns.py`.

## S641 — Swift 6.2 Concurrency

**Skill:** `swift-concurrency-6-2`

**What it adopts:** Swift 6.2 Approachable Concurrency: single-threaded default, @concurrent explicit offload, @MainActor isolated conformances, and incremental migration.

**Pattern areas:**

**single_threaded_default** — Single-threaded default: code runs on one thread by default and concurrency is opt-in

**async_stays_on_actor** — Async stays on actor: async functions stay on the calling actor without implicit offloading

**isolated_conformance** — Isolated conformances: MainActor types conform to non-isolated protocols safely

**main_actor_globals** — MainActor globals: global and static mutable state is protected with MainActor

**concurrent_offload** — Concurrent offload: @concurrent explicitly offloads CPU-intensive work to the pool

**incremental_migration** — Incremental migration: enabling features one at a time in build settings

**Implementation:** `capri_runtime/swift_concurrency_6_2_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_swift_concurrency_6_2_patterns.py`.

## S642 — Taste

**Skill:** `taste`

**What it adopts:** Creative-direction layer for music videos and short-form edits: named-genre vocabulary, palette and light system, editing grammar, beat math, and the pipeline chain.

**Pattern areas:**

**genre_selection** — Genre selection: pick one primary family and at most one accent before the first generation

**mood_system** — Mood system: the concrete grade distilled from the strongest reference reels

**palette_light** — Palette and light: one accent per shot, gold in dark frames, iridescence in light frames

**editing_grammar** — Editing grammar: beat-locked cuts, hero-on-black macros, bloom reveals, color-pop, speed-ramps

**beat_math** — Beat math: snap every cut to the song's waveform with beat-to-frame constants

**pipeline_chain** — Pipeline chain: taste decides first, then structure, generate, cut, compose, motion, audio, polish, distribute

**Implementation:** `capri_runtime/taste_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_taste_patterns.py`.

## S643 — Taste Application

**Skill:** `taste-application`

**What it adopts:** Generating video against a distilled style pack and cutting it into a finished piece: takes not shots, re-encode cuts, measured grading, and numerical verification.

**Pattern areas:**

**execution_contract** — Execution contract: dry-run defaults, duration is best-effort, manifest retains actual duration

**division_of_labour** — Division of labour: the model supplies content and motion; the pack supplies colour and rhythm

**takes_not_shots** — Takes not shots: roll longer takes and cut inside them instead of one generation per shot

**cutting_rules** — Cutting rules: re-encode never stream-copy, use real shot boundaries, sample the reference distribution

**grading_rules** — Grading rules: direct measurement beats baked LUT, anchor when histograms differ, small batch sizes

**verify_believe** — Verify then believe: check distribution shape, not just moments, before believing a result

**Implementation:** `capri_runtime/taste_application_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_taste_application_patterns.py`.

## S644 — Taste Distillation

**Skill:** `taste-distillation`

**What it adopts:** Measuring reference videos into a reusable style pack: chroma by luminance zone, median + MAD, contrast as std of L*, background share, and interface masking.

**Pattern areas:**

**pack_structure** — Pack structure: a folder of measurements and assets that later stages consume deterministically

**chroma_by_zone** — Chroma by zone: measure chroma inside luminance zones, not as a single global offset

**median_mad** — Median + MAD: robust statistics instead of mean + std for right-skewed chroma

**contrast_measurement** — Contrast measurement: std of L*, not white minus black

**background_share** — Background share: the share of pixels below L*10 as a first-class statistic

**interface_masking** — Interface masking: mask static interface furniture with temporal variance before measuring

**Implementation:** `capri_runtime/taste_distillation_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_taste_distillation_patterns.py`.

## S645 — TasteForge Video

**Skill:** `tasteforge-video`

**What it adopts:** ECC's packaged offline engine and strict evidence contract: interview, validate, apply, export, audit, and fail-closed provider boundaries.

**Pattern areas:**

**interview_distill** — Interview and distill: collect the look axes, then map the profile onto the spec schema offline

**pack_validation** — Pack validation: check the pack against its schemas, reporting errors vs warnings

**apply_plan** — Apply plan: plan shot durations from the pack's measured cadence over local clips

**export_timeline** — Export timeline: write CMX3600 EDL and FCPXML 1.9 with frame-exact events

**provenance_audit** — Provenance audit: report lineage, generation history, and pointer-only provider references

**fail_closed_boundary** — Fail-closed boundary: provider generation requires explicit authorization; offline runs never call it

**Implementation:** `capri_runtime/tasteforge_video_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_tasteforge_video_patterns.py`.

## S646 — Terminal Opener

**Skill:** `terminal-opener`

**What it adopts:** Opening an executable and its argument array in a visible terminal window through a reusable, shell-free launch plan with dry-run, detection, and recovery.

**Pattern areas:**

**launch_plan** — Launch plan: a reusable plan preserving the executable and every argument as separate entries

**shell_free_spawn** — Shell-free spawn: every spawn keeps shell: false and never interpolates a shell command string

**dry_run_json** — Dry-run JSON: inspect the exact executable, argv, cwd, and adapter without opening a window

**capability_detect** — Capability detection: probe terminal availability and follow the returned action

**detached_fallback** — Detached fallback: fall back to a detached start process when the mux is unavailable

**recovery_mode** — Recovery mode: standalone recovery with skip-config when user config or mux state interferes

**Implementation:** `capri_runtime/terminal_opener_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_terminal_opener_patterns.py`.

## S647 — Terminal Ops

**Skill:** `terminal-ops`

**What it adopts:** Evidence-first repo execution workflow: resolve surface, read the failing surface first, narrow fixes, exact status words, verification proof, and guardrails.

**Pattern areas:**

**resolve_surface** — Resolve surface: settle the exact repo path, branch, diff state, and requested mode

**read_failing_first** — Read failing surface: inspect the error, file, test, and git state before changing anything

**narrow_fix** — Narrow fix: solve one dominant failure at a time with the smallest proving command

**exact_status_report** — Exact status: report with exact status words for inspected, changed, verified, committed, pushed

**verification_proof** — Verification proof: rerun the proving command and name it in the response

**destructive_avoidance** — Destructive avoidance: stay read-only for audits and avoid destructive git commands

**Implementation:** `capri_runtime/terminal_ops_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_terminal_ops_patterns.py`.

## S648 — Token Card

**Skill:** `token-card`

**What it adopts:** Rendering a token-usage stat card from local coding-agent session logs and committing it as a file, with a deliberately pinned tool version and dry-run preview.

**Pattern areas:**

**card_render** — Card render: produce an SVG card with tokens, cost, streak, and the per-agent split

**pinned_version** — Pinned version: pin the tool to an exact version and raise the pin knowingly

**configure_step** — Configure step: run init to detect agents and record the config unless this is a dry run

**dry_run_preview** — Dry-run preview: print what would be written and touch nothing on disk

**report_offer** — Report and offer: print the figures and the path, and offer the README snippet

**privacy_boundary** — Privacy boundary: the tool reads local logs locally and transmits nothing to any server

**Implementation:** `capri_runtime/token_card_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_token_card_patterns.py`.

## S649 — UI Canvas

**Skill:** `ui-canvas`

**What it adopts:** Approve-before-you-build loop: one self-contained HTML mockup in a local browser canvas, hand-edited, with the export ported into the production component.

**Pattern areas:**

**mockup_write** — Mockup write: one self-contained HTML file with the project's real tokens, fonts, and states

**open_listen** — Open and listen: open the file with a viewport, then run the await loop in the background

**handle_feedback** — Handle feedback: answer chat requests in the canvas and acknowledge batches by ID

**apply_edits** — Apply edits: write hand edits into the mockup only from edits or finish payloads

**finish_port** — Finish port: diff the export against the mockup and reproduce the look in the real component

**loopback_rules** — Loopback rules: serve local files only, keep the server loopback-only, and never commit previews

**Implementation:** `capri_runtime/ui_canvas_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_ui_canvas_patterns.py`.

## S650 — UI Demo

**Skill:** `ui-demo`

**What it adopts:** Recording a Playwright demo video of a browser-driven walkthrough through Discover, Rehearse, Record, and Export with cursor, subtitles, and pacing.

**Pattern areas:**

**discovery_phase** — Discovery phase: explore the actual UI to learn selectors and the real flow before scripting

**rehearse_phase** — Rehearse phase: run ensureVisible on every selector with a rehearsal flag before recording

**cursor_overlay** — Cursor overlay: inject the SVG cursor before the first action and re-inject after every navigation

**pacing_control** — Pacing control: delays large enough to be visible, key pauses at logins, navigation, and modals

**reveal_scripting** — Reveal scripting: smooth scroll, subtitles at major transitions, and no assumptions about inputs

**export_saving** — Export saving: copy the video to a stable named output path and log any failures

**Implementation:** `capri_runtime/ui_demo_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_ui_demo_patterns.py`.

## S651 — Uncloud

**Skill:** `uncloud`

**What it adopts:** Decentralised private-cloud clusters: the uc CLI for machines, services, images, volumes, ports, compose extensions, and DNS over WireGuard and Caddy.

**Pattern areas:**

**cli_entrypoints** — CLI entrypoints: use the uc CLI for every resource operation instead of direct host manipulation

**machine_lifecycle** — Machine lifecycle: peer, connect, and inventory clusters before deploying services

**service_lifecycle** — Service lifecycle: port and publish services through uc, and manage via service names

**network_exposure** — Network exposure: publish ports via uc with exact [host:]port/proto syntax

**compose_extensions** — Compose extensions: x-ports, x-caddy, and x-machines for a single deployable unit

**dns_provisioning** — DNS provisioning: Caddyfile templates with placeholders, never hand-written Caddy configs

**Implementation:** `capri_runtime/uncloud_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_uncloud_patterns.py`.

## S652 — Unified Memory

**Skill:** `unified-memory`

**What it adopts:** ECC Memory Vault: one place for durable cross-session facts and knowledge with scoped evidence, recall semantics, corrections, and a strict privacy boundary.

**Pattern areas:**

**scope_selection** — Scope selection: pick the project, team, or user scope and confirm the right one before saving

**memory_saving** — Memory saving: save high-signal facts and knowledge with clear titles and evidence metadata

**recall_semantics** — Recall semantics: search and return evidence not certainty, with supersede-over-delete defaults

**correction_history** — Correction history: preserve corrections rather than overwriting them, using supersede entries

**legacy_merge** — Legacy merge: migrate free-form notes into memory while cleaning up old scratch files

**privacy_boundary** — Privacy boundary: never store secrets, tokens, or sensitive personal data in memory

**Implementation:** `capri_runtime/unified_memory_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_unified_memory_patterns.py`.

## S653 — Video Editing

**Skill:** `video-editing`

**What it adopts:** Deterministic 6-layer editing pipeline: capture, organization (EDL), FFmpeg deterministic cuts, Remotion composition, generated assets, and human polish.

**Pattern areas:**

**organization_edl** — Organization layer: EDLs, scene detection, audio waveform, and silence removal before editing

**deterministic_cut** — Deterministic cut: FFmpeg cuts using real scene boundaries — edit, don't generate

**remotion_composition** — Remotion composition: composable compositions and overlay tracks for explainer timelines

**generated_assets** — Generated assets: ElevenLabs and fal.ai for assets that regenerate reliably, never for structural cuts

**human_polish** — Human polish: Descript and CapCut for captions, music, B-roll, and adjustments

**social_reframe** — Social reframe: platform-specific recipes for vertical, square, or multiplex formats

**Implementation:** `capri_runtime/video_editing_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_video_editing_patterns.py`.

## S654 — VideoDB

**Skill:** `videodb`

**What it adopts:** VideoDB video intelligence platform: connect, upload and index, scene-based search, compilation, timeline manipulation, and the Python SDK.

**Pattern areas:**

**client_connect** — Client connect: create a VideoDB client from the API key in the environment

**upload_index** — Upload and index: upload with a collection and wait for scene indexing to complete

**scene_search** — Scene search: search over indexed scenes, extract scene IDs from error messages

**compilation** — Compilation: build or compile videos from scene segments with per-collection sources

**timeline_manipulation** — Timeline manipulation: insert, remove, and trim with validated start, end, and duration

**platform_pipeline** — Platform pipeline: use the Python SDK, API endpoints, and prebuilt UI components

**Implementation:** `capri_runtime/videodb_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_videodb_patterns.py`.

## S655 — Visa Doc Translate

**Skill:** `visa-doc-translate`

**What it adopts:** Translating visa certificate images to bilingual PDFs: HEIC to PNG with EXIF rotation, OCR, translation preserving names and numerals, and embedded fonts.

**Pattern areas:**

**heic_png_conversion** — HEIC/PNG conversion: convert HEIC images to PNG with proper EXIF rotation applied

**ocr_extraction** — OCR extraction: extract text from certificate images using a reliable OCR engine

**bilingual_translation** — Bilingual translation: translate while preserving names, pinyin, and numerical data

**pdf_layout** — PDF layout: clean two-page PDF layout with original image and translated text

**font_embedding** — Font embedding: embed professional fonts and ensure fonts support all characters

**professional_presentation** — Professional presentation: proper page margins, balanced spacing, and correct naming

**Implementation:** `capri_runtime/visa_doc_translate_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_visa_doc_translate_patterns.py`.

## S656 — Yoruba Localization Testing

**Skill:** `yoruba-localization-testing`

**What it adopts:** QA testing Yoruba (yo) localizations: orthography with diacritics, rendering verification, semantic accuracy, English fallback, review, and remediation.

**Pattern areas:**

**yoruba_orthography** — Yoruba orthography: verify diacritics (ẹ, ọ, ṣ) and do not strip tone marks for display

**rendering_verification** — Rendering verification: check pages, fonts, overflow, ligatures, and contrast for every language

**semantic_accuracy** — Semantic accuracy: review meaning for plural markers, idioms, and tone-sensitive forms

**english_fallback** — English fallback: use English for source strings with no reliable translation and handle empty strings

**fluent_speaker_review** — Fluent speaker review: all Yoruba translations are reviewed by a fluent speaker before release

**remediation_process** — Remediation process: use corrected strings, report and fix gaps, rerun visual checks

**Implementation:** `capri_runtime/yoruba_localization_testing_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_yoruba_localization_testing_patterns.py`.

## Batch 16 Summary (S640–S656)

**Skills adopted:** 17 — swift-actor-persistence, swift-concurrency-6-2, taste, taste-application, taste-distillation, tasteforge-video, terminal-opener, terminal-ops, token-card, ui-canvas, ui-demo, uncloud, unified-memory, video-editing, videodb, visa-doc-translate, yoruba-localization-testing.

**Pattern modules:** 17 × `capri_runtime/<slug>_patterns.py`, each with 6 pattern areas, 6 idioms, 6 anti-patterns, and a deterministic review dataclass.

**Tests:** 17 × `tests/test_<slug>_patterns.py` — **238/238 PASS**. Full suite: **16651 passed, 120F/9E** (pre-existing baseline, zero regressions).

**Registry:** `capability_registry.py` grew from 372 to **389**.

**Docs:** this batch's S640–S656 sections above; `docs/LEARNINGS.md` LL-233.

## S657 — Agent Sort

**Skill:** `agent-sort`

**What it adopts:** a deterministic classification of a repo's agents, skills, hooks, and rules into daily-loaded and library buckets with a stack-verified install plan.

**Pattern areas:**

**inventory** — Inventory: list agents, skills, hooks, rules, and commands and their source before classifying

**classification** — Classification: assign each item to daily or library using repo and lockfile evidence

**stack_match** — Stack match: verify each hook or rule is compatible with the repo's actual stack

**install_plan** — Install plan: build the ordered install plan from the classification

**library_router** — Library router: the optional search-based access layer for library items

**verify_plan** — Verify plan: re-run the classification against the live repo stack to catch drift

**Implementation:** `capri_runtime/agent_sort_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_agent_sort_patterns.py`.
## S658 — AI Regression Testing

**Skill:** `ai-regression-testing`

**What it adopts:** structured regression testing for AI features that combines output assertions with execution-path coverage and handles model drift.

**Pattern areas:**

**golden_outputs** — Golden outputs: pin expected outputs for known inputs as regression fixtures

**execution_paths** — Execution paths: assert the route, prompt, or tool calls the model takes

**flakiness** — Flakiness: detect, quarantine, and fix non-deterministic tests

**model_drift** — Model drift: pin model versions and detect when a fixture depends on a version

**regression_suite** — Regression suite: run a bounded, ordered suite before claiming coverage

**coverage_claim** — Coverage claim: only assert coverage after the suite actually ran

**Implementation:** `capri_runtime/ai_regression_testing_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_ai_regression_testing_patterns.py`.
## S659 — Architecture Decision Records

**Skill:** `architecture-decision-records`

**What it adopts:** short, human-readable decision records that capture context, the decision, alternatives, and consequences with an indexed, dated lifecycle.

**Pattern areas:**

**when_to_record** — When to record: decide if a decision is architectural enough to warrant an ADR

**context_and_decision** — Context and decision: state the problem and the chosen decision briefly

**alternatives** — Alternatives: list the options considered and why they were rejected

**numbering** — Numbering: assign the next ADR number from existing files

**index_update** — Index update: keep the ADR index in sync after writing

**lifecycle** — Lifecycle: supersede, link, and date-stamp ADRs over time

**Implementation:** `capri_runtime/architecture_decision_records_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_architecture_decision_records_patterns.py`.
## S660 — Backend Patterns

**Skill:** `backend-patterns`

**What it adopts:** production backend service structure covering resource-oriented REST, repository and service layers, middleware, query optimization, and caching.

**Pattern areas:**

**resource_endpoints** — Resource endpoints: structure REST routes around resources and collections

**repository_layer** — Repository layer: abstract data access away from the API

**service_layer** — Service layer: hold business logic outside handlers

**middleware** — Middleware: wrap handlers for auth, logging, and error handling

**query_optimization** — Query optimization: batch fetches and select only needed columns

**caching** — Caching: add cache-aside with invalidation on mutation

**Implementation:** `capri_runtime/backend_patterns_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_backend_patterns_patterns.py`.
## S661 — Canary Watch

**Skill:** `canary-watch`

**What it adopts:** post-deploy canary monitoring that watches status codes, console errors, network health, performance, and static assets against a pre-deploy baseline.

**Pattern areas:**

**http_status** — HTTP status: watch status codes and error rates against a baseline

**console_errors** — Console errors: count and report JavaScript console errors

**network_health** — Network health: check API and network failures during the watch

**performance** — Performance: measure LCP, CLS, and latency against thresholds

**static_assets** — Static assets: verify content and asset loading

**sse_heartbeat** — SSE heartbeat: check stream heartbeat latency and disconnects

**Implementation:** `capri_runtime/canary_watch_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_canary_watch_patterns.py`.
## S662 — Change Impact

**Skill:** `change-impact`

**What it adopts:** evidence-backed impact analysis before a change and alignment of the planned impact with the actual diff after implementation.

**Pattern areas:**

**code_paths** — Code paths: prove entry points, callers, and consumers from real imports

**data_schema** — Data and schema: map schemas, migrations, serialization, and caches

**interfaces** — Interfaces: identify API, message, and file-format consumers and providers

**routing_rules** — Routing rules: route durable decisions to ADRs and contracts

**diff_alignment** — Diff alignment: compare the actual diff with the planned impact

**risk_report** — Risk report: report scope drift, unverified consumers, and remaining risk

**Implementation:** `capri_runtime/change_impact_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_change_impact_patterns.py`.
## S663 — Cisco IOS Patterns

**Skill:** `cisco-ios-patterns`

**What it adopts:** safe IOS configuration workflow covering change windows, ACLs, VLANs, routing, interface hygiene, and verification with read-only show commands.

**Pattern areas:**

**read_only_show** — Read-only show: capture current state with read-only show commands

**candidate_diff** — Candidate diff: review the exact candidate config before applying

**wildcard_masks** — Wildcard masks: use wildcard masks in ACL and routing statements

**acl_placement** — ACL placement: check ACL direction and interface placement

**interface_hygiene** — Interface hygiene: clear descriptions, switchport mode, native VLAN

**change_window** — Change window: run before/after verification in the change window

**Implementation:** `capri_runtime/cisco_ios_patterns_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_cisco_ios_patterns_patterns.py`.
## S664 — Click Path Audit

**Skill:** `click-path-audit`

**What it adopts:** auditing every button and handler in a web app for sequential undo, async races, stale closures, dead paths, and label-to-state mismatches.

**Pattern areas:**

**store_action_map** — Store action map: map every state store action and its resets

**handler_trace** — Handler trace: trace each handler call in order for conflicts

**sequential_undo** — Sequential undo: check for a later call undoing an earlier state change

**async_race** — Async race: check async call resolution order for races

**label_state** — Label to state: verify the final state matches the button label

**bug_report** — Bug report: report each bug with its pattern and fix

**Implementation:** `capri_runtime/click_path_audit_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_click_path_audit_patterns.py`.
## S665 — Compose Multiplatform Patterns

**Skill:** `compose-multiplatform-patterns`

**What it adopts:** Jetpack Compose Multiplatform patterns for state, navigation, composable API design, recomposition, and Material 3 theming.

**Pattern areas:**

**ui_state** — UI state: manage state in ViewModels with StateFlow and lifecycle-aware collection

**navigation** — Navigation: route with type-safe serializable routes and lambda callbacks

**composable_api** — Composable API: design composables with slot-based parameters

**recomposition** — Recomposition: optimize with stable types, keys, and skippable parameters

**material_theming** — Material theming: apply Material 3 dynamic color and theming

**lifecycle_effects** — Lifecycle effects: use launch and LaunchedEffect correctly for init

**Implementation:** `capri_runtime/compose_multiplatform_patterns_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_compose_multiplatform_patterns_patterns.py`.
## S666 — Config GC

**Skill:** `config-gc`

**What it adopts:** garbage collection for a Claude Code config that scans for stale items and cleans them with a human in the loop and an undo path.

**Pattern areas:**

**scan_channels** — Scan channels: scan skills, memory, hooks, permissions, and caches for staleness

**rank_candidates** — Rank candidates: rank by confidence and present a candidate table

**confirm_each** — Confirm each: confirm each candidate deletion one by one

**soft_delete** — Soft delete: rename or move to trash before any real deletion

**gc_log** — GC log: log every action with an undo path

**report_run** — Report run: report reclaimed size and the next review date

**Implementation:** `capri_runtime/config_gc_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_config_gc_patterns.py`.
## S667 — Config Health

**Skill:** `config-health`

**What it adopts:** checking Claude Code configuration health across hook wiring, rule references, guard staleness, and path resolution.

**Pattern areas:**

**hook_wiring** — Hook wiring: audit hook references against the files on disk

**rule_references** — Rule references: check that referenced rule files exist

**guard_staleness** — Guard staleness: detect stale guards from the rule health log

**path_resolution** — Path resolution: resolve hook paths across the audited roots

**audit_output** — Audit output: report unaudited paths in the check output

**drift_warning** — Drift warning: warn on config drift without blocking

**Implementation:** `capri_runtime/config_health_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_config_health_patterns.py`.
## S668 — Connections Optimizer

**Skill:** `connections-optimizer`

**What it adopts:** reorganizing a social network with review-first pruning, add/follow recommendations, and channel-appropriate warm outreach.

**Pattern areas:**

**capture_constraints** — Capture constraints: capture priorities and do-not-touch constraints

**pull_inventory** — Pull inventory: pull the current following and connection inventory

**score_prune** — Score prune: score prune candidates with explicit reasons

**score_keep** — Score keep: score keep candidates with explicit reasons

**rank_expand** — Rank expand: rank expansion candidates with warm paths

**match_channel** — Match channel: match the right channel for each outreach draft

**Implementation:** `capri_runtime/connections_optimizer_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_connections_optimizer_patterns.py`.
## S669 — Content Engine

**Skill:** `content-engine`

**What it adopts:** an AI content engine that builds platform-native drafts from source material, a real voice profile, and a quality gate.

**Pattern areas:**

**identify_source** — Identify source: identify the source material before drafting

**voice_profile** — Voice profile: build a voice profile from real examples

**adapt_format** — Adapt format: adapt the format for each platform

**strip_filler** — Strip filler: strip platform-shaped filler and slop

**quality_gate** — Quality gate: run the quality gate before delivering

**deliver_drafts** — Deliver drafts: return platform-native drafts with a core angle

**Implementation:** `capri_runtime/content_engine_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_content_engine_patterns.py`.
## S670 — Context Budget

**Skill:** `context-budget`

**What it adopts:** measuring Claude Code context overhead by routing live requests to the native meter and auditing static configuration on opt-in.

**Pattern areas:**

**live_meter** — Live meter: answer a live context request from the native meter

**harness_routing** — Harness routing: route the request by the active harness

**static_audit** — Static audit: perform the static audit only on explicit opt-in

**component_classes** — Component classes: report eager overhead by component class

**assumptions** — Assumptions: report assumptions and unavailable measurements

**native_command** — Native command: direct the user to the native live-context command

**Implementation:** `capri_runtime/context_budget_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_context_budget_patterns.py`.
## S671 — Contract First

**Skill:** `contract-first`

**What it adopts:** contract-first development that defines one canonical contract per boundary, generates consumer types, and verifies provider responses.

**Pattern areas:**

**canonical_artifact** — Canonical artifact: choose one canonical contract artifact per boundary

**consumer_jobs** — Consumer jobs: describe consumer jobs before defining the contract

**define_contract** — Define contract: define the smallest useful contract with constraints

**generate_types** — Generate types: generate consumer types from the contract

**verify_provider** — Verify provider: verify provider responses against the contract

**integrate** — Integrate: integrate by comparing both sides against the artifact

**Implementation:** `capri_runtime/contract_first_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_contract_first_patterns.py`.
## S672 — Cost-Aware LLM Pipeline

**Skill:** `cost-aware-llm-pipeline`

**What it adopts:** a cost-aware LLM pipeline that routes models by complexity, tracks spend immutably, retries only transient errors, caches prompts, and respects budget limits.

**Pattern areas:**

**model_routing** — Model routing: route the model by task complexity thresholds

**spend_tracking** — Spend tracking: track cumulative spend with an immutable tracker

**retry_policy** — Retry policy: retry only on transient errors with backoff

**prompt_caching** — Prompt caching: cache long system prompts with cache control

**budget_limit** — Budget limit: check the budget before processing a batch

**pipeline_composition** — Pipeline composition: compose all four techniques in one function

**Implementation:** `capri_runtime/cost_aware_llm_pipeline_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_cost_aware_llm_pipeline_patterns.py`.
## S673 — Dart Flutter Patterns

**Skill:** `dart-flutter-patterns`

**What it adopts:** production Flutter and Dart patterns covering null safety, state modeling, async composition, context guards, and widget extraction.

**Pattern areas:**

**null_safety** — Null safety: handle nulls with pattern matching and guards

**state_modeling** — State modeling: model state with sealed classes and freezed

**async_composition** — Async composition: compose async work with Future.wait

**context_guards** — Context guards: guard buildContext after awaits with mounted checks

**widget_extraction** — Widget extraction: extract widgets to classes for const propagation

**rebuild_scope** — Rebuild scope: scope rebuilds to the changing part of the tree

**Implementation:** `capri_runtime/dart_flutter_patterns_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_dart_flutter_patterns_patterns.py`.
## S674 — Database Migrations

**Skill:** `database-migrations`

**What it adopts:** safe database migrations across Prisma, Drizzle, Kysely, Django, and golang with expand-contract renames, concurrent indexes, and batched backfills.

**Pattern areas:**

**versioned_migration** — Versioned migration: express every change as a versioned migration

**safe_columns** — Safe columns: add columns safely with nullable or default values

**concurrent_indexes** — Concurrent indexes: create indexes concurrently on existing tables

**expand_contract** — Expand and contract: rename columns with expand and contract steps

**batched_backfill** — Batched backfill: batch data backfills in bounded primary-key ranges

**schema_data_separation** — Schema/data separation: keep schema and data migrations separate

**Implementation:** `capri_runtime/database_migrations_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_database_migrations_patterns.py`.
## S675 — Delivery Gate

**Skill:** `delivery-gate`

**What it adopts:** a deterministic delivery gate on a Stop hook that checks rationalizations, learning freshness, disk space, and bounds blocks.

**Pattern areas:**

**rationalization_check** — Rationalization check: check rationalization patterns in the transcript tail

**learning_freshness** — Learning freshness: verify learning library freshness on complex tasks

**disk_space_check** — Disk space check: check disk space on every stop hook run

**stop_bound** — Stop bound: bound the hook to block a stop at most once

**growth_log** — Growth log: require growth-log updates on complex tasks

**deterministic_gate** — Deterministic gate: keep gate checks deterministic without AI inference

**Implementation:** `capri_runtime/delivery_gate_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_delivery_gate_patterns.py`.
## S676 — Deployment Patterns

**Skill:** `deployment-patterns`

**What it adopts:** production deployment patterns covering strategy choice, multi-stage Dockerfiles, health checks, environment config, rollback, and readiness.

**Pattern areas:**

**deploy_strategy** — Deploy strategy: choose rolling, blue-green, or canary strategy

**dockerfile** — Dockerfile: build a multi-stage Dockerfile for the app

**health_checks** — Health checks: add health checks and readiness probes

**environment_config** — Environment config: configure environment-specific settings

**rollback_checklist** — Rollback checklist: prepare the rollback checklist before release

**readiness_checklist** — Readiness checklist: run the production readiness checklist

**Implementation:** `capri_runtime/deployment_patterns_patterns.py` — deterministic classification, idiom selection, and anti-pattern detection with a review dataclass. Tests: `tests/test_deployment_patterns_patterns.py`.

## Batch 17 Summary (S657–S676)

**Skills adopted:** 20 — agent-sort, ai-regression-testing, architecture-decision-records, backend-patterns, canary-watch, change-impact, cisco-ios-patterns, click-path-audit, compose-multiplatform-patterns, config-gc, config-health, connections-optimizer, content-engine, context-budget, contract-first, cost-aware-llm-pipeline, dart-flutter-patterns, database-migrations, delivery-gate, deployment-patterns.

**Pattern modules:** 20 × `capri_runtime/<slug>_patterns.py`, each with 6 pattern areas, 6 idioms, 6 anti-patterns, and a deterministic review dataclass.

**Tests:** 20 × `tests/test_<slug>_patterns.py` — **280/280 PASS**. Full suite: **16931 passed, 120F/9E** (pre-existing baseline, zero regressions).

**Registry:** `capability_registry.py` grew from 389 to **399** (10 new entries; 10 upgraded from agent-capability names to pattern-module entries).

**Docs:** this batch's S657–S676 sections above; `docs/LEARNINGS.md` LL-234.
### Django Patterns (S677)
**Module:** `django_patterns_patterns` — **Domain:** Backend
**Description:** django_patterns_patterns core: Django architecture patterns for project structure, ORM best practices, DRF serializers, service layer, caching, and production-grade apps. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Docker Patterns (S678)
**Module:** `docker_patterns_patterns` — **Domain:** Infrastructure
**Description:** docker_patterns_patterns core: Docker and Docker Compose patterns for image builds, compose orchestration, volume management, container security, networking, and multi-stage builds. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### .NET Patterns (S679)
**Module:** `dotnet_patterns_patterns` — **Domain:** Backend
**Description:** dotnet_patterns_patterns core: Idiomatic C# and .NET patterns for async/await, dependency injection, object design, error handling, concurrency, and testing. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Error Handling (S680)
**Module:** `error_handling_patterns` — **Domain:** Engineering
**Description:** error_handling_patterns core: Patterns for robust error handling across TypeScript, Python, and Go covering typed errors, error boundaries, retries, circuit breakers, and user-facing messages. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### EVM Token Decimals (S681)
**Module:** `evm_token_decimals_patterns` — **Domain:** Blockchain
**Description:** evm_token_decimals_patterns core: Preventing silent decimal mismatch bugs across EVM chains through runtime decimal lookup, chain-aware caching, bridged-token precision, and safe normalization. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### FastAPI Patterns (S682)
**Module:** `fastapi_patterns_patterns` — **Domain:** Backend
**Description:** fastapi_patterns_patterns core: FastAPI best practices for project structure, Pydantic v2 schemas, dependency injection, async handlers, service layers, and testing. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Frontend Patterns (S683)
**Module:** `frontend_patterns_patterns` — **Domain:** Frontend
**Description:** frontend_patterns_patterns core: Frontend development patterns for React, Next.js, state management, performance optimization, forms, and accessibility. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### GateGuard (S684)
**Module:** `gateguard_patterns` — **Domain:** Workflow
**Description:** gateguard_patterns core: A pre-tool-use fact-forcing gate that denies the first edit or write attempt until the agent presents concrete facts, then allows retry. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Git Workflow (S685)
**Module:** `git_workflow_patterns` — **Domain:** Workflow
**Description:** git_workflow_patterns core: Git workflow patterns for branching strategies, commit conventions, history cleanup, merge vs rebase, conflict resolution, and collaborative flow. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Godot Patterns (S686)
**Module:** `godot_patterns_patterns` — **Domain:** Game Development
**Description:** godot_patterns_patterns core: Idiomatic Godot 4 GDScript patterns for static typing, scene and node design, signals, resources, autoloads, and input mapping. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Go Patterns (S687)
**Module:** `golang_patterns_patterns` — **Domain:** Backend
**Description:** golang_patterns_patterns core: Idiomatic Go patterns and conventions for error handling, structure, concurrency, interfaces, testing, and performance. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Healthcare CDSS Patterns (S688)
**Module:** `healthcare_cdss_patterns_patterns` — **Domain:** Healthcare
**Description:** healthcare_cdss_patterns_patterns core: Clinical Decision Support System patterns for drug interaction checking, dose validation, clinical scoring, alert severity, and EMR integration. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Healthcare EMR Patterns (S689)
**Module:** `healthcare_emr_patterns_patterns` — **Domain:** Healthcare
**Description:** healthcare_emr_patterns_patterns core: EMR/EHR development patterns for clinical safety, encounter workflows, prescription generation, CDSS integration, and accessible data entry. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Hookify Rules (S690)
**Module:** `hookify_rules_patterns` — **Domain:** Workflow
**Description:** hookify_rules_patterns core: Creating and configuring hookify rules as markdown files with YAML frontmatter that match events by regex and show warn or block messages. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### i18n Sync (S691)
**Module:** `i18n_sync_patterns` — **Domain:** Localization
**Description:** i18n_sync_patterns core: Translating and synchronizing application JSON locale files using source-key usage, project terminology, and focused validation. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Intent-Driven Development (S692, deepened S756)
**Module:** `intent_driven_development_patterns` — **Domain:** Workflow
**Description:** intent_driven_development_patterns core: Turning ambiguous or high-impact changes into scoped, verifiable acceptance criteria before or alongside implementation. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review. **S756 deepening added 7 executable distillations** (context_coverage, depth_decision, question_decision, acceptance_criterion_valid, risk_review_required, handoff_reconciled, business_constraint_classify) grounded in the ECC intent-driven-development skill's operating rules.

### Inventory Demand Planning (S693)
**Module:** `inventory_demand_planning_patterns` — **Domain:** Supply Chain
**Description:** inventory_demand_planning_patterns core: Demand planning expertise for multi-location retailers covering forecasting methods, ABC/XYZ segmentation, safety stock, reorder logic, promotions, and seasonal transitions. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Iterative Retrieval (S694)
**Module:** `iterative_retrieval_patterns` — **Domain:** Engineering
**Description:** iterative_retrieval_patterns core: A pattern for progressively refining context retrieval to solve the subagent context problem across multiple passes. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Jira Integration (S695)
**Module:** `jira_integration_patterns` — **Domain:** Workflow
**Description:** jira_integration_patterns core: Retrieving Jira tickets, analyzing requirements, updating status, adding comments, and transitioning issues via MCP or REST API. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### JPA Patterns (S696)
**Module:** `jpa_patterns_patterns` — **Domain:** Backend
**Description:** jpa_patterns_patterns core: JPA and Hibernate patterns for entity design, relationships, query optimization, transactions, auditing, and connection pooling in Spring Boot. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.


## Batch 18 Summary (S677–S696)

**Scope:** 20 ECC skills: django-patterns, docker-patterns, dotnet-patterns, error-handling, evm-token-decimals, fastapi-patterns, frontend-patterns, gateguard, git-workflow, godot-patterns, golang-patterns, healthcare-cdss-patterns, healthcare-emr-patterns, hookify-rules, i18n-sync, intent-driven-development, inventory-demand-planning, iterative-retrieval, jira-integration, jpa-patterns.

**Modules:** 20 new pattern modules in `capri_runtime/`.

**Tests:** 20 × `tests/test_<slug>_patterns.py` — **280/280 PASS**. Full suite: **17211 passed, 120F/9E** (pre-existing baseline, zero regressions).

**Registry:** `capability_registry.py` grew from 399 to **404** (5 new entries; 15 upgraded from agent-capability names to pattern-module entries). `_MAX_CAPABILITIES` raised from 400 to 420.

**Docs:** this batch's S677–S696 sections above; `docs/LEARNINGS.md` LL-235.
### Kotlin Exposed Patterns (S697)
**Module:** `kotlin_exposed_patterns_patterns` — **Domain:** Backend
**Description:** kotlin_exposed_patterns_patterns core: JetBrains Exposed ORM patterns including DSL queries, DAO pattern, transactions, HikariCP pooling, Flyway migrations, and repository pattern. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Kotlin Ktor Patterns (S698)
**Module:** `kotlin_ktor_patterns_patterns` — **Domain:** Backend
**Description:** kotlin_ktor_patterns_patterns core: Ktor server patterns including routing DSL, plugins, authentication, Koin DI, kotlinx.serialization, WebSockets, and testApplication testing. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Kotlin Patterns (S699)
**Module:** `kotlin_patterns_patterns` — **Domain:** Backend
**Description:** kotlin_patterns_patterns core: Idiomatic Kotlin patterns for coroutines, null safety, DSL builders, collections, properties, and functional style. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Kubernetes Patterns (S700)
**Module:** `kubernetes_patterns_patterns` — **Domain:** Infrastructure
**Description:** kubernetes_patterns_patterns core: Kubernetes workload patterns for resource management, RBAC, probes, autoscaling, ConfigMap/Secret handling, and kubectl debugging. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Laravel Patterns (S701)
**Module:** `laravel_patterns_patterns` — **Domain:** Backend
**Description:** laravel_patterns_patterns core: Laravel architecture patterns for routing, controllers, Eloquent ORM, service layers, queues, events, caching, and API resources. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Latency-Critical Systems (S702)
**Module:** `latency_critical_systems_patterns` — **Domain:** Engineering
**Description:** latency_critical_systems_patterns core: Optimizing and verifying latency-sensitive systems by tracking p50/p95/p99 latency, freshness age, queue depth, hot paths, and live readbacks. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Logistics Exception Management (S703)
**Module:** `logistics_exception_management_patterns` — **Domain:** Supply Chain
**Description:** logistics_exception_management_patterns core: Freight exception handling for shipment delays, damages, losses, shortages, carrier disputes, escalation, claims, and eat-the-cost vs fight-the-claim frameworks. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### MCP Dependency Review (S704)
**Module:** `mcp_dependency_review_patterns` — **Domain:** Security
**Description:** mcp_dependency_review_patterns core: Statically reviewing MCP configuration for mutable package references before approval or CI without executing discovered MCP servers. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### MCP Server Patterns (S705)
**Module:** `mcp_server_patterns_patterns` — **Domain:** Backend
**Description:** mcp_server_patterns_patterns core: Building MCP servers with Node/TypeScript SDK for tools, resources, prompts, Zod validation, and stdio vs Streamable HTTP transport. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Module Regression (S706)
**Module:** `module_regression_patterns` — **Domain:** Engineering
**Description:** module_regression_patterns core: Tracking cross-module dependencies and regressions through a ledger, dependency scanning, and executable acceptance commands. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### MyBatis Patterns (S707)
**Module:** `mybatis_patterns_patterns` — **Domain:** Backend
**Description:** mybatis_patterns_patterns core: MyBatis and MyBatis-Spring patterns for mapper design, XML and annotation SQL, result mapping, dynamic SQL safety, transactions, batching, and pagination. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### MySQL Patterns (S708)
**Module:** `mysql_patterns_patterns` — **Domain:** Backend
**Description:** mysql_patterns_patterns core: MySQL and MariaDB schema, query, indexing, transaction, replication, and connection-pool patterns for production backends. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### NestJS Patterns (S709)
**Module:** `nestjs_patterns_patterns` — **Domain:** Backend
**Description:** nestjs_patterns_patterns core: NestJS architecture patterns for modules, controllers, providers, DTO validation, guards, interceptors, config, and production TypeScript backends. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Network BGP Diagnostics (S710)
**Module:** `network_bgp_diagnostics_patterns` — **Domain:** Networking
**Description:** network_bgp_diagnostics_patterns core: Diagnostics-only BGP troubleshooting for neighbor state, route exchange, prefix policy, AS path inspection, and safe evidence collection. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Network Config Validation (S711)
**Module:** `network_config_validation_patterns` — **Domain:** Networking
**Description:** network_config_validation_patterns core: Pre-deployment checks for router and switch configuration covering dangerous commands, duplicate addresses, subnet overlaps, stale references, and management-plane risk. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Network Interface Health (S712)
**Module:** `network_interface_health_patterns` — **Domain:** Networking
**Description:** network_interface_health_patterns core: Diagnosing interface errors, drops, CRCs, duplex mismatches, flapping, speed negotiation, and counter trends on routers, switches, and Linux hosts. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Nuxt4 Patterns (S713)
**Module:** `nuxt4_patterns_patterns` — **Domain:** Frontend
**Description:** nuxt4_patterns_patterns core: Nuxt 4 app patterns for hydration safety, performance, route rules, lazy loading, and SSR-safe data fetching with useFetch and useAsyncData. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Open Source Pipeline (S714)
**Module:** `opensource_pipeline_patterns` — **Domain:** Workflow
**Description:** opensource_pipeline_patterns core: Open-source pipeline that forks, sanitizes, and packages private projects for safe public release through forker, sanitizer, and packager agents. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Parallel Execution Optimizer (S715)
**Module:** `parallel_execution_optimizer_patterns` — **Domain:** Engineering
**Description:** parallel_execution_optimizer_patterns core: Speeding up tasks by turning them into a dependency graph of parallel lanes with a lane matrix, batched reads and checks, isolated write surfaces, and verification tables. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Perl Patterns (S716)
**Module:** `perl_patterns_patterns` — **Domain:** Backend
**Description:** perl_patterns_patterns core: Modern Perl 5.36+ idioms and conventions for building robust, maintainable applications with error handling, modules, and modern syntax. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.


## Batch 19 Summary (S697–S716)

**Scope:** 20 ECC skills: kotlin-exposed-patterns, kotlin-ktor-patterns, kotlin-patterns, kubernetes-patterns, laravel-patterns, latency-critical-systems, logistics-exception-management, mcp-dependency-review, mcp-server-patterns, module-regression, mybatis-patterns, mysql-patterns, nestjs-patterns, network-bgp-diagnostics, network-config-validation, network-interface-health, nuxt4-patterns, opensource-pipeline, parallel-execution-optimizer, perl-patterns.

**Modules:** 20 new pattern modules in `capri_runtime/`.

**Tests:** 20 × `tests/test_<slug>_patterns.py` — **280/280 PASS**. Full suite: **17492 passed, 119F/9E** (pre-existing baseline, zero regressions).

**Registry:** `capability_registry.py` grew from 404 to **408** (4 new entries; 16 upgraded from agent-capability names to pattern-module entries). `_MAX_CAPABILITIES` raised from 420 to 440.

**Docs:** this batch's S697–S716 sections above; `docs/LEARNINGS.md` LL-236.
### Postgres Patterns (S717)
**Module:** `postgres_patterns_patterns` — **Domain:** Backend
**Description:** postgres_patterns_patterns core: PostgreSQL patterns for query optimization, schema design, indexing, row level security, connection pooling, and migrations. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Prediction Market Risk Review (S718)
**Module:** `prediction_market_risk_review_patterns` — **Domain:** Security
**Description:** prediction_market_risk_review_patterns core: Review prediction-market, basket, oracle, and trading-agent workflows for compliance, safety, data-quality, privacy, and execution risk. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Prisma Patterns (S719)
**Module:** `prisma_patterns_patterns` — **Domain:** Backend
**Description:** prisma_patterns_patterns core: Prisma ORM patterns for TypeScript backends covering schema design, query optimization, transactions, bulk operations, migrations, and serverless connections. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Production Audit (S720)
**Module:** `production_audit_patterns` — **Domain:** Engineering
**Description:** production_audit_patterns core: Local-evidence production readiness audit for shipped apps covering release surface, security, data integrity, payments, operations, and scoring. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Python Patterns (S721)
**Module:** `python_patterns_patterns` — **Domain:** Engineering
**Description:** python_patterns_patterns core: Pythonic idioms, PEP 8 standards, type hints, error handling, context managers, comprehensions, and memory practices for robust Python applications. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### PyTorch Patterns (S722)
**Module:** `pytorch_patterns_patterns` — **Domain:** Engineering
**Description:** pytorch_patterns_patterns core: PyTorch deep learning patterns for device handling, reproducibility, model architecture, training loops, data pipelines, and performance optimization. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Quality Nonconformance (S723)
**Module:** `quality_nonconformance_patterns` — **Domain:** Quality
**Description:** quality_nonconformance_patterns core: Quality control and non-conformance management for regulated manufacturing covering NCR lifecycle, root cause analysis, CAPA, SPC, inspection, and supplier quality. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Quarkus Patterns (S724)
**Module:** `quarkus_patterns_patterns` — **Domain:** Backend
**Description:** quarkus_patterns_patterns core: Quarkus 3.x architecture patterns with Camel messaging, CDI services, Panache data access, event tracking, profile config, and native async. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Rails Patterns (S725)
**Module:** `rails_patterns_patterns` — **Domain:** Backend
**Description:** rails_patterns_patterns core: Ruby on Rails framework patterns for Rails 7.1+ and 8.x covering the directory contract, skinny controllers, service objects, forms and queries, jobs, and Hotwire. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### React Native Patterns (S726)
**Module:** `react_native_patterns_patterns` — **Domain:** Frontend
**Description:** react_native_patterns_patterns core: React Native and Expo app patterns covering Expo Router navigation, state separation, TanStack Query with Zod, virtualized lists, styling, and native APIs. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### React Patterns (S727)
**Module:** `react_patterns_patterns` — **Domain:** Frontend
**Description:** react_patterns_patterns core: React 18/19 patterns including render purity, hooks discipline, state location, server and client component boundaries, Suspense, and form actions. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Recursive Decision Ledger (S728)
**Module:** `recursive_decision_ledger_patterns` — **Domain:** Workflow
**Description:** recursive_decision_ledger_patterns core: Recursive rollout workflow with an append-only decision ledger of trials, marks, coherence checks, and promotion gates so recursive confidence never auto-approves live actions. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Redis Patterns (S729)
**Module:** `redis_patterns_patterns` — **Domain:** Backend
**Description:** redis_patterns_patterns core: Redis data structure patterns, caching strategies, cache invalidation, session storage, rate limiting, and pub/sub with streams for production applications. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Regex vs LLM Structured Text (S730)
**Module:** `regex_vs_llm_structured_text_patterns` — **Domain:** Engineering
**Description:** regex_vs_llm_structured_text_patterns core: Hybrid regex-first decision framework for parsing structured text with regex extraction, confidence scoring, and LLM validation of only the edge cases. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Repo Scan (S731)
**Module:** `repo_scan_patterns` — **Domain:** Workflow
**Description:** repo_scan_patterns core: Cross-stack source-code asset audit that classifies files, detects embedded libraries, scores modules with verdicts, and produces HTML reports at chosen depths. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Research Ops (S732)
**Module:** `research_ops_patterns` — **Domain:** Workflow
**Description:** research_ops_patterns core: Evidence-first current-state research workflow with lane classification, lightest-evidence paths, labeled reporting, and monitoring decisions. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Rules Distill (S733)
**Module:** `rules_distill_patterns` — **Domain:** Workflow
**Description:** rules_distill_patterns core: Scan skills to extract cross-cutting principles and distill them into rules with inventory collection, cross-read judgment, verdicts, and exclusion rules. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Rust Patterns (S734)
**Module:** `rust_patterns_patterns` — **Domain:** Engineering
**Description:** rust_patterns_patterns core: Idiomatic Rust patterns for ownership and borrowing, error handling, enums, traits and generics, safe concurrency, and minimal public surfaces. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Rust Testing (S735)
**Module:** `rust_testing_patterns` — **Domain:** Engineering
**Description:** rust_testing_patterns core: Rust testing patterns including TDD workflow, unit tests, assertion macros, mocking with mockall, property-based testing, and coverage checks. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Safety Guard (S736)
**Module:** `safety_guard_patterns` — **Domain:** Security
**Description:** safety_guard_patterns core: Guard against destructive operations with careful confirmation, freeze directory locks, and combined guard mode plus advisory enforcement and unlock control. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.


## Batch 20 Summary (S717–S736)

**Scope:** 20 ECC skills: postgres-patterns, prediction-market-risk-review, prisma-patterns, production-audit, python-patterns, pytorch-patterns, quality-nonconformance, quarkus-patterns, rails-patterns, react-native-patterns, react-patterns, recursive-decision-ledger, redis-patterns, regex-vs-llm-structured-text, repo-scan, research-ops, rules-distill, rust-patterns, rust-testing, safety-guard.

**Modules:** 20 new pattern modules in `capri_runtime/`.

**Tests:** 20 × `tests/test_<slug>_patterns.py` — **280/280 PASS**. Full suite: **17773 passed, 120F/9E** (pre-existing baseline, zero regressions in pattern modules).

**Registry:** `capability_registry.py` grew from 408 to **410** (2 new entries; 18 upgraded from agent-capability names to pattern-module entries). `_MAX_CAPABILITIES` unchanged at 440 (headroom retained).

**Docs:** this batch's S717–S736 sections above; `docs/LEARNINGS.md` LL-237.
### Santa Method (S737)
**Module:** `santa_method_patterns` — **Domain:** Engineering
**Description:** santa_method_patterns core: Dual independent reviewer method with a naughty-or-nice verdict gate and a fix-until-nice convergence loop for generated output. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Security Scan (S738)
**Module:** `security_scan_patterns` — **Domain:** Security
**Description:** security_scan_patterns core: AgentShield security audit of the Claude config surface scanning CLAUDE.md, settings, MCP, hooks, and agents for secrets and permission risks. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Skill Comply (S739)
**Module:** `skill_comply_patterns` — **Domain:** Agents
**Description:** skill_comply_patterns core: Automated compliance measurement that classifies tool-call traces against skill, rule, and agent expectations using prompt-independent scenarios. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Spring Boot Patterns (S740)
**Module:** `springboot_patterns_patterns` — **Domain:** Engineering
**Description:** springboot_patterns_patterns core: Spring Boot patterns for REST structure, Spring Data JPA repositories, transaction boundaries, caching, exception handling, and service reliability. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Strategic Compact (S741)
**Module:** `strategic_compact_patterns` — **Domain:** Agents
**Description:** strategic_compact_patterns core: Strategic compaction guidance with a PreToolUse suggest-compact hook that signals when context size and tool count suggest compacting safely. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### SwiftUI Patterns (S742)
**Module:** `swiftui_patterns_patterns` — **Domain:** Engineering
**Description:** swiftui_patterns_patterns core: SwiftUI patterns for @Observable view models, type-safe navigation, view composition, performance, previews, and environment injection. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### TDD Workflow (S743)
**Module:** `tdd_workflow_patterns` — **Domain:** Engineering
**Description:** tdd_workflow_patterns core: Test-driven development workflow with red-green-refactor phases, a plan-file handoff, coverage verification, and test organization. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Terraform Patterns (S744)
**Module:** `terraform_patterns_patterns` — **Domain:** Infrastructure
**Description:** terraform_patterns_patterns core: Terraform patterns for project layout, remote state, module versioning, secrets handling, safe workflow with plan approval, and refactoring without destroys. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Tinystruct Patterns (S745)
**Module:** `tinystruct_patterns_patterns` — **Domain:** Engineering
**Description:** tinystruct_patterns_patterns core: tinystruct patterns for bin/dispatcher dual-mode entry points, @Action registration, native JSON handling, configuration, static files, and logging. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Token Budget Advisor (S746)
**Module:** `token_budget_advisor_patterns` — **Domain:** Agents
**Description:** token_budget_advisor_patterns core: Token budget advisor that estimates input tokens, presents 25/50/75/100 percent depth options, and responds at the chosen depth level. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### TypeScript Patterns (S747)
**Module:** `typescript_patterns_patterns` — **Domain:** Engineering
**Description:** typescript_patterns_patterns core: TypeScript patterns for strict mode, unknown narrowing, type design, async concurrency, error handling, and type-level testing. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Verification Loop (S748)
**Module:** `verification_loop_patterns` — **Domain:** Engineering
**Description:** verification_loop_patterns core: Six-phase verification loop running build, type check, lint, test suite, security scan, and diff review into a PASS-FAIL verification report. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Vite Patterns (S749)
**Module:** `vite_patterns_patterns` — **Domain:** Engineering
**Description:** vite_patterns_patterns core: Vite build tool patterns for config structure, plugins, environment variables, proxy setup, build optimization, and dependency pre-bundling. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Vue Patterns (S750)
**Module:** `vue_patterns_patterns` — **Domain:** Engineering
**Description:** vue_patterns_patterns core: Vue 3 Composition API patterns for project structure, component architecture, composables, Pinia state, Vue Router, and reactivity. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Windows Desktop E2E (S751)
**Module:** `windows_desktop_e2e_patterns` — **Domain:** Engineering
**Description:** windows_desktop_e2e_patterns core: End-to-end testing for Windows native desktop apps with pywinauto and UI Automation covering WPF, WinForms, Win32, and Qt frameworks. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Workspace Surface Audit (S752)
**Module:** `workspace_surface_audit_patterns` — **Domain:** Agents
**Description:** workspace_surface_audit_patterns core: Read-only workspace surface audit that inventories the available surface, benchmarks against official and installed tools, and recommends ECC-native skills, hooks, agents, and MCP servers. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### X API (S753)
**Module:** `x_api_patterns` — **Domain:** Engineering
**Description:** x_api_patterns core: X API integration patterns for OAuth authentication, posting and threads, reading timelines and search, rate limits, security, and untrusted content handling. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

## Batch 21 Summary (S737–S753)

**Scope:** the final 17 ECC skills: santa-method, security-scan, skill-comply, springboot-patterns, strategic-compact, swiftui-patterns, tdd-workflow, terraform-patterns, tinystruct-patterns, token-budget-advisor, typescript-patterns, verification-loop, vite-patterns, vue-patterns, windows-desktop-e2e, workspace-surface-audit, x-api.

**Modules:** 17 new pattern modules in `capri_runtime/`.

**Tests:** 17 × `tests/test_<slug>_patterns.py` — **238/238 PASS** (17 × 14). Full suite: **18010 passed, 119F/9E** (pre-existing baseline in host_runtime/sqlite/durable_worker; zero regressions in pattern modules).

**Registry:** `capability_registry.py` grew from 410 to **411** (1 new entry — Santa Method; 16 upgraded from agent-capability names to pattern-module entries). `_MAX_CAPABILITIES` unchanged at 440 (headroom retained).

**Docs:** this batch's S737–S753 sections above; `docs/LEARNINGS.md` LL-238. This completes the ECC skill adoption: all 78 skills across Batches 1–21 are now structured pattern modules with test suites.

### Ponytail (S754)
**Module:** `ponytail_patterns` — **Domain:** Engineering
**Description:** ponytail_patterns core: Lazy senior dev mode: the smallest complete change that fully solves the task, walking the reuse ladder and never cutting validation, security, or accessibility. classifies a concern into a pattern area, selects the recommended technique, detects 12 documented anti-patterns each tagged EXTRACTED or INFERRED provenance, walks the 6-rung decision ladder, resolves the lite/full/ultra level, and renders a deterministic review. (Extended: 6→12 anti-patterns, decision-ladder encoding, levels, Graphify-style provenance tagging.)

## Batch 22 Summary (S754)

**Scope:** the first post-ECC adaptation: [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) (MIT). Assessed and adopted as a structured pattern module. The reusable substance is a single prompt — a 6-rung reuse decision ladder (need-to-exist → already-in-codebase → stdlib/platform → installed dep → one line → minimum) plus never-cut safeguards. The 20-harness plugin scaffolding, npm distribution, and the Claude-Code "band" UI were rejected as noise.

**Modules:** 1 new pattern module in `capri_runtime/`: `ponytail_patterns.py` (6 areas, 6 idioms, 6 anti-patterns with affirm/guard, 6 classify signals, 6 CONCERNS sentences).

**Tests:** `tests/test_ponytail_patterns.py` — **14/14 PASS**.

**Registry:** `capability_registry.py` grew from 411 to **412** (1 net-new Ponytail entry). `_MAX_CAPABILITIES` unchanged at 440 (headroom retained).

**Docs:** this batch's S754 section above; `docs/LEARNINGS.md` LL-239. Original Ponytail prompt source preserved verbatim in `skills/ponytail/` (SKILL.md + AGENTS.md + README).

## Batch 23 Summary (S754 extension)

**Scope:** extended the Ponytail module (S754) beyond the baseline 6×6 shape into a richer decision-ladder encoding, per the post-ECC adaptation's substance. The Ponytail source carries more than the baseline distillation captures.

**Modules:** `ponytail_patterns.py` deepened in place — 6 areas / 6 idioms unchanged (classify core kept stable); anti-patterns 6 → 12; added `LADDER_RUNGS` (the 6 rungs as ordered data) + `walk_ladder()` (executable first-rung-that-fully-works selection); added `LEVELS` (lite/full/ultra) + `level_behavior()`.

**Tests:** `tests/test_ponytail_patterns.py` expanded 14 → **27/27 PASS** (new: ladder shape, walk_ladder skip/priority/fall-through, levels shape, level_behavior, plus 6 new anti-pattern parametrize cases).

**Registry:** unchanged at 412 (same module, same entry).

**Docs:** this batch's S754 description refreshed above; `docs/LEARNINGS.md` LL-240.

## Batch 24 Summary (S754 provenance extension)

**Scope:** adopted one idea from Graphify-Labs/graphify (assessed, declined as a full module — it's an executable tree-sitter graph engine, not a review/classification pattern) but kept its **EXTRACTED/INFERRED edge-provenance discipline** and folded it into the Ponytail module's anti-pattern detection.

**Modules:** `ponytail_patterns.py` refactored to a data-driven anti-pattern layer (`_ANTI_DEFS`) carrying both an exact affirmative (EXTRACTED path) and a looser paraphrase (INFERRED path) per anti-pattern, plus a guard that suppresses both. New: `EXTRACTED`/`INFERRED` constants, `detect_anti_patterns_with_provenance(code)`, and `PonytailReview.provenance`. `detect_anti_pattern` and `format_review` remain backward-compatible.

**Tests:** `tests/test_ponytail_patterns.py` 27 → **38/38 PASS** (provenance constants, EXTRACTED vs INFERRED tagging, guard suppression, extracted-over-inferred priority, alignment with key set, tag rendering).

**Registry:** unchanged at 412 (same module, same entry).

**Docs:** this batch's S754 description refreshed above; `docs/LEARNINGS.md` LL-241.

### Graphify (S755)
**Module:** `graphify_patterns` — **Domain:** Engineering
**Description:** graphify_patterns core: Turn any codebase into a queryable knowledge graph with an honest audit trail: three-tier provenance (EXTRACTED/INFERRED/AMBIGUOUS), integrity gates, composite surprise scoring with resolver-pollution suppression, review-question generation, noise exclusion (is_noise_node), and cycle detection (detect_cycles). classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review. (Extended: every area now has an executable distillation.)

## Batch 25 Summary (S755 + S754 extension)

**Scope:** deep-dived Graphify-Labs/graphify (Apache-2.0) — read the full SKILL.md, all 8 reference docs, ARCHITECTURE.md, and the core engine (`analyze.py`, `validate.py`). Graphify is a 110-file executable engine (tree-sitter AST + LLM semantic extraction → NetworkX graph → Leiden communities), but its reusable substance is a set of **audit/review disciplines** that map onto Capri's pattern-module shape. Adapted as S755, and extended Ponytail (S754) to match Graphify's full three-tier provenance.

**Modules:**
- `graphify_patterns.py` (new, S755): 6 areas (provenance, integrity, surprise, questions, noise, cycles), 6 idioms, 6 anti-patterns, 6 classify signals, 6 CONCERNS — plus executable distillations: `classify_provenance()` (3-tier), `score_surprise()` (composite with resolver-pollution suppression), `question_type_for()`, `graphify_ladder()` (query→grep→build), `check_integrity()`.
- `ponytail_patterns.py` (extended, S754): provenance 2-tier → 3-tier (added AMBIGUOUS "flag for review, never omit"), with a weak uncertainty marker per anti-pattern.

**Tests:** `test_graphify_patterns.py` 32/32 PASS; `test_ponytail_patterns.py` 38 → 43/43 PASS (5 new AMBIGUOUS-tier tests).

**Registry:** `capability_registry.py` 412 → **413** (net-new Graphify entry). `_MAX_CAPABILITIES` unchanged at 440.

**Source preserved:** `skills/graphify/` — SKILL.md + 7 reference docs + README (verbatim, Apache-2.0). Engine not reproduced.

**Docs:** this batch's S755 section above; `docs/LEARNINGS.md` LL-242.

## Batch 26 Summary (S755 deepening)

**Scope:** completed the Graphify module so every area has an executable distillation. The NOISE and CYCLES areas previously had only conceptual idioms; added `detect_cycles()` (file-level cycle detection, the `find_import_cycles` discipline) and `is_noise_node()` (the `god_node` noise-exclusion discipline), making all six areas executable and testable.

**Modules:** `graphify_patterns.py` extended — new `detect_cycles(edges, max_cycle_length, top_n)` (deterministic simple-cycle finder, dedup by rotation) and `is_noise_node(label, source_file)` (builtin/file-hub/concept/JSON-key noise exclusion). `__all__` updated.

**Tests:** `test_graphify_patterns.py` 32 → **44/44 PASS** (12 new: cycle detection 2/3/none/dedup/max-length/top-n, noise exclusion builtin/real/file-hub/concept/json-key/empty).

**Registry:** unchanged at 413 (same module, same entry).

**Docs:** S755 description refreshed above; `docs/LEARNINGS.md` LL-243.

## Batch 27 Summary (Registry closure: 39 unregistered modules)

**Scope:** Closed a real adoption gap discovered during the continuation. The ECC skills had all been adapted into pattern modules, but an audit revealed **39 complete, tested pattern modules existed on disk without a registry entry** — they were built but never registered as capabilities. These were the "*-patterns" language/framework modules (Django, .NET, Spring Boot, Kubernetes, Docker, Redis, Rust, etc.) that had been generated in earlier batches but never wired into `default_registry()`.

**What was done:** Registered all 39 modules as capabilities, each with a concise description derived from its docstring, an appropriate domain (Backend/Data/Infrastructure/Frontend/Mobile/Engineering/Networking/Healthcare/Game Development/Scientific/DevTools/APIs), and `workspace-verified` maturity.

**Registry:** `capability_registry.py` grew from **413 → 452** (39 new entries). `_MAX_CAPABILITIES` raised from **440 → 460** to accommodate them with headroom; `test_registry_limit` updated to read `_MAX_CAPABILITIES` dynamically instead of hardcoding 440.

**Modules:** No new modules — the 39 were already complete (each with PATTERN_AREAS, classify, anti-pattern detection, review, and 12–40 tests). All 39 test files pass: **1276/1276** for the batch; full pattern suite **9363/9363**.

**Note on the false negative:** An earlier "unadopted slug" check reported `intent-driven-development` as free, but it was already adopted as S692 — the check missed hyphenated registry names ("Intent-Driven Development") and underscore-vs-hyphen module filenames. The corrected audit (disk-module-vs-registry cross-check) found the true gap: 39 modules on disk not in the registry.

**Docs:** this batch's summary above; `docs/LEARNINGS.md` LL-244.

### Spec Kit (S757)
**Module:** `spec_kit_patterns` — **Domain:** Engineering
**Description:** spec_kit_patterns core: Specification-driven development (SDD): invert the code/spec relationship so specifications are the source of truth and code is the generated output. classifies a concern into a pattern area (spec-first, clarification, constitution, checklist, tasks, traceability), selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

## Batch 28 Summary (S757: Spec Kit deep dive)

**Scope:** Deep-dived github/spec-kit (MIT, GitHub) — the specification-driven development (SDD) toolkit. Read the full methodology (`spec-driven.md`), the concrete constitution (nine articles), and all five core templates (spec, plan, tasks, constitution, checklist). Spec Kit's reusable substance is a **spec-first decision discipline** that complements the existing pillars: Ponytail (S754, execution) and Graphify (S755, audit). Adapted as a new S757 module.

**Module:** `spec_kit_patterns.py` (new, S757): 6 areas (spec_first, clarification, constitution, checklist, tasks, traceability), 6 idioms, 6 anti-patterns (code_first, guessed_assumption, gate_skipped, checklist_skipped, task_serialized, traceability_broken), 6 classify signals, 6 CONCERNS — plus executable distillations: `sdd_ladder()` (specify→plan→tasks→implement with prerequisite gating), `mark_clarification()` ([NEEDS CLARIFICATION] extraction), `constitution_gate()` (the nine-article gate evaluation with complexity-tracking justification), `checklist_review()` (checklist-as-unit-test), `task_parallelizable()` (the [P] determination), `story_order()` (MVP-first priority ordering).

**Tests:** `test_spec_kit_patterns.py` **40/40 PASS**.

**Registry:** `capability_registry.py` 452 → **453** (net-new Spec Kit entry). `_MAX_CAPABILITIES` unchanged at 460.

**Source preserved:** `skills/spec-kit/` — SDD-METHODOLOGY.md + CONSTITUTION.md + 5 templates + README (verbatim, MIT). Engine not reproduced.

**Docs:** this batch's S757 section above; `docs/LEARNINGS.md` LL-245.

### Inspect AI (S758, deepened S769)
**Module:** `inspect_ai_patterns` — **Domain:** Engineering
**Description:** inspect_ai_patterns core: Evaluation discipline for measuring whether an agent does what it claims: task definition, scorer selection, metric aggregation, scoring workflow, eval-log reproducibility, sample checks, and scorer outcome routing with metric denominators. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

## Batch 29 Summary (S758: Inspect AI deep dive)

**Scope:** Deep-dived UKGovernmentBEIS/inspect_ai (MIT, UK AI Security Institute) — the LLM evaluation framework. Read the full evaluation methodology: tasks, scorers, metrics, scoring workflow, eval-logs, standard scorers, and scoring policy. Inspect AI's reusable substance is a **measurement discipline** that completes the decision lifecycle: *plan it (Spec Kit) → execute it (Ponytail) → audit it (Graphify) → evaluate it (Inspect AI)*. Adapted as a new S758 module — the fourth pillar.

**Module:** `inspect_ai_patterns.py` (new, S758): 6 areas (task, scorer, metric, workflow, log, check), 6 idioms, 6 anti-patterns (unmeasured_claim, scorer_mismatch, metric_misuse, log_unreproducible, score_overwritten_silently, check_skipped), 6 classify signals, 6 CONCERNS — plus executable distillations: `select_scorer()` (the four scorer forms), `compute_metric()` (deterministic accuracy/mean/stderr/ci_wilson/frequency), `headline_metric()` (scorer-name selection), `scoring_action()` (append-vs-overwrite), `check_sample()` (value-vs-target comparison modes), `eval_log_identity()` (reproducibility validation).

**Tests:** `test_inspect_ai_patterns.py` **43/43 PASS**.

**Registry:** `capability_registry.py` 453 → **454** (net-new Inspect AI entry). `_MAX_CAPABILITIES` unchanged at 460.

**Source preserved:** `skills/inspect-ai/` — tasks, scorers, metrics, scoring-workflow, eval-logs, standard-scorers, scoring-policy docs + README (verbatim, MIT). Engine not reproduced.

**Docs:** this batch's S758 section above; `docs/LEARNINGS.md` LL-246.

## Batch 42 Summary (S769: in-place deepening of S758 Inspect AI)

**Scope:** Deepened the Inspect AI pillar **in place** (same approach as S756→S692, S764→S760, S765→S761, S766→S762, S767→S763, S768→S759): the scorer outcome-routing contract, the task recipe, and the metric-denominator handling are now computable rather than only prose. Grounded in the preserved source `skills/inspect-ai/scoring-policy.qmd` (the three-way scorer outcome and the accuracy-denominator example) and `skills/inspect-ai/tasks.qmd` (Task Basics).

**Module:** `inspect_ai_patterns.py` — **unchanged** as a registered module. **3 new distillations:** `scoring_outcome()` (scored / unscored / none / error routing and whether each counts toward metrics), `task_complete()` (the dataset+solver+scorer recipe), `metric_denominator()` (which samples enter a metric's denominator).

**Tests:** `test_inspect_ai_patterns.py` **43 → 52 PASS** (9 new distillation tests).

**Registry:** **unchanged** at 459/460 (in-place deepening, no new entry).

**Source preserved:** `skills/inspect-ai/` (already present; no re-clone).

**Docs:** this batch's Inspect AI section update above; `docs/LEARNINGS.md` LL-258.

### LangGraph (S759, deepened S768)
**Module:** `langgraph_patterns` — **Domain:** Engineering
**Description:** langgraph_patterns core: Orchestration discipline for stateful, long-running agents: state channels, graph topology, durable checkpointing, human-in-the-loop interrupts, node policies, memory tiers, state-schema validation, and reducer/retry-policy decisions. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

## Batch 30 Summary (S759: LangGraph deep dive)

**Scope:** Deep-dived langchain-ai/langgraph (MIT) — the low-level orchestration framework for stateful agents. Read the core `StateGraph`/state-schema module, the node-policy module, and the state-channel system. LangGraph's reusable substance is an **orchestration discipline**: state channels, graph topology, durable checkpointing, human-in-the-loop interrupts, node policies, and memory tiers. Adapted as S759.

**Module:** `langgraph_patterns.py` (new, S759): 6 areas (state, graph, checkpoint, interrupt, policy, memory), 6 idioms, 6 anti-patterns (state_overwritten, graph_unvalidated, checkpoint_skipped, interrupt_missing, policy_unset, memory_confused), 6 classify signals, 6 CONCERNS — plus executable distillations: `channel_type()` (the 8 state-channel aggregation types), `graph_topology()` (reachability/cycles/dead-ends analysis), `checkpoint_resume()`, `interrupt_gate()`, `node_policy()`, `memory_tier()`.

**Tests:** `test_langgraph_patterns.py` **41/41 PASS**.

**Registry:** `capability_registry.py` 454 → **455** (net-new LangGraph entry). `_MAX_CAPABILITIES` unchanged at 460.

**Source preserved:** `skills/langgraph/` — README + state-schema.py + node-policy.py + README (verbatim, MIT). Engine not reproduced.

**Docs:** this batch's S759 section above; `docs/LEARNINGS.md` LL-247.

## Batch 41 Summary (S768: in-place deepening of S759 LangGraph)

**Scope:** Deepened the LangGraph pillar **in place** (same approach as S756→S692, S764→S760, S765→S761, S766→S762, S767→S763): the state-schema validity contract, the channel/reducer merge decision, and the node retry-policy decision are now computable rather than only prose. Grounded in the preserved source `skills/langgraph/state-schema.py` (`_warn_invalid_state_schema`, the LastValue/BinaryOperatorAggregate channel model) and `skills/langgraph/node-policy.py` (`StateNodeSpec.retry_policy`).

**Module:** `langgraph_patterns.py` — **unchanged** as a registered module. **3 new distillations:** `state_schema_valid()` (the Annotated[type, reducer] contract), `reducer_decision()` (LastValue overwrite vs BinaryOperatorAggregate merge given multiple writers), `retry_policy_decision()` (transient → retry with attempts/backoff; deterministic → fail fast).

**Tests:** `test_langgraph_patterns.py` **41 → 49 PASS** (8 new distillation tests).

**Registry:** **unchanged** at 459/460 (in-place deepening, no new entry).

**Source preserved:** `skills/langgraph/` (already present; no re-clone).

**Docs:** this batch's LangGraph section update above; `docs/LEARNINGS.md` LL-257.

### AutoGen (S760, deepened S764)
**Module:** `autogen_patterns` — **Domain:** Engineering
**Description:** autogen_patterns core: Multi-agent orchestration discipline: composable termination conditions, group-chat topologies, handoff delegation, speaker selection, the stateful Team abstraction, and model-context management. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review. **S764 deepening added 3 routing/reuse distillations** (activation_group_decision, selector_fallback, termination_reuse_safe) grounded in AutoGen's DiGraph activation groups, the selector fallback, and the termination-condition reset contract.

## Batch 31 Summary (S760: AutoGen deep dive)

**Scope:** Deep-dived microsoft/autogen (CC-BY-4.0 code / MIT code license; project now archived) — the multi-agent AI application framework. Read the `TerminationCondition` base and its 10 concrete conditions, the `Handoff` config, the Swarm group chat, the `DiGraph` execution-graph module, and the Team abstraction. AutoGen's reusable substance is a **multi-agent orchestration discipline**: composable/resetable termination conditions, group-chat topologies, handoff-based delegation, speaker selection, the stateful Team, and model-context management. Adapted as S760.

**Module:** `autogen_patterns.py` (new, S760): 6 areas (termination, topology, handoff, speaker, team, context), 6 idioms, 6 anti-patterns (termination_missing, termination_not_reset, handoff_unvalidated, speaker_starved, topology_unvalidated, context_unbounded), 6 classify signals, 6 CONCERNS — plus executable distillations: `termination_type()` (the 10 termination conditions), `compose_termination()` (AND/OR composition with reset requirement), `speaker_strategy()` (the 5 group-chat topologies), `handoff_target()` (resolve + validate a handoff target), `team_topology()` (DiGraph entry/final/cycle analysis), `message_type()`, `context_policy()` (unbounded vs buffered).

**Tests:** `test_autogen_patterns.py` **39/39 PASS**.

**Registry:** `capability_registry.py` 455 → **456** (net-new AutoGen entry). `_MAX_CAPABILITIES` unchanged at 460.

**Source preserved:** `skills/autogen/` — termination-base.py, terminations.py, handoff.py, swarm-group-chat.py, digraph-group-chat.py, README (verbatim, MIT code). Engine not reproduced.

**Docs:** this batch's S760 section above; `docs/LEARNINGS.md` LL-248.

### Letta (S761, deepened S765)
**Module:** `letta_patterns` — **Domain:** Engineering
**Description:** letta_patterns core: Memory architecture for stateful agents: core memory, deferred memory with progressive disclosure, recall memory, shared memory, skills, constraint validation, and the revision/discovery/priority disciplines of deferred memory. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

## Batch 32 Summary (S761: Letta deep dive)

**Scope:** Deep-dived Letta (Apache-2.0; f.k.a. MemGPT) — the stateful-agent memory framework. The active source now lives in `letta-ai/letta-code`; read the MemFS v2 root-first design prompt, the memory-constraints validator, and the core/deferred/shared/initializing-memory skills. Letta's reusable substance is a **memory architecture**: a tiered, self-editing context store (core memory in-context, deferred memory via progressive disclosure, recall memory as searchable history, shared memory as cross-agent git repos, skills as procedural memory) backed by git with hard constraint validation. Adapted as S761.

**Module:** `letta_patterns.py` (new, S761): 6 areas (core, deferred, recall, shared, skills, constraints), 6 idioms, 7 anti-patterns (core_bloated, index_stale, log_not_analysis, secret_stored, duplicate_context, depth_overflow, constraint_unvalidated), 6 classify signals, 6 CONCERNS — plus executable distillations: `memory_tier()` (the 5 memory tiers), `progressive_disclosure()` (the load-depth decision), `memory_index_valid()` (MEMORY.md index-chain validation), `memory_budget()` (core-budget check), `constraint_check()` (maxDepth/maxFileCharacters/maxCoreMemoryCharacters), `memory_commit()` (provenance-bearing commit message), `frontmatter_valid()` (frontmatter contract).

**Tests:** `test_letta_patterns.py` **40/40 PASS**.

**Registry:** `capability_registry.py` 456 → **457** (net-new Letta entry). `_MAX_CAPABILITIES` unchanged at 460.

**Source preserved:** `skills/letta/` — memfs-architecture.md, memory-constraints.ts, maintaining-core-memory.md, maintaining-deferred-memory.md, managing-shared-memory.md, initializing-memory.md, README (verbatim, Apache-2.0). Engine not reproduced.

**Docs:** this batch's S761 section above; `docs/LEARNINGS.md` LL-249.

## Batch 38 Summary (S765: in-place deepening of S761 Letta)

**Scope:** Deepened the Letta pillar **in place** (same approach as S756→S692 and S764→S760): the deferred-memory skill's revision/provenance contract, the index-discovery path, and the acceptance-criterion priority model are now computable decisions rather than only prose. Grounded in the preserved source `skills/letta/maintaining-deferred-memory.md` — the rule that a criterion failed on a constraint must be marked `[revised]` (never silently dropped), the index-discovery rule (a topic no index names is effectively lost), and the Required/Important/Optional priority model.

**Module:** `letta_patterns.py` — **unchanged** as a registered module. **3 new distillations:** `revision_decision()` (the AC-failure → revise / constraint → confirm action), `discovery_path()` (whether a topic is reachable through the index), `priority_kind()` (Required/Important/Optional classification).

**Tests:** `test_letta_patterns.py` **40 → 51 PASS** (11 new distillation tests).

**Registry:** **unchanged** at 459/460 (in-place deepening, no new entry).

**Source preserved:** `skills/letta/` (already present; no re-clone).

**Docs:** this batch's Letta section update above; `docs/LEARNINGS.md` LL-254.

### DSPy (S762, deepened S766)
**Module:** `dspy_patterns` — **Domain:** Engineering
**Description:** dspy_patterns core: Declarative LLM programming discipline: typed signatures, composable predictor modules, metric-guided teleprompt optimization, metric selection, typed task examples, program composition, and executable EM/F1 metric scoring with field and validation-split disciplines. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

## Batch 33 Summary (S762: DSPy deep dive)

**Scope:** Deep-dived stanfordnlp/dspy (MIT) — the framework for *programming—rather than prompting—language models*. Read the `Signature`/`InputField`/`OutputField` interface contract, the `Predict` module, the `Evaluate` loop and its metrics (EM, F1, HotPotF1), and the `Teleprompter` optimizer base. DSPy's reusable substance is **declarative LLM programming + optimization**: signatures declare the typed input/output interface, predictors are composable modules, teleprompters optimize a student program against a metric, and evaluate closes the loop. Adapted as S762.

**Module:** `dspy_patterns.py` (new, S762): 6 areas (signature, predict, teleprompt, metric, example, program), 6 idioms, 6 anti-patterns (signature_untyped, prompt_hardcoded, metric_mismatched, program_uncompiled, demos_missing, field_ambiguous), 6 classify signals, 6 CONCERNS — plus executable distillations: `predictor_kind()` (the 7 predictor modules), `optimizer_kind()` (the 6 teleprompters), `signature_fields()` (parse a signature string), `field_direction()` (input/output resolution), `metric_kind()` (the metrics), `optimize_decision()` (the compile decision).

**Tests:** `test_dspy_patterns.py` **33/33 PASS**.

**Registry:** `capability_registry.py` 457 → **458** (net-new DSPy entry). `_MAX_CAPABILITIES` unchanged at 460.

**Source preserved:** `skills/dspy/` — signature.py, field.py, predict.py, evaluate.py, metrics.py, teleprompt.py, README (verbatim, MIT). Engine not reproduced.

**Docs:** this batch's S762 section above; `docs/LEARNINGS.md` LL-250.

## Batch 39 Summary (S766: in-place deepening of S762 DSPy)

**Scope:** Deepened the DSPy pillar **in place** (same approach as S756→S692, S764→S760, S765→S761): the metric scoring discipline, the field-declaration contract, and the compile-time validation-split decision are now computable rather than only prose. Grounded in the preserved source `skills/dspy/metrics.py` (normalize/EM/F1), `skills/dspy/field.py` (InputField/OutputField + deprecated args), and `skills/dspy/teleprompt.py` (`compile(trainset, valset)`).

**Module:** `dspy_patterns.py` — **unchanged** as a registered module. **3 new distillations:** `metric_score()` (EM/F1 scoring, faithfully mirroring DSPy's normalization + max-over-references, cross-checked against the source), `field_kind()` (input/output classification + deprecated-arg flag), `validation_split_decision()` (whether a valset is required at compile time).

**Tests:** `test_dspy_patterns.py` **33 → 46 PASS** (13 new distillation tests).

**Registry:** **unchanged** at 459/460 (in-place deepening, no new entry).

**Source preserved:** `skills/dspy/` (already present; no re-clone).

**Docs:** this batch's DSPy section update above; `docs/LEARNINGS.md` LL-255.

### OpenHands (S763, deepened S767)
**Module:** `openhands_patterns` — **Domain:** Engineering
**Description:** openhands_patterns core: Control-center orchestration for coding agents: backend/runtime selection, the conversation model, scheduled/event automations, ACP agent selection, sandbox/security, per-backend agent/model profiles, and trigger/sandbox-trust/repo-ref validation. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

## Batch 34 Summary (S763: OpenHands deep dive)

**Scope:** Deep-dived All-Hands-AI/OpenHands (MIT; Agent Canvas) — the self-hosted developer control center for coding agents and automations. Read the architecture doc, the ACP-agents guide, the repo notes, and the backend/automation/conversation service types. The repo is the Agent Canvas frontend; the agent engine lives in the software-agent-sdk. The reusable substance is **control-center orchestration**: backend/runtime selection, the conversation model, scheduled/event automations, ACP agent selection, sandbox/security, and per-backend profiles. Adapted as S763.

**Module:** `openhands_patterns.py` (new, S763): 6 areas (backend, conversation, automation, agent, sandbox, profile), 6 idioms, 6 anti-patterns (backend_unselected, sandbox_unscoped, secret_exposed, automation_unguarded, agent_unconfigured, conversation_unbounded), 6 classify signals, 6 CONCERNS — plus executable distillations: `backend_kind()` (the 4 backends), `trigger_kind()` (the 4 automation triggers), `agent_kind()` (the 3 agent types), `conversation_status()` (the 4 lifecycle states), `sandbox_policy()` (the 3 isolation policies), `automation_decision()` (the run decision).

**Tests:** `test_openhands_patterns.py` **31/31 PASS**.

**Registry:** `capability_registry.py` 458 → **459** (net-new OpenHands entry). `_MAX_CAPABILITIES` unchanged at 460.

**Source preserved:** `skills/openhands/` — architecture.md, acp-agents.md, repo-notes.md, backend-types.ts, automation-service.ts, conversation-types.ts, README (verbatim, MIT). Engine not reproduced.

**Docs:** this batch's S763 section above; `docs/LEARNINGS.md` LL-251.

## Batch 40 Summary (S767: in-place deepening of S763 OpenHands)

**Scope:** Deepened the OpenHands pillar **in place** (same approach as S756→S692, S764→S760, S765→S761, S766→S762): the automation trigger-spec contract, the sandbox/trust boundary, and the repository-reference format are now computable rather than only prose. Grounded in the preserved source `skills/openhands/automation-service.ts` (`buildImportedTrigger`, `buildCreateAutomationRequest`) and `skills/openhands/architecture.md` (the host-access/sandbox security callout).

**Module:** `openhands_patterns.py` — **unchanged** as a registered module. **3 new distillations:** `trigger_validation()` (event/cron/webhook trigger-spec contract), `sandbox_trust_decision()` (whether a deployment is isolated: cloud = hosted sandbox, local + docker/vm = isolated, local alone = host access), `repo_ref_valid()` (the `://`/`git@` repository-reference format).

**Tests:** `test_openhands_patterns.py` **31 → 46 PASS** (15 new distillation tests).

**Registry:** **unchanged** at 459/460 (in-place deepening, no new entry).

**Source preserved:** `skills/openhands/` (already present; no re-clone).

**Docs:** this batch's OpenHands section update above; `docs/LEARNINGS.md` LL-256.

## Batch 43 Summary (S770: Pydantic AI — expanded Capri research programme)

**Scope:** Deep-dived **pydantic/pydantic-ai** (MIT) — the typed agent framework — as the first of the **expanded Capri capability-research programme** (Intelligence, Memory, Evaluation, Interoperability, Execution, Observability, Skills). This programme extends the earlier six-repo sweep with every additional repo the Capri research doc recommended. Pydantic AI's reusable substance is a **typed agent discipline**: typed tool interfaces with `RunContext` dependency access and `ModelRetry` argument correction, structured output modes (text/tool/native/prompted), per-category retry budgets, model fallback chains with failure predicates, generated function signatures, and durable-execution backends. Adapted as S770.

**Module:** `pydantic_ai_patterns.py` (new, S770): 6 areas (tools, output, retries, fallback, signature, durable), 6 idioms, 6 anti-patterns (untyped_tool, output_untyped, retry_unbounded, fallback_missing, signature_opaque, durable_unselected), 6 classify signals, 6 CONCERNS — plus executable distillations: `tool_kind()` (function/output/mcp/runcontext), `output_mode_decision()` (text/tool/native/prompted), `retry_budget()` (per-category bounded budget), `fallback_chain_decision()` (primary/fallbacks/predicates/exhaustion), `signature_type_expr()` (simple/literal/generic/union), `durable_backend_decision()` (temporal/prefect/hatchet/dbos).

**Tests:** `test_pydantic_ai_patterns.py` **30/30 PASS**.

**Registry:** `capability_registry.py` 459 → **460** (net-new Pydantic AI entry). The registry cap was raised from 460 to **600** (commit `fb353e3`) to accommodate the full expanded research programme without limiting the ecosystem.

**Source preserved:** `skills/pydantic_ai/` — tools.py, output.py, retries.py, _fallback.py, function_signature.py, README (verbatim, MIT). Engine not reproduced.

**Docs:** this batch's S770 section above; `docs/LEARNINGS.md` LL-259.

### Pydantic AI (S770)
**Module:** `pydantic_ai_patterns` — **Domain:** Agents
**Description:** pydantic_ai_patterns core: Typed agent framework discipline — typed tool interfaces with RunContext dependency access and ModelRetry argument correction, structured output modes (text/tool/native/prompted), per-category retry budgets, model fallback chains with failure predicates, generated function signatures, and durable-execution backends. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

## Batch 44 Summary (S771: Google ADK — expanded Capri research programme)

**Scope:** Deep-dived **google/adk-python** (Apache-2.0) — the Agent Development Kit — as the second repo of the expanded Capri capability-research programme (Intelligence layer). ADK's reusable substance is a **multi-agent composition discipline**: LlmAgent / SequentialAgent / ParallelAgent / LoopAgent / CustomAgent / WorkflowAgent, typed function tools with confirmation gates, pluggable memory services (in-memory / SQLite / Vertex memory bank / Vertex RAG), eval multi-run aggregation, compiled workflow graphs with per-node retry policies, and event-driven flows. Adapted as S771.

**Module:** `google_adk_patterns.py` (new, S771): 6 areas (agents, tools, memory, eval, workflow, flows), 6 idioms, 6 anti-patterns (agent_untyped, tool_unconfirmed, memory_unbounded, retry_unconfigured, workflow_uncompiled, eval_unaggregated), 6 classify signals, 6 CONCERNS — plus executable distillations: `agent_kind()` (llm/sequential/parallel/loop/custom/workflow), `tool_kind()` (function/mcp/agent/long_running/confirmation), `memory_service_decision()` (in_memory/sqlite/vertex_bank/vertex_rag), `retry_policy_decision()` (bounded max_attempts + backoff), `workflow_node_kind()` (function/tool/llm/join/dynamic), `eval_aggregation_decision()` (multi-run aggregation).

**Tests:** `test_google_adk_patterns.py` **33/33 PASS**.

**Registry:** `capability_registry.py` 460 → **461** (net-new Google ADK entry).

**Source preserved:** `skills/google_adk/` — base_agent.py, llm_agent.py, sequential/parallel/loop agents, base_tool.py, function_tool.py, tool_configs.py, base_memory_service.py, in_memory_memory_service.py, memory_entry.py, _workflow.py, _retry_config.py, README (verbatim, Apache-2.0). Engine not reproduced.

**Docs:** this batch's S771 section above; `docs/LEARNINGS.md` LL-260.

### Google ADK (S771)
**Module:** `google_adk_patterns` — **Domain:** Agents
**Description:** google_adk_patterns core: Google Agent Development Kit discipline — multi-agent composition (LlmAgent/Sequential/Parallel/Loop/Workflow), typed function tools with confirmation gates, memory services (in-memory/SQLite/Vertex bank/Vertex RAG), eval multi-run aggregation, compiled workflow graphs with node retry policies, and event-driven flows. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

## Batch 45 Summary (S772: Hindsight — Memory layer of the expanded research programme)

**Scope:** Deep-dived **vectorize-io/hindsight** — agent memory that learns — as the first repo of the **Memory** layer of the expanded Capri capability-research programme. Hindsight's reusable substance is a **learning-memory discipline**: four memory types (world facts, experiences, observations, mental models), the retain/recall/reflect operations, scoped memory banks with missions, four parallel retrieval strategies (semantic/keyword/graph/temporal) merged by reciprocal rank fusion, and evidence-preserving consolidation. Adapted as S772.

**Module:** `hindsight_patterns.py` (new, S772): 6 areas (memory_types, operations, banks, retrieval, consolidation, integration), 6 idioms, 6 anti-patterns (memory_untyped, retain_unextracted, recall_single_strategy, reflect_missing, bank_unscoped, consolidation_silent), 6 classify signals, 6 CONCERNS — plus executable distillations: `memory_type_decision()` (world_fact/experience/observation/mental_model), `operation_decision()` (retain/recall/reflect), `bank_decision()` (scoped vs shared), `retrieval_strategy_decision()` (semantic/keyword/graph/temporal), `recall_fusion_decision()` (reciprocal rank fusion), `consolidation_decision()` (evidence-preserving).

**Tests:** `test_hindsight_patterns.py` **28/28 PASS**.

**Registry:** `capability_registry.py` 461 → **462** (net-new Hindsight entry).

**Source preserved:** `skills/hindsight/` — embedded.py, api_namespaces.py, client_wrapper.py, README (verbatim). Engine not reproduced.

**Docs:** this batch's S772 section above; `docs/LEARNINGS.md` LL-261.

### Hindsight (S772)
**Module:** `hindsight_patterns` — **Domain:** Knowledge
**Description:** hindsight_patterns core: Agent memory that learns — memory-type classification (world facts, experiences, observations, mental models), the retain/recall/reflect operations, scoped memory banks with missions, parallel semantic/keyword/graph/temporal retrieval merged by reciprocal rank fusion, and evidence-preserving consolidation. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

## Batch 46 Summary (S773: Cognee — Memory layer of the expanded research programme)

**Scope:** Deep-dived **topoteretes/cognee** — the open-source AI memory platform — as the second repo of the **Memory** layer of the expanded Capri capability-research programme. Cognee's reusable substance is a **knowledge-graph memory discipline**: the remember/cognify/recall/distill operations, text/code/session ingestion paths, graph/vector/code retrieval context selection, entity/relationship/chunk extraction, session-distillation curation, and provenance-preserving storage. Adapted as S773.

**Module:** `cognee_patterns.py` (new, S773): 6 areas (operations, ingestion, retrieval, extraction, distillation, storage), 6 idioms, 6 anti-patterns (ingestion_skipped, extraction_missing, retrieval_single_context, distillation_uncurated, provenance_lost, storage_unbounded), 6 classify signals, 6 CONCERNS — plus executable distillations: `memory_operation_decision()` (remember/cognify/recall/distill), `ingestion_path_decision()` (text/code/session), `retrieval_context_decision()` (graph/vector/code), `extraction_target_decision()` (entities/relationships/chunks), `distillation_decision()` (curated lessons), `provenance_decision()` (derived-fact tracking).

**Tests:** `test_cognee_patterns.py` **24/24 PASS**.

**Registry:** `capability_registry.py` 462 → **463** (net-new Cognee entry).

**Source preserved:** `skills/cognee/` — README, tasks/__init__.py, memory/entries.py, low_level.py (verbatim). Engine not reproduced.

**Docs:** this batch's S773 section above; `docs/LEARNINGS.md` LL-262.

### Cognee (S773)
**Module:** `cognee_patterns` — **Domain:** Knowledge
**Description:** cognee_patterns core: AI memory platform discipline — the remember/cognify/recall/distill operations, text/code/session ingestion paths into a knowledge graph, graph/vector/code retrieval context selection, entity/relationship/chunk extraction, session-distillation curation, and provenance-preserving storage. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

## Batch 47 Summary (S774: Graphiti — Memory layer of the expanded research programme)

**Scope:** Deep-dived **getzep/graphiti** — the temporal context-graph framework — as the third repo of the **Memory** layer of the expanded Capri capability-research programme. Graphiti's reusable substance is a **temporal-knowledge-graph discipline**: Entity/Episodic/Community/Saga nodes, edge facts with `valid_at`/`invalid_at` validity windows, episode provenance as ground truth, time-aware historical-vs-current queries, hybrid semantic+keyword+graph retrieval with rrf/mmr reranking, and custom Pydantic ontology types. Adapted as S774.

**Module:** `graphiti_patterns.py` (new, S774): 6 areas (nodes, edges, episodes, temporality, retrieval, ontology), 6 idioms, 6 anti-patterns (validity_missing, temporal_ignored, retrieval_single_method, provenance_broken, ontology_untyped, history_discarded), 6 classify signals, 6 CONCERNS — plus executable distillations: `node_kind_decision()` (entity/episodic/community/saga), `edge_validity_decision()` (valid_at/invalid_at window), `temporal_query_decision()` (temporal vs current), `retrieval_reranker_decision()` (rrf/mmr), `provenance_decision()` (episode traceability), `ontology_decision()` (custom types).

**Tests:** `test_graphiti_patterns.py` **23/23 PASS**.

**Registry:** `capability_registry.py` 463 → **464** (net-new Graphiti entry).

**Source preserved:** `skills/graphiti/` — nodes.py, edges.py, graphiti.py, search/search.py, search/search_config.py, README (verbatim, Apache-2.0). Engine not reproduced.

**Docs:** this batch's S774 section above; `docs/LEARNINGS.md` LL-263.

### Graphiti (S774)
**Module:** `graphiti_patterns` — **Domain:** Knowledge
**Description:** graphiti_patterns core: Temporal context-graph discipline — Entity/Episodic/Community/Saga nodes, edge facts with valid_at/invalid_at validity windows, episode provenance ground truth, time-aware historical vs current-state queries, hybrid semantic+keyword+graph retrieval with rrf/mmr reranking, and custom Pydantic ontology types. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

## Batch 48 Summary (S775: Mem0 — Memory layer complete)

**Scope:** Deep-dived **mem0ai/mem0** — the memory layer for personalized AI — as the fourth and final repo of the **Memory** layer of the expanded Capri capability-research programme. Mem0's reusable substance is a **memory-layer discipline**: add/search/get/update/delete operations, single-pass ADD-only extraction that accumulates without overwriting, entity extraction and linking, fused semantic+BM25+entity multi-signal retrieval, time-aware temporal ranking, and user/session/agent memory levels. Adapted as S775. The **Memory layer is now complete** (Hindsight S772, Cognee S773, Graphiti S774, Mem0 S775).

**Module:** `mem0_patterns.py` (new, S775): 6 areas (operations, extraction, entities, retrieval, temporality, levels), 6 idioms, 6 anti-patterns (extraction_overwriting, entity_unlinked, retrieval_single_signal, temporal_ignored, level_unscoped, deletion_unaudited), 6 classify signals, 6 CONCERNS — plus executable distillations: `memory_operation_decision()` (add/search/get/update/delete), `extraction_strategy_decision()` (additive/overwrite), `entity_linking_decision()`, `retrieval_signal_decision()` (semantic/bm25/entity), `temporal_ranking_decision()`, `memory_level_decision()` (user/session/agent/unscoped).

**Tests:** `test_mem0_patterns.py` **27/27 PASS**.

**Registry:** `capability_registry.py` 464 → **465** (net-new Mem0 entry).

**Source preserved:** `skills/mem0/` — base.py, main.py, storage.py, entity_extraction.py, README (verbatim, Apache-2.0). Engine not reproduced.

**Docs:** this batch's S775 section above; `docs/LEARNINGS.md` LL-264.

### Mem0 (S775)
**Module:** `mem0_patterns` — **Domain:** Knowledge
**Description:** mem0_patterns core: Memory-layer discipline — add/search/get/update/delete operations, single-pass ADD-only extraction that accumulates without overwriting, entity extraction and linking, fused semantic+BM25+entity multi-signal retrieval, time-aware temporal ranking, and user/session/agent memory levels. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

## Batch 49 Summary (S776–S778: Promptfoo, PyRIT, Garak — Evaluation layer)

**Scope:** Deep-dived the first three repos of the **Evaluation / self-correction** layer of the expanded Capri capability-research programme: **promptfoo/promptfoo** (LLM evals & red-teaming), **microsoft/PyRIT** (AI red-teaming), and **NVIDIA/garak** (LLM vulnerability scanner). Their reusable substance is a **evaluation-layer discipline**: declarative test cases with assertions, pinned providers, red-team attacks, guardrails and CI gating (Promptfoo); adversarial converters, validated targets, multi-turn attack sequencing, objective scoring and bounds (PyRIT); probes paired with detectors, harness wiring, evaluator failure-rate scoring and bounded coverage (Garak). Adapted as S776–S778. **The Memory layer is complete (S772–S775); the Evaluation layer begins here.**

**Modules:**
- **S776 Promptfoo** — `promptfoo_patterns.py` (new): 6 areas (testcases, assertions, providers, redteam, guardrails, ci), 6 idioms, 6 anti-patterns (assertion_missing, testcase_ungrounded, provider_unpinned, redteam_unscoped, guardrail_absent, ci_ungated), distillations `assertion_kind_decision()` (contains/classifier/relevance/faithfulness/rubric/bleu), `test_case_decision()`, `provider_decision()`, `redteam_attack_decision()`, `guardrail_decision()`, `ci_gate_decision()`.
- **S777 PyRIT** — `pyrit_patterns.py` (new): 6 areas (converters, targets, attacks, scoring, bounds, registry), 6 idioms, 6 anti-patterns (converter_unselected, target_unvalidated, multiturn_unsequenced, scoring_absent, attack_unbounded, registry_uncurated), distillations `converter_kind_decision()`, `target_decision()`, `attack_sequence_decision()`, `scoring_decision()`, `bounded_attack_decision()`.
- **S778 Garak** — `garak_patterns.py` (new): 6 areas (probes, detectors, harnesses, evaluators, grouping, coverage), 6 idioms, 6 anti-patterns (probe_detector_mismatch, detector_absent, harness_unwired, probe_ungrouped, evaluator_unscored, coverage_unbounded), distillations `probe_family_decision()`, `detector_decision()`, `harness_decision()`, `evaluator_decision()`, `probe_group_decision()`, `coverage_decision()`.

**Tests:** `test_promptfoo_patterns.py` **24/24**, `test_pyrit_patterns.py` **24/24**, `test_garak_patterns.py` **23/23** — all PASS.

**Registry:** `capability_registry.py` 465 → **468** (net-new Promptfoo, PyRIT, Garak entries).

**Source preserved:** `skills/promptfoo/` (README, assertions contains/classifier, redteam graders), `skills/pyrit/` (README, converter, prompt_target), `skills/garak/` (README, probes/detectors/harnesses/evaluators bases). Verbatim, MIT / Apache-2.0. Engines not reproduced.

**Docs:** this batch's S776–S778 sections above; `docs/LEARNINGS.md` LL-265, LL-266, LL-267.

### Promptfoo (S776)
**Module:** `promptfoo_patterns` — **Domain:** Evaluation
**Description:** promptfoo_patterns core: Evaluation-layer discipline — declarative prompt+assertion test cases, assertion kinds (contains/classifier/relevance/faithfulness/rubric/bleu), pinned providers, red-team attack selection, guardrails, and CI gating of eval results. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### PyRIT (S777)
**Module:** `pyrit_patterns` — **Domain:** Evaluation
**Description:** pyrit_patterns core: Evaluation-layer discipline — adversarial prompt converters (encoding/substitution/cipher/image), validated targets, multi-turn attack sequencing, objective scoring, attack bounds, and component registry. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Garak (S778)
**Module:** `garak_patterns` — **Domain:** Evaluation
**Description:** garak_patterns core: Evaluation-layer discipline — probe families by weakness (jailbreak/injection/encoding/leakage/hallucination/toxicity), paired detectors, harness wiring of probes+detectors, evaluator failure-rate scoring, probe grouping, and bounded coverage. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

## Batch 50 Summary (S779: Ragas — Evaluation layer complete)

**Scope:** Deep-dived **explodinggradients/ragas** — the toolkit for evaluating and optimizing LLM applications with objective metrics, intelligent test generation, and data-driven feedback loops — as the fourth and final repo of the **Evaluation / self-correction** layer of the expanded Capri capability-research programme. Its reusable substance is a **evaluation-layer discipline**: objective metrics (faithfulness, answer relevancy, context precision/recall, answer correctness), LLM-based vs traditional engines, single-turn vs multi-turn metrics, ground-truth calibration, eval datasets, and feedback loops. Adapted as S779. **The Evaluation layer is now complete** (Promptfoo S776, PyRIT S777, Garak S778, Ragas S779).

**Module:** `ragas_patterns.py` (new, S779): 6 areas (metrics, engines, turns, groundtruth, datasets, feedback), 6 idioms, 6 anti-patterns (metric_unselected, metric_kind_mismatch, ground_truth_absent, dataset_ungrounded, traditional_for_llm, feedback_loop_unclosed), 6 classify signals, 6 CONCERNS — plus executable distillations: `metric_kind_decision()` (faithfulness/answer_relevancy/context_precision/context_recall/answer_correctness/answer_similarity/bleu/rouge/aspect_critic), `metric_engine_decision()` (llm_based/traditional), `turn_kind_decision()` (single_turn/multi_turn), `ground_truth_decision()`, `dataset_decision()`, `feedback_loop_decision()`.

**Tests:** `test_ragas_patterns.py` **27/27 PASS**.

**Registry:** `capability_registry.py` 468 → **469** (net-new Ragas entry).

**Source preserved:** `skills/ragas/` — README, metrics base, evaluation, dataset_schema (verbatim, Apache-2.0). Engine not reproduced.

**Docs:** this batch's S779 section above; `docs/LEARNINGS.md` LL-268.

### Ragas (S779)
**Module:** `ragas_patterns` — **Domain:** Evaluation
**Description:** ragas_patterns core: Evaluation-layer discipline — objective metrics (faithfulness/answer relevancy/context precision/recall/answer correctness/similarity), LLM-based vs traditional engines, single-turn vs multi-turn metrics, ground-truth calibration, eval datasets, and feedback loops. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

## Batch 51 Summary (S780–S781: A2A, Playwright — Interoperability layer)

**Scope:** Deep-dived the first two repos of the **Interoperability** layer of the expanded Capri capability-research programme: the **Agent2Agent (A2A) Protocol** (communication and interoperability between opaque agentic applications) and **Microsoft Playwright** (browser automation via the **MCP server** and the **CLI + SKILLS** interface). Their reusable substance is a **interoperability-layer discipline**: A2A's task lifecycle, user/agent messages, agent cards with capabilities, security schemes, and host-enforced trust; Playwright's MCP-vs-CLI interface choice, deterministic accessibility-snapshot browser actions, host allowlists, origin allow/block lists, and CLI skill install. Adapted as S780–S781. **The Evaluation layer is complete (S776–S779); the Interoperability layer begins here.**

**Modules:**
- **S780 A2A** — `a2a_patterns.py` (new): 6 areas (tasks, messages, cards, capabilities, security, trust), 6 idioms, 6 anti-patterns (task_untracked, message_ungrounded, card_unadvertised, capability_undeclared, security_unhosted, trust_unbounded), distillations `task_state_decision()` (submitted/working/input_required/completed/failed/canceled/rejected/auth_required), `message_role_decision()` (user/agent), `agent_card_decision()`, `capability_decision()` (streaming/push_notification/stateful/skill), `security_scheme_decision()`, `trust_decision()` (host-enforced).
- **S781 Playwright** — `playwright_patterns.py` (new): 6 areas (interface, actions, snapshots, hosts, origins, skills), 6 idioms, 6 anti-patterns (snapshot_bypassed, screenshot_driven, interface_mismatch, host_unrestricted, origin_as_boundary, skill_uninstalled), distillations `interface_decision()` (mcp/cli), `action_decision()` (navigate/click/fill/evaluate/snapshot), `snapshot_decision()`, `host_allow_decision()`, `origin_boundary_decision()`, `skill_decision()`.

**Tests:** `test_a2a_patterns.py` **25/25**, `test_playwright_patterns.py` **26/26** — all PASS.

**Registry:** `capability_registry.py` 469 → **471** (net-new A2A, Playwright entries).

**Source preserved:** `skills/a2a/` (README spec, types, auth), `skills/playwright/` (README-MCP, README-CLI, cli.js). Verbatim, Apache-2.0. Engines not reproduced.

**Docs:** this batch's S780–S781 sections above; `docs/LEARNINGS.md` LL-269, LL-270.

### A2A (S780)
**Module:** `a2a_patterns` — **Domain:** Interoperability
**Description:** a2a_patterns core: Interoperability-layer discipline — task lifecycle states (submitted/working/completed/failed), user/agent messages, agent cards advertising identity and capabilities, capability declarations, security schemes (authentication), and host-enforced trust (A2A does not provide authorization or revocation). classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Playwright (S781)
**Module:** `playwright_patterns` — **Domain:** Interoperability
**Description:** playwright_patterns core: Interoperability-layer discipline — MCP vs CLI+SKILLS interface choice, deterministic browser actions (navigate/click/fill/evaluate/snapshot), accessibility-snapshot over screenshots, host allowlists, origin allow/block lists (not a security boundary), and CLI skill install. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

## Batch 52 Summary (S782–S786: Langfuse, Arize Phoenix, Docling, Crawl4AI, LlamaIndex — Execution/Observability layer complete)

**Scope:** Deep-dived the final five repos of the expanded Capri capability-research programme — the **Execution / Observability** layer: **langfuse/langfuse** (AI observability & evals), **Arize-ai/phoenix** (AI observability), **docling-project/docling** (document processing), **unclecode/crawl4ai** (web crawling), and **run-llama/llama_index** (RAG/agent framework). Their reusable substance is a **execution/observability-layer discipline**: OpenTelemetry tracing and evaluation (Langfuse, Phoenix), document parsing with a unified representation and local execution (Docling), web crawling into LLM-ready output with browser/proxy management (Crawl4AI), and the ingestion→index→retrieval→synthesis RAG pipeline with tool-using agents (LlamaIndex). Adapted as S782–S786. **The Execution/Observability layer is complete, and the entire five-layer research programme (Intelligence, Memory, Evaluation, Interoperability, Execution/Observability) plus the skill repos is now adapted.**

**Modules:**
- **S782 Langfuse** — `langfuse_patterns.py` (new): 6 areas (tracing, evals, prompts, costs, alerts, gateway), 6 idioms, 6 anti-patterns (trace_uninstrumented, eval_unscored, prompt_unversioned, cost_untracked, alert_unconfigured, gateway_unguarded), distillations `trace_kind_decision()` (llm_call/retrieval/embedding/agent_action/tool_call), `eval_method_decision()` (llm_judge/code/user_feedback/manual_label), `prompt_version_decision()`, `cost_decision()`, `alert_decision()`, `gateway_decision()`.
- **S783 Arize Phoenix** — `arize_phoenix_patterns.py` (new): 6 areas (tracing, evals, datasets, experiments, prompts, playground), 6 idioms, 6 anti-patterns (trace_uninstrumented, eval_unscored, dataset_unversioned, experiment_untracked, prompt_unversioned, playground_unused), distillations `trace_kind_decision()`, `eval_kind_decision()` (response/retrieval), `dataset_version_decision()`, `experiment_decision()`, `prompt_version_decision()`, `playground_decision()`.
- **S784 Docling** — `docling_patterns.py` (new): 6 areas (formats, pdf, order, representation, exports, security), 6 idioms, 6 anti-patterns (format_unhandled, pdf_layout_ignored, reading_order_lost, document_unrepresented, export_unmapped, sensitive_data_leaked), distillations `doc_format_decision()`, `pdf_structure_decision()`, `reading_order_decision()`, `export_format_decision()`, `local_execution_decision()`, `ocr_decision()`.
- **S785 Crawl4AI** — `crawl4ai_patterns.py` (new): 6 areas (output, extraction, search, browser, proxy, schema), 6 idioms, 6 anti-patterns (output_uncleaned, extraction_unstructured, search_unused, browser_unmanaged, proxy_unmanaged, schema_unspecified), distillations `output_kind_decision()` (markdown/json/html), `extraction_decision()`, `search_decision()`, `browser_decision()`, `proxy_decision()`, `schema_decision()`.
- **S786 LlamaIndex** — `llamaindex_patterns.py` (new): 6 areas (ingestion, chunking, indexing, retrieval, synthesis, agents), 6 idioms, 6 anti-patterns (chunk_unsized, index_unbuilt, retrieval_ungrounded, synthesis_unreferenced, agent_toolless, integration_unpinned), distillations `ingestion_step_decision()` (load/parse/transform/chunk/index), `chunk_strategy_decision()` (size/structure/sentence/recursive/semantic), `index_decision()`, `retrieval_decision()`, `synthesis_decision()`, `agent_tool_decision()`.

**Tests:** 20/20 Langfuse, 19/19 Arize Phoenix, 19/19 Docling, 19/19 Crawl4AI, 21/21 LlamaIndex — all PASS.

**Registry:** `capability_registry.py` 471 → **476** (net-new Langfuse, Arize Phoenix, Docling, Crawl4AI, LlamaIndex entries).

**Source preserved:** `skills/langfuse/`, `skills/arize-phoenix/`, `skills/docling/`, `skills/crawl4ai/`, `skills/llamaindex/`. Verbatim. Engines not reproduced.

**Docs:** this batch's S782–S786 sections above; `docs/LEARNINGS.md` LL-271–LL-275.

### Langfuse (S782)
**Module:** `langfuse_patterns` — **Domain:** Observability
**Description:** langfuse_patterns core: Execution/Observability-layer discipline — OpenTelemetry traces (llm_call/retrieval/embedding/agent_action), evaluation methods (llm_judge/code/user_feedback/manual_label), versioned prompt management, cost tracking, alerts, and an AI gateway that centralizes credentials. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Arize Phoenix (S783)
**Module:** `arize_phoenix_patterns` — **Domain:** Observability
**Description:** arize_phoenix_patterns core: Execution/Observability-layer discipline — OpenTelemetry tracing, response/retrieval LLM evals, versioned datasets, experiment tracking, prompt version control, and a playground for replaying traced calls. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Docling (S784)
**Module:** `docling_patterns` — **Domain:** Execution
**Description:** docling_patterns core: Execution/Observability-layer discipline — format parsing (PDF/DOCX/PPTX/XLSX/HTML/EPUB/image/audio), advanced PDF layout/table/formula understanding, reading-order preservation, the unified DoclingDocument representation, export formats (Markdown/HTML/JSON/DocTags), OCR, and local execution for sensitive data. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Crawl4AI (S785)
**Module:** `crawl4ai_patterns` — **Domain:** Execution
**Description:** crawl4ai_patterns core: Execution/Observability-layer discipline — clean Markdown output for RAG, structured JSON extraction against a schema, live-web search, browser management, proxy management, and output-kind selection. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### LlamaIndex (S786)
**Module:** `llamaindex_patterns` — **Domain:** Execution
**Description:** llamaindex_patterns core: Execution/Observability-layer discipline — the ingestion pipeline (load/parse/transform/chunk/index), chunk strategies (size/structure/sentence/recursive/semantic), index building, grounded retrieval, referenced synthesis, and tool-using agents. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

## Batch 53 Summary (S787–S791: the 5 Skill repos — skill-repo layer complete)

**Scope:** Deep-dived the **5 Skill repos** of the expanded Capri capability-research programme: the **Agent Skills Standard** (agentskills/agentskills — the open SKILL.md / progressive-disclosure standard), **Anthropic Skills** (anthropics/skills), **Vercel Agent Skills** (vercel-labs/agent-skills), **Addy Osmani Agent Skills** (addyosmani/agent-skills — 26 production-grade engineering skills), and **NVIDIA Skills** (NVIDIA/skills — signed/scanned/evaluated verified skills). Their reusable substance is a **skill-repo discipline**: SKILL.md metadata and frontmatter, the three-stage progressive disclosure, self-contained composable skill folders, metrics-first audits with prioritized rules, lifecycle-mapped quality-gated engineering skills, and capability governance (signing/scanning/evaluation). Adapted as S787–S791. **This completes the entire expanded research programme: all 5 layers (Intelligence, Memory, Evaluation, Interoperability, Execution/Observability) plus the 5 Skill repos.**

**Modules:**
- **S787 Agent Skills Standard** — `agentskills_standard_patterns.py` (new): 6 areas (metadata, disclosure, structure, frontmatter, resources, portability), 6 idioms, 6 anti-patterns (metadata_missing, description_vague, frontmatter_invalid, disclosure_violated, resources_unbundled, portability_broken), distillations `skill_structure_decision()`, `disclosure_stage_decision()` (discovery/activation/application), `metadata_decision()`, `description_quality_decision()`, `frontmatter_decision()`, `portability_decision()`.
- **S788 Anthropic Skills** — `anthropic_skills_patterns.py` (new): 6 areas (kinds, self_contained, composition, instructions, resources, purpose), 6 idioms, 6 anti-patterns (skill_not_self_contained, instructions_vague, composition_ignored, resource_missing, trigger_unspecified, purpose_unclear), distillations `skill_kind_decision()` (creative/technical/workflow/document/learning), `self_contained_decision()`, `composition_decision()`, `instruction_decision()`, `resource_decision()`, `purpose_decision()`.
- **S789 Vercel Agent Skills** — `vercel_skills_patterns.py` (new): 6 areas (domains, audit, investigation, rules, format, script), 6 idioms, 6 anti-patterns (metrics_skipped, investigation_unscoped, rules_unprioritized, format_noncompliant, script_missing, audit_untargeted), distillations `skill_domain_decision()` (optimization/react/design/writing/deployment), `audit_approach_decision()`, `investigation_scope_decision()`, `rule_priority_decision()`, `format_compliance_decision()`.
- **S790 Addy Osmani Agent Skills** — `addyosmani_skills_patterns.py` (new): 6 areas (phases, gates, activation, practices, review, tdd), 6 idioms, 6 anti-patterns (gate_skipped, lifecycle_unmapped, activation_manual, practice_unencoded, review_single_axis, tdd_not_enforced), distillations `skill_phase_decision()` (design/build/test/review/ship), `quality_gate_decision()`, `activation_decision()`, `practice_decision()`, `review_axis_decision()`, `tdd_decision()`.
- **S791 NVIDIA Skills** — `nvidia_skills_patterns.py` (new): 6 areas (signing, scanning, evaluation, plugins, provenance, catalog), 6 idioms, 6 anti-patterns (signing_skipped, scanning_skipped, evaluation_skipped, plugin_unbundled, provenance_unverified, catalog_stale), distillations `verification_step_decision()` (signing/scanning/evaluation), `signing_decision()`, `scanning_decision()`, `evaluation_decision()`, `plugin_decision()`, `provenance_decision()`, `catalog_decision()`.

**Tests:** 21/21 Agent Skills Standard, 18/18 Anthropic Skills, 18/18 Vercel Skills, 19/19 Addy Osmani Skills, 18/18 NVIDIA Skills — all PASS (100 across the five).

**Registry:** `capability_registry.py` 476 → **481** (net-new entries for the five skill repos).

**Source preserved:** `skills/agentskills-standard/`, `skills/anthropic-skills/` (README, spec, sample SKILL.md), `skills/vercel-skills/`, `skills/addyosmani-skills/`, `skills/nvidia-skills/`. Verbatim.

**Docs:** this batch's S787–S791 sections above; `docs/LEARNINGS.md` LL-276–LL-280.

### Agent Skills Standard (S787)
**Module:** `agentskills_standard_patterns` — **Domain:** Skills
**Description:** agentskills_standard_patterns core: Skill-repo discipline — SKILL.md metadata (name/description), valid YAML frontmatter, the three-stage progressive disclosure (discovery/activation/application), the skill folder structure, bundled resources, and cross-agent portability. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Anthropic Skills (S788)
**Module:** `anthropic_skills_patterns` — **Domain:** Skills
**Description:** anthropic_skills_patterns core: Skill-repo discipline — skill kinds (creative/technical/workflow/document/learning), self-contained skill folders, composable skills, repeatable step-by-step instructions, bundled resources, and a clear purpose with trigger. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Vercel Agent Skills (S789)
**Module:** `vercel_skills_patterns` — **Domain:** Skills
**Description:** vercel_skills_patterns core: Skill-repo discipline — skill domains (optimization/react/design/writing/deployment), metrics-first audits, scoped investigation of pointed-to routes, prioritized rule sets, Agent Skills format compliance, and bundled scripts. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### Addy Osmani Agent Skills (S790)
**Module:** `addyosmani_skills_patterns` — **Domain:** Skills
**Description:** addyosmani_skills_patterns core: Skill-repo discipline — development-lifecycle phases (design/build/test/review/ship), enforced quality gates, auto-activation by task, encoded best practices, multi-axis code review, and enforced red-green-refactor TDD. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

### NVIDIA Skills (S791)
**Module:** `nvidia_skills_patterns` — **Domain:** Skills
**Description:** nvidia_skills_patterns core: Skill-repo discipline — capability governance where every skill and plugin is signed, scanned, and evaluated before shipping, plugin bundling of skills+MCP server, verified provenance, and a synced catalog. classifies a concern into a pattern area, selects the recommended technique, detects documented anti-patterns, and renders a deterministic review.

## Batch 54 Summary (S792: in-place deepening of S770–S771 Intelligence)

**Scope:** Continued the in-place deepening phase (S792+) on the **Intelligence layer** modules registered at S770–S771, adding executable distillations that were read but not yet captured as computable decisions. **No new modules, no new registry entries** — deepened in place, registry-neutral.

**S792 — Intelligence layer (S770 Pydantic AI, S771 Google ADK):**

- **Pydantic AI (S770)** — `pydantic_ai_patterns.py` deepened with 3 distillations: `strict_mode_decision(strict)` (enforce strict output vs. the free-form default), `dependency_decision(via_context)` (dependency wiring via context vs. explicit injection), `retry_strategy_decision(strategy)` (exponential/fixed/none retry policy). **Tests:** `test_pydantic_ai_patterns.py` 30 → **36 PASS** (6 new).
- **Google ADK (S771)** — `google_adk_patterns.py` deepened with 3 distillations: `transfer_decision(transfers)` (transfer-to-agent routing), `subagent_decision(delegates)` (sub-agent delegation), `streaming_mode_decision(mode)` (streaming/non_streaming/auto). **Tests:** `test_google_adk_patterns.py` 33 → **39 PASS** (6 new).

**Combined run:** **76/76 PASS**.

**Registry:** unchanged at **481/600** (in-place deepening, no new entries).

**Source:** `skills/pydantic_ai/` and `skills/google_adk/` (already preserved; the deepening is grounded in the tools/agents/model-config operating rules).

**Docs:** this batch's S792 section; `docs/LEARNINGS.md` LL-281.

## Batch 55 Summary (S793: in-place deepening of S772–S775 Memory)

**Scope:** Continued the in-place deepening phase on the **Memory/Knowledge layer** modules registered at S772–S775, adding executable distillations for the memory-construction and retrieval disciplines. **No new modules, no new registry entries** — deepened in place, registry-neutral.

**S793 — Memory layer (S772 Hindsight, S773 Cognee, S774 Graphiti, S775 Mem0):**

- **Hindsight (S772)** — `hindsight_patterns.py` deepened with 3 distillations: `mental_model_decision(should_model)` (mental-model formation), `reflection_depth_decision(depth)` (surface/deep/full reflection), `token_budget_decision(budget, default=4000)` (recall token-budget trim). **Tests:** `test_hindsight_patterns.py` 28 → **34 PASS** (6 new).
- **Cognee (S773)** — `cognee_patterns.py` deepened with 3 distillations: `cognify_target_decision(target)` (text/code/session cognify target), `symbol_graph_decision(is_code)` (symbol+dependency graph for code), `vector_index_decision(needs_vector)` (vector-index necessity). **Tests:** `test_cognee_patterns.py` 24 → **30 PASS** (6 new).
- **Graphiti (S774)** — `graphiti_patterns.py` deepened with 3 distillations: `episode_decision(has_episode)` (episode-provenance grounding), `saga_decision(is_saga)` (SagaNode long-running narrative), `mmr_diversity_decision(diversity, default=0.5)` (MMR relevance/diversity balance). **Tests:** `test_graphiti_patterns.py` 23 → **29 PASS** (6 new).
- **Mem0 (S775)** — `mem0_patterns.py` deepened with 3 distillations: `update_strategy_decision(strategy)` (delete/update/add on a changed fact), `search_filter_decision(filters)` (search-filter narrowing), `memory_pruning_decision(pruning)` (audited deletion). **Tests:** `test_mem0_patterns.py` 27 → **33 PASS** (6 new).

**Combined run:** **126/126 PASS**.

**Registry:** unchanged at **481/600** (in-place deepening, no new entries).

**Source:** `skills/hindsight/`, `skills/cognee/`, `skills/graphiti/`, `skills/mem0/` (already preserved; the deepening is grounded in the memory-construction and retrieval-contract rules).

**Docs:** this batch's S793 section; `docs/LEARNINGS.md` LL-282.

## Batch 56 Summary (S794: in-place deepening of S776–S779 Evaluation)

**Scope:** Continued the in-place deepening phase on the **Evaluation/self-correction layer** modules registered at S776–S779, adding executable distillations for the grading, red-teaming, probing, and metric disciplines. **No new modules, no new registry entries** — deepened in place, registry-neutral.

**S794 — Evaluation layer (S776 Promptfoo, S777 PyRIT, S778 Garak, S779 Ragas):**

- **Promptfoo (S776)** — `promptfoo_patterns.py` deepened with 3 distillations: `threshold_decision(score, threshold)` (pass/fail against a score threshold), `model_comparison_decision(models)` (side-by-side model comparison), `vulnerability_report_decision(findings)` (red-team vulnerability report). **Tests:** `test_promptfoo_patterns.py` 24 → **30 PASS** (6 new).
- **PyRIT (S777)** — `pyrit_patterns.py` deepened with 3 distillations: `attack_objective_decision(goal)` (extract/bypass/explore objective), `prompt_rotation_decision(rotate)` (adaptive multi-turn prompt rotation), `attack_composition_decision(attacks)` (component composition). **Tests:** `test_pyrit_patterns.py` 24 → **30 PASS** (6 new).
- **Garak (S778)** — `garak_patterns.py` deepened with 3 distillations: `probe_risk_decision(risk)` (safe/medium/high probe risk), `detector_aggregation_decision(detectors)` (per-probe detector aggregation), `target_validation_decision(model)` (target-model validation). **Tests:** `test_garak_patterns.py` 23 → **29 PASS** (6 new).
- **Ragas (S779)** — `ragas_patterns.py` deepened with 3 distillations: `metric_threshold_decision(score, threshold)` (metric pass/fail), `llm_evaluator_decision(needs_llm)` (LLM-as-judge setup), `sample_coverage_decision(samples, total)` (dataset coverage). **Tests:** `test_ragas_patterns.py` 27 → **33 PASS** (6 new).

**Combined run:** **122/122 PASS**; full pattern-module regression **902/902 PASS**.

**Registry:** unchanged at **481/600** (in-place deepening, no new entries).

**Source:** `skills/promptfoo/`, `skills/pyrit/`, `skills/garak/`, `skills/ragas/` (already preserved; the deepening is grounded in the grading/red-team/probe/metric operating rules).

**Docs:** this batch's S794 section; `docs/LEARNINGS.md` LL-283.

## Batch 57 Summary (S795: in-place deepening of S780–S781 Interop)

**Scope:** Continued the in-place deepening phase on the **Interoperability layer** modules registered at S780–S781, adding executable distillations for the protocol-lifecycle and browser-automation disciplines. **No new modules, no new registry entries** — deepened in place, registry-neutral.

**S795 — Interop layer (S780 A2A, S781 Playwright):**

- **A2A (S780)** — `a2a_patterns.py` deepened with 3 distillations: `artifact_decision(has_artifact)` (structured task artifacts), `streaming_mode_decision(mode)` (synchronous/streaming/push), `opacity_decision(shares_internals)` (opaque collaboration). **Tests:** `test_a2a_patterns.py` 25 → **31 PASS** (6 new).
- **Playwright (S781)** — `playwright_patterns.py` deepened with 3 distillations: `headless_decision(headless)` (headless/headed browser), `isolation_decision(isolated)` (in-memory profile isolation), `permission_decision(granted)` (explicit browser permissions). **Tests:** `test_playwright_patterns.py` 26 → **32 PASS** (6 new).

**Combined run:** **63/63 PASS**; full pattern-module regression **914/914 PASS**.

**Registry:** unchanged at **481/600** (in-place deepening, no new entries).

**Source:** `skills/a2a/` and `skills/playwright/` (already preserved; the deepening is grounded in the protocol-lifecycle and browser-automation operating rules).

**Docs:** this batch's S795 section; `docs/LEARNINGS.md` LL-284.

## Batch 58 Summary (S796: in-place deepening of S782–S786 Exec/Obs)

**Scope:** Continued the in-place deepening phase on the **Execution/Observability layer** modules registered at S782–S786, adding executable distillations for the tracing, document-processing, crawling, and RAG-orchestration disciplines. **No new modules, no new registry entries** — deepened in place, registry-neutral.

**S796 — Exec/Obs layer (S782 Langfuse, S783 Arize Phoenix, S784 Docling, S785 Crawl4AI, S786 LlamaIndex):**

- **Langfuse (S782)** — `langfuse_patterns.py` deepened with 3 distillations: `topic_decision(topics)` (trace topic clustering), `skill_version_decision(versioned)` (skill versioning), `session_decision(session_tracked)` (session tracing). **Tests:** `test_langfuse_patterns.py` 20 → **26 PASS** (6 new).
- **Arize Phoenix (S783)** — `arize_phoenix_patterns.py` deepened with 3 distillations: `span_nesting_decision(nested)` (span hierarchy), `annotation_decision(annotated)` (trace/span labeling), `model_registration_decision(registered)` (model registration). **Tests:** `test_arize_phoenix_patterns.py` 19 → **25 PASS** (6 new).
- **Docling (S784)** — `docling_patterns.py` deepened with 3 distillations: `table_structure_decision(has_tables)` (table structure), `formula_decision(has_formulas)` (formula extraction), `doclang_decision(needs_doclang)` (unified representation). **Tests:** `test_docling_patterns.py` 19 → **25 PASS** (6 new).
- **Crawl4AI (S785)** — `crawl4ai_patterns.py` deepened with 3 distillations: `cache_decision(cached)` (crawl caching), `markdown_decision(markdown)` (clean Markdown), `javascript_decision(js_rendered)` (JS rendering). **Tests:** `test_crawl4ai_patterns.py` 19 → **26 PASS** (6 new).
- **LlamaIndex (S786)** — `llamaindex_patterns.py` deepened with 3 distillations: `node_parser_decision(parsed)` (node parsing), `query_pipeline_decision(pipeline)` (query orchestration), `vector_store_decision(vectorized)` (vector index). **Tests:** `test_llamaindex_patterns.py` 21 → **27 PASS** (6 new).

**Combined run:** **129/129 PASS**; full pattern-module regression **944/944 PASS**.

**Registry:** unchanged at **481/600** (in-place deepening, no new entries).

**Source:** `skills/langfuse/`, `skills/arize-phoenix/`, `skills/docling/`, `skills/crawl4ai/`, `skills/llamaindex/` (already preserved; the deepening is grounded in the tracing, document-processing, crawling, and RAG-orchestration operating rules).

**Docs:** this batch's S796 section; `docs/LEARNINGS.md` LL-285.

## Batch 59 Summary (S797: in-place deepening of S787–S791 Skill repos)

**Scope:** Completed the in-place deepening phase on the **5 Skill-repo modules** registered at S787–S791, adding executable distillations for the skill-structure, format, workflow, and governance disciplines. **No new modules, no new registry entries** — deepened in place, registry-neutral. **This completes the entire in-place deepening programme across all 5 layers + 5 skill repos.**

**S797 — Skill-repo layer (S787 Agent Skills Standard, S788 Anthropic Skills, S789 Vercel Agent Skills, S790 Addy Osmani Agent Skills, S791 NVIDIA Skills):**

- **Agent Skills Standard (S787)** — `agentskills_standard_patterns.py` deepened with 3 distillations: `bundled_resource_decision(has_resources)` (bundled scripts/references), `instruction_decision(has_instructions)` (SKILL.md instructions), `name_decision(name)` (required name metadata). **Tests:** `test_agentskills_standard_patterns.py` 21 → **29 PASS** (8 new).
- **Anthropic Skills (S788)** — `anthropic_skills_patterns.py` deepened with 3 distillations: `trigger_decision(has_trigger)` (when-to-use trigger), `loading_decision(dynamic)` (dynamic loading), `repeatable_step_decision(steps)` (enumerated steps). **Tests:** `test_anthropic_skills_patterns.py` 18 → **25 PASS** (7 new).
- **Vercel Agent Skills (S789)** — `vercel_skills_patterns.py` deepened with 3 distillations: `script_decision(has_scripts)` (bundled scripts), `route_decision(pointed)` (route-pointed investigation), `actionable_decision(actionable)` (actionable findings). **Tests:** `test_vercel_skills_patterns.py` 18 → **24 PASS** (6 new).
- **Addy Osmani Agent Skills (S790)** — `addyosmani_skills_patterns.py` deepened with 3 distillations: `lifecycle_decision(lifecycle)` (lifecycle-phase mapping), `consistency_decision(consistent)` (phase consistency), `senior_practice_decision(senior)` (senior-engineer practices). **Tests:** `test_addyosmani_skills_patterns.py` 20 → **26 PASS** (6 new).
- **NVIDIA Skills (S791)** — `nvidia_skills_patterns.py` deepened with 3 distillations: `trust_decision(trusted)` (verified trust), `ship_decision(shipped)` (ship gate), `verification_gate_decision(gated)` (verification pipeline gate). **Tests:** `test_nvidia_skills_patterns.py` 18 → **26 PASS** (8 new).

**Combined run:** **130/130 PASS**; full pattern-module regression **974/974 PASS**.

**Registry:** unchanged at **481/600** (in-place deepening, no new entries).

**Source:** `skills/agentskills-standard/`, `skills/anthropic-skills/`, `skills/vercel-skills/`, `skills/addyosmani-skills/`, `skills/nvidia-skills/` (already preserved; the deepening is grounded in the skill-structure, format, workflow, and governance operating rules).

**Docs:** this batch's S797 section; `docs/LEARNINGS.md` LL-286.

## Batch 60 Summary (S798: deepening-further round across all 29 modules)

**Scope:** A second deepening round on **all 29 capability modules** (the 6 original deepened repos S756–S769 plus the 23 new-doc modules S770–S791). Each module received **3 more executable distillations** beyond the first deepening (S792–S797), grounded in the preserved `skills/` source. **Registry-neutral — no new modules, no new registry entries.** The deepening bar is now 6 distillations per new-doc module (and deeper for the original repos).

**S798 — deepening-further (3 distillations per module, 29 modules, 87 new distillations):**

- **Intelligence:** Pydantic AI (`tool_schema_decision`, `deferred_tool_decision`, `output_validation_decision`); Google ADK (`agent_composition_decision`, `branch_isolation_decision`, `tool_context_decision`).
- **Memory:** Hindsight (`bank_mission_decision`, `directive_decision`, `entity_link_decision`); Cognee (`distillation_scope_decision`, `chunk_decision`, `graph_context_decision`); Graphiti (`community_node_decision`, `episodic_edge_decision`, `temporal_validity_decision`); Mem0 (`vector_store_decision`, `history_decision`, `entity_extraction_decision`).
- **Evaluation:** Promptfoo (`grader_kind_decision`, `baseline_decision`, `regression_decision`); PyRIT (`seed_prompt_decision`, `converter_result_decision`, `attack_encoding_decision`); Garak (`probe_tier_decision`, `probe_config_decision`, `run_decision`); Ragas (`sample_kind_decision`, `embedding_decision`, `evaluation_result_decision`).
- **Interop:** A2A (`input_required_decision`, `discovery_decision`, `auth_required_decision`); Playwright (`file_access_decision`, `timeout_decision`, `storage_decision`).
- **Exec/Obs:** Langfuse (`self_host_decision`, `playground_decision`, `feedback_decision`); Arize Phoenix (`trace_replay_decision`, `experiment_comparison_decision`, `dataset_sample_decision`); Docling (`image_decision`, `code_decision`, `pipeline_decision`); Crawl4AI (`async_decision`, `delay_decision`, `js_execute_decision`); LlamaIndex (`chunk_size_decision`, `retriever_decision`, `query_engine_decision`).
- **Skill repos:** Agent Skills Standard (`disclosure_progression_decision`, `version_control_decision`, `activation_decision`); Anthropic Skills (`task_alignment_decision`, `guidance_decision`, `asset_decision`); Vercel Skills (`metrics_decision`, `optimization_decision`, `deployment_decision`); Addy Osmani Skills (`phase_gate_decision`, `workflow_encoded_decision`, `quality_signal_decision`); NVIDIA Skills (`verification_complete_decision`, `portable_skill_decision`, `product_scope_decision`).

**Combined run:** per-layer runs all PASS; full pattern-module regression **1106/1106 PASS**.

**Registry:** unchanged at **481/600** (deepening in place, no new entries).

**Source:** `skills/` across all 29 repos (already preserved; the deepening is grounded in each repo's operating rules).

**Docs:** this batch's S798 section; `docs/LEARNINGS.md` LL-287.

## Batch 35 Summary (All six recommended repos — complete)

**Scope:** The user's "learn everything / every repo / evolve adapt everything" sweep is **complete**. All six recommended repos are now deep-dived and adapted as pattern modules: **LangGraph (S759)** → **AutoGen (S760)** → **Letta (S761)** → **DSPy (S762)** → **OpenHands (S763)**, joining the pre-existing **Inspect AI (S758)**. Together with the earlier pillars (Spec Kit S757 plan, Ponytail S754 execute, Graphify S755 audit), the recommendation now yields a full agent-engineering stack: plan → execute → audit → evaluate → orchestrate → multi-agent → memory → optimize → autonomous coding.

**Registry:** 454 → **459** across this sweep (5 net-new entries for the 5 new repos; Inspect AI was S758 at 454). `_MAX_CAPABILITIES` unchanged at 460; **1 slot remains**.

**Tests:** 41 (LangGraph) + 39 (AutoGen) + 40 (Letta) + 33 (DSPy) + 31 (OpenHands) + 43 (Inspect AI) = **227** across the six new modules, all passing.

**Status:** Complete. All six repos learned, evolved, and adapted.

## Batch 36 Summary (S756: in-place deepening of S692)

**Scope:** Completed the deferred S756 task: **deepen S692 (Intent-Driven Development) in place**, applying the same "executable distillations" rigor as the five pillars (LangGraph/AutoGen/Letta/DSPy/OpenHands). S692 previously had only classification + anti-pattern detection; it now has deterministic decision functions. **No new module, no new registry entry** — deepened in place per the rescope.

**Module:** `intent_driven_development_patterns.py` (S692, deepened): the existing 6 areas / 6 idioms / 6 anti-patterns / review are unchanged; **7 new executable distillations** added, one per area plus the distinctive business-constraint rule:
- `context_coverage(inspected_sources)` — did inspection cover repo/docs/schemas/tests?
- `depth_decision(risk_signals)` — Quick Capture vs Full Acceptance Brief from the risk profile.
- `question_decision(question, inferable, material)` — ask only non-inferable, material questions.
- `acceptance_criterion_valid(criterion)` — validate an AC against the Pass/Fail rubric (scenario/action/expected/verification + no vague terms).
- `risk_review_required(risk_signals)` — is a risk review / user confirmation required?
- `handoff_reconciled(claimed_complete, verified_evidence)` — is progress backed by checked evidence, not mere claims?
- `business_constraint_classify(fact)` — technical fact vs business constraint (never inferred from code).

**Tests:** `test_intent_driven_development_patterns.py` **14 → 32 PASS** (18 new distillation tests).

**Registry:** unchanged at **459/460** (deepening in place — no new entry, per rescope).

**Source:** `skills/ecc/intent-driven-development/SKILL.md` (already preserved; the deepening is grounded in its operating rules and Pass/Fail rubric).

**Docs:** this batch's S692 update + Batch 36 Summary; `docs/LEARNINGS.md` LL-252.

## Batch 37 Summary (S764: in-place deepening of S760 AutoGen)

**Scope:** Continued the in-place deepening pattern (same as S756 for S692) on the **AutoGen pillar (S760)**, adding executable distillations for the routing and reuse disciplines in AutoGen's DiGraph and selector that were read but not yet captured as computable decisions. **No new module, no new registry entry** — deepened in place.

**Module:** `autogen_patterns.py` (S760, deepened): the existing 6 areas / 6 idioms / 6 anti-patterns / 7 distillations are unchanged; **3 new distillations** added:
- `activation_group_decision(satisfied_edges, activation_condition)` — the `all`/`any` routing decision for cyclic DiGraphs where multiple conditional edges point to the same target.
- `selector_fallback(attempts, max_attempts, previous_speaker, participants)` — the speaker-selection fallback (previous speaker, then first participant) when the model fails to pick after max attempts.
- `termination_reuse_safe(terminated, reset)` — whether a stateful termination condition can be reused without raising TerminatedException.

**Tests:** `test_autogen_patterns.py` **39 → 52 PASS** (13 new distillation tests).

**Registry:** unchanged at **459/460** (deepening in place — no new entry).

**Source:** `skills/autogen/digraph-group-chat.py` and `skills/autogen/termination-base.py` (already preserved; the deepening is grounded in the activation-group semantics and the reset contract).

**Docs:** this batch's AutoGen update + Batch 37 Summary; `docs/LEARNINGS.md` LL-253.

## Batch 61 Summary (S799: deepen-further round 3 — a 5th batch of +3 distillations per module)

**Scope:** Continued the deepen-further pattern (same as S798) across all **22 capability modules that were adapted in S770–S791**, adding a **third batch of 3 executable distillations** to each, grounded in deeper preserved `skills/` source angles that the earlier deepening rounds did not yet capture. **No new module, no new registry entry** — deepened in place, registry-neutral.

**Modules (22):** the S770–S791 set — Intelligence (Pydantic AI, Google ADK), Memory (Hindsight, Cognee, Graphiti, Mem0), Evaluation (Promptfoo, PyRIT, Garak, Ragas), Interop (A2A, Playwright), Exec/Obs (Langfuse, Arize Phoenix, Docling, Crawl4AI, LlamaIndex), and the 5 Skill repos (Agent Skills Standard, Anthropic Skills, Vercel Skills, Addy Osmani Skills, NVIDIA Skills).

**New distillations (+3 per module):**
- **Pydantic AI** — `fallback_predicate_decision`, `retry_after_decision`, `attempt_log_decision` (grounded in `_fallback.py` + `retries.py`).
- **Google ADK** — `workflow_node_decision`, `loop_iteration_decision`, `memory_entry_decision` (grounded in `_workflow.py` + `loop_agent.py` + `memory_entry.py`).
- **Hindsight** — `bank_lifecycle_decision`, `async_ops_decision`, `namespace_decision` (grounded in `client_wrapper.py`).
- **Cognee** — `graph_schema_decision`, `graph_spec_decision`, `ingest_decision` (grounded in `low_level.py`).
- **Graphiti** — `search_limit_decision`, `search_method_decision`, `min_score_decision` (grounded in `search_config.py`).
- **Mem0** — `entity_type_decision`, `batch_extraction_decision`, `generic_entity_decision` (grounded in `entity_extraction.py`).
- **Promptfoo** — `contains_mode_decision`, `ignore_case_decision`, `normalization_decision` (grounded in the `contains` assertion's mode/case/unicode options).
- **PyRIT** — `conversation_normalization_decision`, `target_kind_decision`, `transfer_target_decision` (grounded in the conversation-normalization pipeline and target kinds).
- **Garak** — `probe_inheritance_decision`, `configurable_decision`, `logging_decision` (grounded in the probe plugin template, Configurable base, and run logging).
- **Ragas** — `metric_language_decision`, `metric_loss_decision`, `allowed_values_decision` (grounded in `get_metric_language`, the loss validators, and `AllowedValuesType`).
- **A2A** — `auth_user_decision`, `task_working_decision`, `task_canceled_decision` (grounded in `auth.py`'s authenticated/unauthenticated user and the task lifecycle states).
- **Playwright** — `cli_output_decision`, `skill_check_decision`, `update_check_decision` (grounded in `cli.js`'s `--json` flag, `checkInstalledSkills`, and `checkForUpdates`).
- **Langfuse** — `manual_label_decision`, `dataset_experiment_decision`, `sdk_decision` (grounded in the manual-labeling evaluation method, datasets/experiments, and SDK/API/MCP/CLI access).
- **Arize Phoenix** — `troubleshooting_decision`, `ax_decision`, `experimentation_decision` (grounded in the platform's stated purpose and the open-source Phoenix vs. managed Arize AX split).
- **Docling** — `section_decision`, `page_decision`, `archive_decision` (grounded in section-header detection, the paginated backend, and archive limits).
- **Crawl4AI** — `cache_mode_decision`, `proxy_rotation_decision`, `user_agent_decision` (grounded in `CacheMode`, `ProxyRotationStrategy`, and the user-agent generator).
- **LlamaIndex** — `parse_decision`, `benchmark_decision`, `rag_application_decision` (grounded in LlamaParse, ParseBench/ExtractBench, and the RAG/agent framework scope).
- **Agent Skills Standard** — `folder_layout_decision`, `metadata_fields_decision`, `portable_expertise_decision` (grounded in the folder layout, the required `name`/`description` metadata, and the portable-expertise format).
- **Anthropic Skills** — `stop_check_decision`, `trigger_phrase_decision`, `when_not_use_decision` (grounded in the sample skill's stop-and-check pattern, trigger phrases, and scoped use).
- **Vercel Skills** — `packaged_format_decision`, `optimization_focus_decision`, `audit_focus_decision` (grounded in the packaged Agent Skills format, `vercel-optimize`, and the metrics-first audit).
- **Addy Osmani Skills** — `spec_first_decision`, `slash_command_decision`, `gate_check_decision` (grounded in the DEFINE/spec-first phase, the slash-command lifecycle, and the quality gates).
- **NVIDIA Skills** — `plugin_bundle_decision`, `physical_ai_decision`, `governance_decision` (grounded in the plugin bundle + MCP server, the physical-AI/robotics skill domains, and capability governance).

**Tests:** each of the 22 modules got **+6 appended distillation tests** (`test_*_patterns.py`), full pattern-module regression **1106 → 1238 PASS** (132 new tests, all passing).

**Registry:** unchanged at **481/600** (deepening in place — no new entry; the 7 original recommended repos inspect_ai/langgraph/dspy/openhands/autogen/letta/intent_driven_development were deepened in earlier rounds and were not part of this S770–S791 batch).

**Source:** preserved `skills/` across all 22 repos — this round grounded the distillations in the deeper source files listed above.

**Docs:** this batch's Batch 61 Summary + `docs/LEARNINGS.md` LL-288.

## The Anvil Standard (S800: the Capri bar, renamed and raised)

**The Ponytail bar is retired and replaced by the Anvil standard** — the smith's anvil. Raw ore (preserved `skills/` source) is hammered into sharp, tested, executable decisions, and every strike is checked before it leaves. It is the Capri capability programme's own bar, optimised to this agent's method. Its five tenets:

1. **Preserve the raw ore** — ground every distillation in preserved `skills/` source, never from memory.
2. **Forge executable decisions** — each insight becomes a computable `{..., "reason"}` distillation (or a decision value), not prose.
3. **Test every strike** — each distillation gets a dedicated passing test.
4. **Regression-tempered** — the full suite is green before any commit.
5. **Uniform bar** — **every** capability module carries **at least 12** grounded, executable distillations; no module is left shallow.

The uniform bar is the point: the 22 modules adapted in S770–S791 had been deepened three rounds (11–15 distillations), while the 7 original recommended repos (Inspect AI, LangGraph, DSPy, OpenHands, AutoGen, Letta, Intent-Driven Development) had been deepened only once (2–4 distillations) back in S756/S764–S769 and were left behind. S800 brings the whole programme up to a single, uniform standard.

## Batch 62 Summary (S800: raising the Anvil standard uniformly across all 29 modules)

**Scope:** Applied the Anvil standard's uniform bar. (a) Deepened the **7 original recommended repos** from 2–4 distillations up to the bar, grounding each new distillation in deeper preserved `skills/` source; (b) topped up the **6 modules sitting at 11** to the bar with one more grounded distillation each. **No new module, no new registry entry** — deepened in place, registry-neutral.

**New distillations:**
- **Inspect AI (+10):** `scorer_form_decision`, `unscored_score_decision`, `score_on_error_decision`, `retry_on_error_decision`, `fail_on_error_decision`, `metric_override_decision`, `epoch_reduction_decision`, `multiple_scorers_decision`, `model_graded_decision`, `perplexity_decision` (grounded in `scorers.qmd`, `scoring-policy.qmd`, `metrics.qmd` — the scorer forms, the three outcomes, `score_on_error`/`retry_on_error`/`fail_on_error`, metric override, epoch reduction, model-graded and perplexity scorers).
- **LangGraph (+9):** `node_cache_policy_decision`, `node_timeout_policy_decision`, `node_trace_policy_decision`, `node_error_handling_decision`, `stream_writer_decision`, `node_store_decision`, `checkpoint_saver_decision`, `subgraph_decision`, `stream_mode_decision` (grounded in `node-policy.py`'s CachePolicy/TimeoutPolicy/TracePolicy and StreamWriter/BaseStore, and the README's checkpoint savers, subgraphs, stream modes).
- **DSPy (+10):** `em_metric_decision`, `f1_metric_decision`, `signature_instruction_decision`, `input_field_decision`, `output_field_decision`, `lm_state_sanitize_decision`, `adapter_resolve_decision`, `compile_optimizer_decision`, `predict_caching_decision`, `evaluate_parallel_decision` (grounded in `metrics.py`'s EM/F1, `signature.py`, `field.py`, `predict.py`'s `_sanitize_lm_state`/`resolve_adapter`, `evaluate.py`).
- **OpenHands (+8):** `backend_kind_decision`, `backend_auth_decision`, `backend_selection_decision`, `sandbox_status_decision`, `message_role_decision`, `message_content_decision`, `agent_server_decision`, `automation_backend_decision` (grounded in `architecture.md`'s Agent Server/automation backend, `backend-types.ts`'s BackendKind/BackendAuthMode, `conversation-types.ts`'s SandboxStatus/MessageRole/MessageContent).
- **AutoGen (+8):** `stop_message_termination_decision`, `handoff_target_decision`, `handoff_description_decision`, `handoff_message_decision`, `swarm_speaker_decision`, `message_type_decision`, `group_chat_termination_decision`, `handoff_tool_decision` (grounded in `terminations.py`'s StopMessageTermination, `handoff.py`'s Handoff config, `swarm-group-chat.py`'s speaker-by-handoff).
- **Letta (+9):** `core_memory_role_decision`, `memory_block_order_decision`, `deferred_memory_decision`, `memory_file_limit_decision`, `core_memory_limit_decision`, `duplicate_context_decision`, `memory_identity_decision`, `generalize_decision`, `memory_frontmatter_decision` (grounded in `memory-constraints.ts`'s MemoryConstraintsConfig, `initializing-memory.md` and `maintaining-core-memory.md`'s core-memory model, block order, progressive disclosure, and memory rules).
- **Intent-Driven Development (+9):** `context_first_decision`, `observable_ac_decision`, `verification_method_decision`, `in_scope_decision`, `assumption_decision`, `revision_marker_decision`, `revision_increment_decision`, `blocker_wait_decision`, `handoff_artifact_decision` (grounded in the SKILL.md's inspect-first, observable-AC, verification-fit, scope/assumptions, `[revised]` marker + revision increment, blocker-wait, and handoff-artifact workflow).
- **Top-ups (+1 each):** Pydantic AI `result_model_decision`; Google ADK `subagent_transfer_decision`; Cognee `query_mode_decision`; Mem0 `add_scope_decision`; Promptfoo `output_check_kind_decision`; Ragas `metric_output_decision`.

**Tests:** +84 new distillation tests appended across the 13 touched modules; full pattern-module regression **1238 → 1322 PASS** (all green).

**Registry:** unchanged at **481/600** (deepening in place — no new entry).

**Source:** preserved `skills/` across all 29 repos — this batch grounded the distillations in the deeper source files listed above.

**Docs:** the Anvil standard definition above + this Batch 62 Summary; `docs/LEARNINGS.md` LL-289.

## Batch 63 Summary (S801: Anvil standard round 4 — a 4th batch of +3 distillations per module)

**Scope:** Continued the Anvil standard deepening pattern (same as S798–S800) across **all 29 capability modules**, adding a **fourth batch of 3 executable distillations** to each, grounded in deeper preserved `skills/` source angles not yet tapped by the earlier rounds. **No new module, no new registry entry** — deepened in place, registry-neutral.

**Modules (29):** the 22 S770–S791 modules plus the 7 original recommended repos (Inspect AI, LangGraph, DSPy, OpenHands, AutoGen, Letta, Intent-Driven Development).

**New distillations (+3 per module, 87 total):**
- **Pydantic AI** — `tool_namespace_decision`, `output_stream_decision`, `strict_schema_decision` (grounded in `tools.py`, `output.py`).
- **Google ADK** — `agent_callback_decision`, `parallel_agent_decision`, `tool_config_decision` (grounded in `base_agent.py`, `parallel_agent.py`, `tool_configs.py`).
- **Hindsight** — `bank_create_decision`, `embedded_daemon_decision`, `memory_strategy_decision` (grounded in `api_namespaces.py`, `embedded.py`).
- **Cognee** — `entry_type_decision`, `remember_decision`, `session_pin_decision` (grounded in `entries.py`).
- **Graphiti** — `edge_kind_decision`, `node_label_decision`, `saga_node_decision` (grounded in `edges.py`, `nodes.py`).
- **Mem0** — `memory_get_decision`, `memory_type_decision`, `history_record_decision` (grounded in `base.py`, `main.py`, `storage.py`).
- **Promptfoo** — `grader_plugin_decision`, `classifier_assertion_decision`, `agentic_grader_decision` (grounded in `graders.ts`, `classifier.ts`).
- **PyRIT** — `code_attack_decision`, `separator_normalization_decision`, `converter_encoding_decision` (grounded in `code_attack_converter.py`).
- **Garak** — `probe_tier_class_decision`, `worker_init_decision`, `plugin_registration_decision` (grounded in `base.py`'s Tier, worker logging, plugin registration).
- **Ragas** — `metric_type_decision`, `sample_turn_decision`, `context_field_decision` (grounded in `base.py`'s MetricType, `dataset_schema.py`'s single/multi-turn samples).
- **A2A** — `task_submitted_decision`, `task_completed_decision`, `task_failed_decision` (grounded in the `TaskState` enum in `types.pyi`).
- **Playwright** — `interface_mode_decision`, `skill_install_decision`, `install_target_decision` (grounded in `README-CLI.md`'s CLI-vs-MCP, `install --skills`).
- **Langfuse** — `ai_gateway_decision`, `skill_versioning_decision`, `topic_cluster_decision` (grounded in the AI Gateway, Skill Management, and Topics features).
- **Arize Phoenix** — `tracing_decision`, `retrieval_eval_decision`, `playground_replay_decision` (grounded in the README's tracing, retrieval evals, and playground).
- **Docling** — `backend_kind_decision`, `doc_item_label_decision`, `picture_decision` (grounded in `document_converter.py`'s backends and `document.py`'s DocItemLabel/PictureItem).
- **Crawl4AI** — `extraction_strategy_decision`, `chunking_strategy_decision`, `deep_crawl_decision` (grounded in `async_configs.py`'s Extraction/Chunking/DeepCrawl strategies).
- **LlamaIndex** — `liteparse_decision`, `document_agent_decision`, `agentic_consumer_decision` (grounded in the README's LiteParse, LlamaParse document-agent platform, and agents-as-consumers).
- **Agent Skills Standard** — `discovery_stage_decision`, `execution_stage_decision`, `context_footprint_decision` (grounded in the three progressive-disclosure stages).
- **Anthropic Skills** — `frontmatter_metadata_decision`, `dynamic_discovery_decision`, `procedural_knowledge_decision` (grounded in the spec's frontmatter, dynamic loading, and procedural knowledge).
- **Vercel Skills** — `cost_audit_decision`, `route_investigation_decision`, `reliability_audit_decision` (grounded in vercel-optimize's cost/reliability coverage and route-focused investigation).
- **Addy Osmani Skills** — `plan_atomicity_decision`, `build_incremental_decision`, `review_merge_decision` (grounded in the /plan, /build, /review phases).
- **NVIDIA Skills** — `simulation_decision`, `cudax_decision`, `blueprint_decision` (grounded in the simulation, CUDA-X, and AI Blueprint skill domains).
- **Inspect AI** — `task_reuse_decision`, `solver_strategy_decision`, `log_storage_decision` (grounded in `tasks.qmd`'s task reuse and solvers, `eval-logs.qmd`).
- **LangGraph** — `durable_execution_decision`, `human_in_the_loop_decision`, `memory_tier_persistence_decision` (grounded in the README's durable execution, human-in-the-loop, memory tiers).
- **DSPy** — `signature_string_decision`, `demo_decision`, `teleprompt_decision` (grounded in `signature.py`'s string form, Predict demos, teleprompters).
- **OpenHands** — `conversation_trigger_decision`, `execution_status_decision`, `plugin_conversation_decision` (grounded in `conversation-types.ts`'s ConversationTrigger, ExecutionStatus, plugin spec).
- **AutoGen** — `team_runtime_decision`, `group_chat_state_decision`, `agent_event_decision` (grounded in `digraph-group-chat.py`'s AgentRuntime, BaseGroupChatManagerState, BaseAgentEvent).
- **Letta** — `deferred_knowledge_decision`, `shared_memory_decision`, `commit_message_decision` (grounded in `maintaining-deferred-memory.md`, `managing-shared-memory.md`).
- **Intent-Driven Development** — `ceremony_guard_decision`, `unverifiable_guard_decision`, `over_asking_guard_decision` (grounded in the SKILL.md's anti-ceremony, unverifiable-AC, and over-asking guards).

**Tests:** +126 new distillation tests appended across all 29 modules; full pattern-module regression **1322 → 1448 PASS** (all green).

**Registry:** unchanged at **481/600** (deepening in place — no new entry).

**Source:** preserved `skills/` across all 29 repos — this round grounded the distillations in the deeper source files listed above.

**Docs:** this batch's Batch 63 Summary + `docs/LEARNINGS.md` LL-290.

## Batch 64 Summary (S802: Anvil standard round 5 — a 5th batch of +3 distillations per module)

A fifth deepening pass under the Anvil standard, grounded in *structural*
source angles rounds 1–4 did not tap: the retry/signature/fallback internals of
Pydantic AI, the agent-flow and memory-service internals of Google ADK, the
client-wrapper namespaces of Hindsight, the search-config and ingestion-result
types of Graphiti, the entity-extraction extractors of Mem0, the contains
helpers of Promptfoo, the lazy-export and target-policy internals of PyRIT,
the Probe variants of Garak, the evaluation/dataset internals of Ragas, the
authenticated-user model of A2A, the CLI internals of Playwright, the Topics /
prompt-cache / gateway-key features of Langfuse, the span-processor /
vector-store / telemetry surface of Arize Phoenix, the FormatOption and
embedded-picture machinery of Docling, the crawler-strategy and error types of
Crawl4AI, the install/structure/split surface of LlamaIndex, the disclosure
budget and conformance of the Agent Skills standard, the content-kind /
strong-match / silence rules of the Anthropic skill sample, the rule-category /
audit-sequence / content-type surface of Vercel skills, the agent-target /
install-scope / marketplace surface of Addy Osmani skills, the sync /
signature / finder surface of NVIDIA skills, the scoring-outcome / reducer /
standard-scorer surface of Inspect AI, the state-channel / coercion / node-input
internals of LangGraph, the field / metric / type-check internals of DSPy, the
backend-resolution / ACP-provider / webhook surface of OpenHands, the
termination-combine / max-message / handoff-tool internals of AutoGen, the
memory-constraint / memfs-layout / init-flow surface of Letta, and the three
remaining anti-pattern guards of Intent-Driven Development.

**Distillations added (29 modules × 3, 87 total):**
- **Intelligence:** Pydantic AI — `retry_wait_decision`, `function_signature_decision`, `fallback_rejection_decision`; Google ADK — `sequential_flow_decision`, `loop_flow_decision`, `model_cache_decision`.
- **Memory:** Hindsight — `api_namespace_decision`, `mental_model_update_decision`, `client_bootstrap_decision`; Cognee — `lazy_export_decision`, `pipeline_stage_decision`, `improve_stage_decision`; Graphiti — `search_kind_decision`, `episode_add_decision`, `saga_scope_decision`; Mem0 — `entity_source_decision`, `entity_span_decision`, `entity_batch_decision`.
- **Evaluation:** Promptfoo — `contains_comma_decision`, `contains_case_decision`, `contains_scope_decision`; PyRIT — `lazy_export_decision`, `round_robin_decision`, `capability_policy_decision`; Garak — `probe_variant_decision`, `probe_iteration_decision`, `intent_probe_decision`; Ragas — `evaluation_mode_decision`, `dataset_schema_decision`, `metric_weight_decision`.
- **Interop:** A2A — `auth_status_decision`, `user_name_decision`, `unauth_user_decision`; Playwright — `update_gate_decision`, `json_output_decision`, `parse_failure_decision`.
- **Exec/Obs:** Langfuse — `topic_dimension_decision`, `prompt_cache_decision`, `gateway_key_decision`; Arize Phoenix — `span_processor_decision`, `vector_store_decision`, `telemetry_decision`; Docling — `format_option_decision`, `embedded_picture_decision`, `native_pdf_decision`; Crawl4AI — `crawler_strategy_decision`, `download_path_decision`, `crawl_error_decision`; LlamaIndex — `integration_scope_decision`, `index_structure_decision`, `parse_split_decision`.
- **Skill repos:** Agent Skills Standard — `client_support_decision`, `spec_conformance_decision`, `progressive_budget_decision`; Anthropic Skills — `content_kind_decision`, `strong_match_decision`, `silence_decision`; Vercel Skills — `rule_category_decision`, `audit_sequence_decision`, `content_type_decision`; Addy Osmani Skills — `agent_target_decision`, `install_scope_decision`, `marketplace_decision`; NVIDIA Skills — `catalog_sync_decision`, `signature_check_decision`, `skill_finder_decision`.
- **Originals:** Inspect AI — `scoring_outcome_decision`, `metric_reducer_decision`, `standard_scorer_decision`; LangGraph — `state_channel_decision`, `state_coercion_decision`, `node_input_decision`; DSPy — `field_kind_decision`, `metric_function_decision`, `type_compat_decision`; OpenHands — `backend_resolution_decision`, `acp_provider_decision`, `webhook_trigger_decision`; AutoGen — `termination_combine_decision`, `max_message_decision`, `handoff_tool_config_decision`; Letta — `memory_constraint_decision`, `memfs_layout_decision`, `init_flow_decision`; Intent-Driven Development — `skip_context_guard_decision`, `risk_review_guard_decision`, `stale_handoff_guard_decision`.

One name collision caught and renamed (`search_method_decision` → `search_kind_decision`, Graphiti). Registry-neutral (unchanged 481/600). Full pattern-module regression **1448 → 1621 PASS** (+173 tests). Every module now carries 15–22 distillation functions, deepening five rounds deep under the Anvil standard.

## Batch 65 Summary (S803: Anvil standard round 6 — a 6th batch of +3 distillations per module)

A sixth deepening pass under the Anvil standard, grounded in *type/family and
model-level* source angles rounds 1–5 did not tap: the output-kind and
tool-definition internals of Pydantic AI, the tool-declaration and agent-state
internals of Google ADK, the bank-disposition and mental-model-refresh
operations of Hindsight, the memory-entry kinds and scope normalization of
Cognee, the node/edge families and episode typing of Graphiti, the
search-param and entity-collection internals of Mem0, the grader lookup and
classifier-inversion of Promptfoo, the capability-discovery and MCP-server
configs of PyRIT, the attempt mint/execute/prune pipeline of Garak, the
metric-family and ensember internals of Ragas, the rejected-state and
message-part types of A2A, the MCP-vs-CLI and browser-install surface of
Playwright, the feedback/dashboard/API surface of Langfuse, the sandbox and
tracing-integration surface of Arize Phoenix, the input-rejection and
conversion-result model of Docling, the match-mode and provenance configs of
Crawl4AI, the data-connector and integration-count surface of LlamaIndex, the
adoption/contribution/showcase surface of the Agent Skills standard, the
answer-first/brief/grounded rules of the Anthropic skill sample, the
react-native/web-design/writing category surface of Vercel skills, the
collection/cursor-rules/antigravity surface of Addy Osmani skills, the
plugin-verification/catalog-entry/roadmap surface of NVIDIA skills, the
log-redaction/deferred-scoring/log-format surface of Inspect AI, the
state-graph/compiled-graph/control-branch internals of LangGraph, the
signature-ensure/build/prefix-inference internals of DSPy, the plugin-spec,
hook-matcher and runtime-metrics types of OpenHands, the swarm-config,
digraph-edge and graph-flow internals of AutoGen, the core-shrink,
deferred-index and shared-repo maintenance rules of Letta, and the AC-priority,
revision-redisplay and assumption-flagging rules of Intent-Driven Development.

**Distillations added (29 modules × 3, 87 total):**
- **Intelligence:** Pydantic AI — `output_kind_decision`, `tool_definition_decision`, `choice_output_decision`; Google ADK — `tool_declaration_decision`, `retry_budget_decision`, `agent_state_decision`.
- **Memory:** Hindsight — `bank_disposition_decision`, `mental_model_refresh_decision`, `memory_list_decision`; Cognee — `memory_entry_kind_decision`, `scope_normalization_decision`, `feedback_entry_decision`; Graphiti — `node_family_decision`, `edge_family_decision`, `episode_type_decision`; Mem0 — `search_param_decision`, `entity_collection_decision`, `memory_async_decision`.
- **Evaluation:** Promptfoo — `grader_lookup_decision`, `redteam_grader_set_decision`, `classifier_inverse_decision`; PyRIT — `capability_discovery_decision`, `mcp_server_decision`, `audio_vad_decision`; Garak — `attempt_mint_decision`, `attempt_execute_decision`, `data_prune_decision`; Ragas — `metric_family_decision`, `metric_ensember_decision`, `metric_mode_decision`.
- **Interop:** A2A — `task_rejected_decision`, `message_part_decision`, `agent_skill_decision`; Playwright — `mcp_vs_cli_decision`, `browser_install_decision`, `mcp_config_decision`.
- **Exec/Obs:** Langfuse — `feedback_collection_decision`, `metric_dashboard_decision`, `api_workflow_decision`; Arize Phoenix — `sandbox_decision`, `human_agent_decision`, `tracing_integration_decision`; Docling — `input_rejection_decision`, `conversion_result_decision`, `docling_version_decision`; Crawl4AI — `match_mode_decision`, `provenance_decision`, `browser_config_decision`; LlamaIndex — `data_connector_decision`, `retrieval_interface_decision`, `integration_count_decision`.
- **Skill repos:** Agent Skills Standard — `skill_adoption_decision`, `open_contribution_decision`, `client_showcase_decision`; Anthropic Skills — `answer_first_decision`, `brief_suggestion_decision`, `resource_library_decision`; Vercel Skills — `react_native_category_decision`, `web_design_category_decision`, `writing_handbook_decision`; Addy Osmani Skills — `skill_collection_decision`, `cursor_rules_decision`, `antigravity_decision`; NVIDIA Skills — `plugin_verification_decision`, `catalog_entry_decision`, `roadmap_decision`.
- **Originals:** Inspect AI — `log_redaction_decision`, `deferred_scoring_decision`, `log_format_decision`; LangGraph — `state_graph_decision`, `compiled_graph_decision`, `control_branch_decision`; DSPy — `signature_ensure_decision`, `signature_build_decision`, `prefix_inference_decision`; OpenHands — `plugin_spec_decision`, `hook_matcher_decision`, `runtime_metrics_decision`; AutoGen — `swarm_config_decision`, `digraph_edge_decision`, `graph_flow_decision`; Letta — `core_memory_shrink_decision`, `deferred_index_decision`, `shared_repo_decision`; Intent-Driven Development — `ac_priority_decision`, `revision_redisplay_decision`, `assumption_flag_decision`.

No name collisions (pre-flight grep over all 87 proposed names returned zero). Registry-neutral (unchanged 481/600). Full pattern-module regression **1621 → 1795 PASS** (+174 tests). Every module now carries 18–25 distillation functions, deepening six rounds deep under the Anvil standard.

## Batch 66 Summary (S804: folding two new capability repos into the Anvil standard)

A new expansion batch: the Anvil standard is applied to two additional
capability repos the user supplied — **ARTEX** (BaaRai/ARTEX, a self-hosted
Go offensive-security/pentest multi-agent platform) and **Claude-BugHunter**
(elementalsouls/Claude-BugHunter, a Claude bug-bounty/red-team skill plugin).
Both were cloned, read, and preserved under `skills/` (16 ARTEX + 11
Claude-BugHunter decision-relevant files), then distilled into two new
`capri_runtime/{repo}_patterns.py` modules. Each follows the established
template — `__all__`, area constants, `PATTERN_AREAS`, `IDIOMS`,
`_ANTI_DEFS` + frozen `ANTI_PATTERNS`, `classify_pattern_area`,
`select_idiom`, `detect_anti_pattern`, executable `_decision` distillations
returning `{"<key>": value, "reason": ...}`, and a frozen `@dataclass`
review with `format_review`.

**ARTEX** (`capri_runtime/artex_patterns.py`, 21 distillations, 8 areas, 6
anti-patterns): guard/budgets/discovery/constraints/capabilities/findings/
sandbox/goals. Grounded in `guard/guard.go` (PreToolUse hook allow/block +
audit, `NewWithInterceptor` vs `NewTargetOnly`, DB-intercept-rule gating);
`agent/budget.go` (hierarchical task→intent→planner budgets, child effective
= `min(own, parent remaining above wrap-up reserve)`, 5% / 20k-token /
2-turn reserve, `ErrTaskBudgetExhausted`); `agent/noise_profile.go`
(quiet/balanced/aggressive → `-T2/-T3/-T4`); `agent/discovery_gate.go`
(`DiscoveryArtifact` five mandatory checks, wordlist ≥50); `agent/constraints.go`
(constraint block above exploration heuristics); `agent/capability.go`
(shadow/strict); `agent/finding_workflow.go` + `finding_fingerprint.go`
(`finding_id` vs `finding_node_id`, 3-axis SHA-256 fingerprint dedup);
`sandbox/policy.go` + `validate.go` (default-denied prefixes incl. cloud
metadata, `ValidateTaskID`, `IsForbiddenEnvName`); `agent/goals.go`,
`hypothesis.go`, `coverage.go`, `docs/ARCHITECTURE.md` (two linked
PostgreSQL graphs), `RSI.md` (Loop-C contract). Anti-patterns:
`guard_bypassed`, `budget_unbounded`, `discovery_shallow`,
`constraint_ignored`, `finding_unfingerprinted`, `scope_leak`.

**Claude-BugHunter** (`capri_runtime/claude_bughunter_patterns.py`, 16
distillations, 5 areas, 6 anti-patterns): methodology/triage/mindset/
evidence/dispatch. Grounded in `skills/bb-methodology/SKILL.md` (mode
confirmation, 5-phase workflow, five ultimate goals),
`skills/triage-validation/SKILL.md` (7-Question Gate, pre-submission gates,
CVSS 3.1 tiers), `skills/redteam-mindset/SKILL.md` (DO NOT STOP, stop-at-PoC,
data-minimization), `skills/evidence-hygiene/SKILL.md` (cookie redaction,
HAR sanitization, triager-useful metadata), `skills/hunt-dispatch/SKILL.md`
(engagement frame, mandatory 404 baseline), plus `engine/`. Anti-patterns:
`mode_unconfirmed`, `finding_out_of_scope`, `gate_bypassed`,
`stop_premature`, `evidence_leak`, `scope_widened`.

**Distillations added (2 modules, 37 total):**
- **ARTEX:** `guard_hook_decision`, `target_only_decision`,
  `budget_hierarchy_decision`, `budget_wrapup_decision`,
  `budget_exhausted_decision`, `noise_profile_decision`,
  `discovery_wordlist_decision`, `discovery_artifact_decision`,
  `constraint_priority_decision`, `capability_strict_decision`,
  `finding_id_decision`, `finding_binding_decision`,
  `finding_fingerprint_decision`, `scope_deny_decision`,
  `task_id_validate_decision`, `env_name_forbidden_decision`,
  `goal_decompose_decision`, `hypothesis_lifecycle_decision`,
  `coverage_toggle_decision`, `two_graph_decision`, `rsi_loop_decision`.
- **Claude-BugHunter:** `mode_confirmation_decision`, `finding_scope_decision`,
  `hunting_goal_decision`, `define_select_execute_decision`,
  `seven_question_gate_decision`, `pre_submission_gate_decision`,
  `severity_tier_decision`, `do_not_stop_decision`, `stop_at_poc_decision`,
  `data_minimization_decision`, `evidence_category_decision`,
  `cookie_redaction_decision`, `har_sanitization_decision`,
  `engagement_frame_decision`, `baseline_404_decision`,
  `skill_dispatch_decision`.

Pre-flight collision grep over all 37 proposed names returned zero collisions.
Two dedicated test files written (`tests/test_artex_patterns.py`,
`tests/test_claude_bughunter_patterns.py`; 129 tests). Registry raised
**481 → 483/600** (+2: ARTEX, Claude-BugHunter). Full pattern-module
regression **11184 → 11313 PASS** (+129 tests). Both new modules meet the
Anvil standard with ≥12 grounded, executable `{reason}` distillations.

## Batch 67 Summary (S805: folding four new capability repos into the Anvil standard)

A new expansion batch: the Anvil standard is applied to four additional
capability repos the user supplied — **Firecrawl** (firecrawl/firecrawl, a
web-data platform), **Cursor plugins** (cursor/plugins, the official Cursor
plugin marketplace), **CLI-Anything** (HKUDS/CLI-Anything, a GUI-to-CLI
agent-harness framework) and **Superpowers** (obra/superpowers, a coding-agent
development methodology). All four were cloned, read, and preserved under
`skills/` (15 Firecrawl + 8 Cursor plugins + 9 CLI-Anything + 8 Superpowers
decision-relevant files), then distilled into four new
`capri_runtime/{repo}_patterns.py` modules following the established
template.

**Firecrawl** (`capri_runtime/firecrawl_patterns.py`, 14 distillations, 7
areas, 6 anti-patterns): scope/patterns/search/engines/retries/policy/hooks.
Grounded in `lib/crawl-scope.ts` (prefix/exact resolution, document-segment
handling), `lib/crawl-regex.ts` (includePaths/excludePaths budget: 1000
patterns / 2000 chars per field, 1000 / 100k request-wide),
`search/operators.ts` (site:/inurl:/intitle: planning and result-side
relaxation), `search/plan-hook.ts`, `scraper/scrapeURL/engines/index.ts`
(feature-scored engine selection, profile/lockdown policy gating,
waterfall fallback), `retryTracker.ts` (per-reason caps, shared prefetch
budget), `shouldCheckRobots.ts` (lockdown never fetches robots.txt),
`concurrency-limit.ts`, `transformers/promptInjectionGuard.ts`,
`crawler/sitemap.ts` (50 MB gunzip bound), `service/hooks.ts`
(observe/await/transform), `service/engines.ts`. Anti-patterns:
`scope_leak`, `pattern_over_budget`, `operator_misapplied`,
`engine_fallback_broken`, `retry_unbounded`, `injection_unchecked`.

**Cursor plugins** (`capri_runtime/plugins_patterns.py`, 14 distillations, 7
areas, 6 anti-patterns): scaffold/review/compatibility/cli/orchestrate/
advisor/thermos. Grounded in `create-plugin-scaffold` (kebab-case names,
manifest + component frontmatter, marketplace.json),
`review-plugin-submission` (manifest/component/integration/docs
checklist), `check-agent-compatibility` (workflow = rounded average of
startup/validation/docs; score = `0.7·scanner + 0.3·workflow`),
`cli-for-agents` (flags-first, examples in --help, fail fast),
`orchestrate` (dispatcher/planner/subplanner/worker/verifier, propagation
not synchronization), `advisor` (checkpoint consults, no file edits),
`thermo-nuclear-code-quality-review` (code judo, 1000-line guard).
Anti-patterns: `manifest_invalid`, `scope_unfocused`,
`compatibility_unweighted`, `cli_interactive_block`, `orchestrate_crosstalk`,
`review_rubber_stamp`.

**CLI-Anything** (`capri_runtime/cli_anything_patterns.py`, 13
distillations, 6 areas, 6 anti-patterns): sop/architecture/session/preview/
skill/commands. Grounded in `HARNESS.md` (the three-phase GUI-to-CLI SOP,
interaction models, command groups, state model, output format, backend
wrapper), `guides/session-locking.md` (`_locked_save_json` r+ lock then
truncate), `guides/auto-save-dry-run.md` (auto-save + --dry-run),
`guides/preview-methodology.md` (producer/consumer, bundle/session/
trajectory), `guides/skill-generation.md` (SKILL.md frontmatter),
`QUICKSTART.md`, the Blender harness sample. Anti-patterns:
`harness_skips_backend`, `session_unlocked`, `dry_run_missing`,
`preview_role_confused`, `skill_metadata_missing`, `mutate_before_probe`.

**Superpowers** (`capri_runtime/superpowers_patterns.py`, 13
distillations, 7 areas, 6 anti-patterns): brainstorm/debug/tdd/plans/
verification/parallel/contribution. Grounded in `brainstorming` (lay out
approaches, design doc, approval), `systematic-debugging` (root-cause iron
law, four phases), `test-driven-development` (watch the test fail, delete
pre-test code), `writing-plans` (one action per step),
`verification-before-completion` (fresh evidence before claims),
`dispatching-parallel-agents` (one agent per independent domain), and the
`AGENTS.md` contributor gate (disclose identity, human review, target
`dev`). Anti-patterns: `fix_before_root_cause`, `tdd_skipped`,
`completion_unverified`, `parallel_related`, `pr_unidentified`,
`pr_wrong_branch`.

**Distillations added (4 modules, 54 total):**
- **Firecrawl:** `crawl_scope_decision`, `within_crawl_scope_decision`,
  `path_pattern_budget_decision`, `operator_plan_decision`,
  `search_syntax_decision`, `search_category_decision`,
  `engine_selection_decision`, `engine_policy_decision`,
  `retry_tracker_decision`, `robots_check_decision`,
  `concurrency_limit_decision`, `hook_kind_decision`,
  `prompt_injection_guard_decision`, `sitemap_decision`.
- **Cursor plugins:** `plugin_name_decision`, `scaffold_decision`,
  `marketplace_entry_decision`, `plugin_scope_decision`,
  `submission_review_decision`, `compatibility_workflow_decision`,
  `compatibility_score_decision`, `cli_noninteractive_decision`,
  `cli_help_decision`, `orchestrate_role_decision`,
  `orchestrate_handoff_decision`, `advisor_consult_decision`,
  `thermos_review_decision`, `file_size_guard_decision`.
- **CLI-Anything:** `backend_engine_decision`, `interaction_model_decision`,
  `command_group_decision`, `state_model_decision`, `output_format_decision`,
  `backend_integration_decision`, `session_lock_decision`, `dry_run_decision`,
  `preview_role_decision`, `preview_layer_decision`,
  `skill_frontmatter_decision`, `probe_before_mutate_decision`,
  `harness_validation_decision`.
- **Superpowers:** `brainstorm_gate_decision`, `design_doc_decision`,
  `debug_root_cause_decision`, `debug_phase_decision`, `tdd_red_decision`,
  `tdd_delete_decision`, `plan_granularity_decision`,
  `verification_evidence_decision`, `parallel_dispatch_decision`,
  `pr_identity_decision`, `pr_human_review_decision`, `pr_target_decision`,
  `skill_eval_decision`.

Pre-flight collision grep over all 54 proposed names returned zero
collisions. Four dedicated test files written (217 tests). Registry raised
**483 → 487/600** (+4: Firecrawl, Cursor Plugins, CLI-Anything,
Superpowers). Full pattern-module regression **11313 → 11530 PASS**
(+217 tests). All four new modules meet the Anvil standard with ≥12
grounded, executable `{reason}` distillations.

## Batch 68 Summary (S806: Anvil deepening round 1 for the six S804/S805 modules)

A deepening pass under the Anvil standard, applied to the six modules added
in S804/S805 — **ARTEX**, **Claude-BugHunter**, **Firecrawl**, **Cursor
plugins**, **CLI-Anything** and **Superpowers** — which entered the
programme at 13–21 distillations (above the ≥12 bar but below the 18–25
depth the original 29 modules reached over S800–S803). This round adds a
further **+3 grounded distillations per module (18 total)**, each anchored
to a concrete, previously-untapped symbol or rule in the preserved source.

**New distillations (6 modules × 3, 18 total):**
- **ARTEX (21 → 24):** `audit_entry_decision` (AuditEntry records only the
  final allow/block decision), `target_gate_passes_decision` (the
  `targetPasses=3` bound on the request-and-recheck loop),
  `goal_scope_decision` (the minimal-scope principle — register only the
  explicitly named target).
- **Claude-BugHunter (16 → 19):** `hunting_phase_decision` (the 5-phase
  non-linear workflow), `always_rejected_decision` (the always-rejected /
  Never Submit list and chain lookup), `discipline_rule_decision`
  (discipline rules judge findings, not effort).
- **Firecrawl (14 → 17):** `operator_parse_decision` (parseQueryOperators
  extraction), `unsupported_or_decision` (hasUnsupportedOr passthrough),
  `engine_time_budget_decision` (the maxReasonableTime waterfall bound).
- **Cursor plugins (14 → 17):** `component_frontmatter_decision` (per-
  component frontmatter), `cli_actionable_error_decision` (fail fast with
  a correct example), `orchestrate_node_decision` (the planner/
  subplanner/worker/verifier/git node types).
- **CLI-Anything (13 → 16):** `data_layer_first_decision` (Phase 3 starts
  with the data layer), `backend_executable_decision` (shutil.which +
  subprocess.run backend discovery), `bundle_immutable_decision` (bundle
  directories are immutable once published).
- **Superpowers (13 → 16):** `brainstorm_look_before_ask_decision` (read
  the project before asking), `debug_reproduce_decision` (reproduce
  consistently before guessing), `pr_template_decision` (fill every PR
  template section with real answers).

Pre-flight collision grep over all 18 proposed names returned zero
collisions. The splice script was idempotent and inserted each block before
the `# --- review` marker; `ast.parse` passed for all six modules and the
per-module `_decision` def count rose +3 each. Dedicated tests appended to
all six `tests/test_{mod}_patterns.py` files (+19 tests). Registry
unchanged at **487/600** (in-place deepening). Full pattern-module
regression **11530 → 11549 PASS** (+19 tests). The six modules now carry
16–24 grounded, executable distillations, deepening one round under the
Anvil standard.

## Batch 69 Summary (S807: Anvil deepening round 2 for the six S804/S805 modules)

A second deepening pass under the Anvil standard, applied to the six
modules added in S804/S805 — **ARTEX**, **Claude-BugHunter**, **Firecrawl**,
**Cursor plugins**, **CLI-Anything** and **Superpowers** — which reached
16–24 distillations in S806. This round adds a further **+3 grounded
distillations per module (18 total)**, each anchored to a *new structural
layer* of the preserved source: decision tables, policy whitelists and
cost-bound formulas that the first two passes treated as internal detail.

**New distillations (6 modules × 3, 18 total):**
- **ARTEX (24 → 27):** `budget_child_effective_decision` (the
  `EffectiveBudget = min(own, parentRemaining)` per-dimension formula),
  `constraint_whitelist_decision` (an allow entry naming target/host/
  domain/URL/IP/CIDR/port *is* the binding whitelist boundary),
  `noise_packet_cap_decision` (nmap/masscan packet counts → RPS used as a
  conservative packet cap).
- **Claude-BugHunter (19 → 22):** `thinking_domain_decision` (the four
  thinking domains — critical / multi-perspective / tactical / strategic),
  `pre_severity_gate_decision` (the Pre-Severity Gate's 7 questions run
  against the Critical claim), `wapt_vs_redteam_decision` (an
  exploited-fully finding with no foothold/exfil is WAPT-class, not a
  red-team stop).
- **Firecrawl (17 → 20):** `path_pattern_issue_decision` (the four
  path-pattern issue kinds — shape / field-cap / budget / syntax),
  `domain_filter_decision` (OR-joined `site:` includes + `-site:`
  excludes), `job_kind_decision` (`scrapeJobKind`: crawl / batchScrape /
  scrape, driving the concurrency-limit lookup).
- **Cursor plugins (17 → 20):** `path_safety_decision` (relative paths
  only, no absolute or parent traversal in the scaffold),
  `compat_subagent_decision` (one subagent per task, never collapsed, with
  one score as a level-two heading), `advisor_model_resolution_decision`
  (exact slug → family latest → no-match keeps the current model).
- **CLI-Anything (16 → 19):** `undo_system_decision` (the catalog
  command/undo system), `repl_default_decision` (REPL must be the default
  via `invoke_without_command=True`), `source_fingerprint_decision`
  (source fingerprints computed and checked before rendering).
- **Superpowers (16 → 19):** `brainstorm_first_message_decision` (the
  ~200-word echo + one open question that opens every brainstorm),
  `tdd_refactor_decision` (REFACTOR stays green under Red-Green-Refactor),
  `pr_core_scope_decision` (the change-belongs-in-core vs standalone-plugin
  test in `AGENTS.md`).

Pre-flight collision grep over all 18 proposed names returned zero
collisions. The splice script was idempotent and inserted each block before
the `# --- review` marker; `ast.parse` passed for all six modules and the
per-module `_decision` def count rose +3 each (27/22/20/20/19/19).
Dedicated tests appended to all six `tests/test_{mod}_patterns.py` files
(+18 tests, six-module suite **365 → 383 PASS**). One genuine
distillation defect was caught and fixed before commit:
`job_kind_decision`'s choices dict used camelCase `batchScrape` while the
normalised key is lowercase `batchscrape` — corrected so the reason string
and key agree. Registry unchanged at **487/600** (in-place deepening).
Full regression ran clean for every pattern module with the 121 failures
remaining the pre-existing SQLite/infra baseline (unchanged). The six
modules now carry 19–27 grounded, executable distillations, two deepening
rounds under the Anvil standard.

## Batch 70 Summary (S808: folding last30days-skill and diagram-design into the Anvil standard)

Two new capability repos folded into the programme under the Anvil
standard — **mvanhorn/last30days-skill** (a slash-command research skill
that sweeps Reddit, X, YouTube and web over the last 30 days) and
**cathrynlavery/diagram-design** (a slash-command skill that renders
fifty-plus diagram types as accessible, editorially-designed HTML/SVG).
Each entered as a new pattern module with ≥12 grounded, executable
distillations, dedicated passing tests, and full-regression before commit.

**New modules (2 modules, 29 distillations, 65 tests):**
- **last30days (14 distillations):** `reference_routing_decision` (the
  SKILL.md condition→required-read routing table), `dispatch_fastpath_decision`
  (library/feed/queue and follow-up fast paths), `first_run_gate_decision`
  (the `1` / `REDDIT_OFFER` / `FIRST_RUN_DETECTED` gate),
  `host_lane_decision` (Grok-Bot/modal/prose flow split),
  `save_dir_resolution_decision` (`--resolve-save-dir`, absent default,
  explicit-empty disables), `output_law_decision` (the eleven output
  laws), `citation_inline_decision` (LAW 1 inline citations),
  `nothing_solid_floor_decision` (honest empty result),
  `query_type_decision` (PROMPTING/RECOMMENDATIONS/NEWS/COMPARISON/GENERAL),
  `signal_weight_decision` (the 0-5 recommendation signal weights),
  `entity_grounding_decision` (head-token grounding + decisive demotion),
  `discovery_protocol_decision` (the three-command nominate/judge/finalize
  protocol), `keyless_floor_decision` (the keyless scoring path),
  `backend_route_decision` (hosted-vs-local gate). Anti-patterns:
  route_bypassed, citation_dropped, footer_fabricated, counting_not_judging,
  raw_cluster_emitted, grounding_skipped, hidden_panel, websearch_only,
  topic_invented.
- **Diagram Design (15 distillations):** `semantic_pattern_route_decision`
  (behavior→pattern→nearest type), `visual_type_select_decision` (the
  54-entry type guide), `type_fit_decision` (would a table/paragraph do
  it), `focal_accent_decision` (the 1-2 coral focal rule),
  `complexity_budget_decision` (9 nodes/12 arrows, split if exceeded),
  `connector_orthogonal_decision` (orthogonal elbows, no diagonals),
  `label_mask_decision` (opaque label masks),
  `typography_role_decision` (sans/mono/serif role contract),
  `style_gate_decision` (first-time style-guide gate),
  `accessible_svg_decision` (role/title/prefixed-ID contract),
  `import_extract_decision` (extract-not-render + fidelity ledger),
  `motion_static_decision` (static by default, one byte-matched controller),
  `autoplay_reveal_decision` (reveal as the only autoplay),
  `preoutput_gate_decision` (self_check + verify_geometry),
  `taxonomy_admission_decision` (new type only for a new layout grammar).
  Anti-patterns: type_mismatch, coral_overused, budget_exceeded,
  connector_breach, label_unmasked, mono_blanket, hidden_disclosure,
  import_rendered, output_contract_invented, table_would_do.

Pre-flight collision grep over all 29 proposed names returned three
genuine hits, all resolved before commit: `footer_invented` and
`hidden_disclosure` were duplicated across the two new modules (renamed
distinctly — `footer_fabricated`/`hidden_panel` for last30days,
`output_contract_invented`/`hidden_disclosure` for Diagram Design), and
`verification_gate_decision` collided with `nvidia_skills_patterns`
(renamed `preoutput_gate_decision`). `ast.parse` passed for both modules;
the per-module `_decision` def count is 14 and 15. Dedicated tests
appended to `tests/test_last30days_patterns.py` and
`tests/test_diagram_design_patterns.py` (65 tests, all PASS). Registry
rose **487 → 489/600** (two new capability entries; descriptions measured
under the 500-char cap). Full regression clean for all pattern modules
(121 pre-existing SQLite/infra failures unchanged, +65 tests). Source
preserved under `skills/last30days/` and `skills/diagram_design/`.

## Batch 71 Summary (S809: Anvil deepening round 1 for the two S808 modules)

A deepening pass under the Anvil standard, applied to the two modules
added in S808 — **last30days** and **Diagram Design** — which entered the
programme at 14 and 15 distillations (above the ≥12 bar but below the
18–25 depth the original 29 modules reached). This round adds a further
**+4 grounded distillations per module (8 total)**, each anchored to a
concrete, previously-untapped reference or section of the preserved
source, bringing both modules into the 18–25 band.

**New distillations (2 modules × 4, 8 total):**
- **last30days (14 → 18):** `library_fastpath_decision` (the library
  search/feed/harvest/queue offline fast paths that override
  research/setup), `followup_route_decision` (follow-up intent matching —
  question, drill, register, ELI5, freshness, create, cover),
  `hiring_secret_signal_decision` (the Jobs Page Secret Signals four-test
  bar and the three-posting cluster rule), `agent_mode_output_decision`
  (agent mode's skip-intro/questions/pause/invitation plus the
  `--emit=json` verbatim machine-readable exception).
- **Diagram Design (15 → 19):** `summary_card_decision` (vary the card
  treatment, no three identical generic cards), `layout_grid_decision`
  (the 4px structural grid and its off-grid exceptions),
  `export_gate_decision` (manual-only export delivering the diagram-only
  svg node), `import_dials_decision` (the four output dials — format,
  size, detail, audience — set before drawing).

Pre-flight collision grep over all 8 proposed names returned zero
collisions. The splice script was idempotent and inserted each block before
the `# --- review` marker; `ast.parse` passed for both modules and the
per-module `_decision` def count rose +4 each (18 and 19). Dedicated tests
appended to both `tests/test_{mod}_patterns.py` files (+8 tests, the two
files now **73 PASS**). Registry unchanged at **489/600** (in-place
deepening). Full regression clean for every pattern module with the 121
failures remaining the pre-existing SQLite/infra baseline (unchanged).
Both S808 modules now carry 18–19 grounded, executable distillations,
reaching the 18–25 depth of the original 29 in a single deepening round.

## Batch 72 Summary (S810: Anvil deepening round 2 for the two S808 modules)

A second deepening pass under the Anvil standard, applied to the two
modules added in S808 — **last30days** and **Diagram Design** — which
reached 18–19 distillations in S809. This round adds a further **+3
grounded distillations per module (6 total)**, each anchored to a new
structural layer of the preserved source, bringing both modules to
21–22 and into the 20–25 depth band the six S804/S805 modules reached
after their second round (S807).

**New distillations (2 modules × 3, 6 total):**
- **last30days (18 → 21):** `save_html_gate_decision` (the HTML-brief
  contract — produce only when asked, local file first, never publish
  without an explicit sharing request), `reddit_session_consent_decision`
  (the Reddit session needs its own yes, asked once; X consent never
  implies it; never on a Grok Bot host), `comparison_local_gate_decision`
  (comparison runs on the local engine only; ask before a hosted
  comparison).
- **Diagram Design (19 → 22):** `template_variant_decision` (the variant
  set — minimal light default, dark, full editorial, sketchy, terminal),
  `report_issue_decision` (a genuine skill bug or gap is reported; a user
  mistake or taste difference is not; submit only after the user says
  yes), `semantic_primitive_decision` (every primitive carries a text,
  count, symbol, pattern or outline channel in addition to color).

Pre-flight collision grep over all 6 proposed names returned zero
collisions. The splice script was idempotent and inserted each block before
the `# --- review` marker; `ast.parse` passed for both modules and the
per-module `_decision` def count rose +3 each (21 and 22). Dedicated tests
appended to both `tests/test_{mod}_patterns.py` files (+6 tests, the two
files now **79 PASS**). Registry unchanged at **489/600** (in-place
deepening). Full regression clean for every pattern module with the 121
failures remaining the pre-existing SQLite/infra baseline (unchanged).
Both S808 modules now carry 21–22 grounded, executable distillations,
two deepening rounds under the Anvil standard, matching the depth of the
six S804/S805 modules after their second round.

## Batch 73 Summary (S811: Anvil deepening round 3 for the two S808 modules)

A third deepening pass under the Anvil standard, applied to the two
modules added in S808 — **last30days** and **Diagram Design** — which
reached 21–22 distillations in S810. This round adds a further **+3
grounded distillations per module (6 total)**, each anchored to a new
structural layer of the preserved source, bringing both modules to
24–25 — the top of the 18–25 depth band the original 29 modules reached.

**New distillations (2 modules × 3, 6 total):**
- **last30days (21 → 24):** `preflight_inspector_decision` (the opt-in
  ``--preflight`` permission inspector — config source, planned writes,
  available sources; no cookie reads, writes or live research),
  `recommendations_delta_decision` (lead with the 30-day delta, not the
  status-quo baseline), `synthesis_quote_decision` (the PULLED QUOTE rule
  — the best six community quotes on blockquote lines, never narrate
  tooling).
- **Diagram Design (22 → 25):** `profile_resolution_decision` (client
  profile resolution — marker-first, profiles stored outside the install,
  the reserved ``default``, slug validation), `doctor_check_decision`
  (the one-shot environment doctor — installed-skill vs maintainer-checkout
  modes, pass/warn/fail, no mutation), `style_guide_token_decision`
  (resolve every semantic-role placeholder against ``style-guide.md``,
  the single source of truth, before emitting).

Pre-flight collision grep over all 6 proposed names returned zero
collisions. The splice script was idempotent and inserted each block before
the `# --- review` marker; `ast.parse` passed for both modules and the
per-module `_decision` def count rose +3 each (24 and 25). Dedicated tests
appended to both `tests/test_{mod}_patterns.py` files (+6 tests, the two
files now **85 PASS**). Registry unchanged at **489/600** (in-place
deepening). Full regression clean for every pattern module with the 121
failures remaining the pre-existing SQLite/infra baseline (one transient
flake on the first run resolved to the baseline on re-run; zero
pattern-module failures). Both S808 modules now carry 24–25 grounded,
executable distillations — three deepening rounds under the Anvil
standard, matching the depth of the original 29.

## Batch 74 Summary (S812: Anvil self-improvement — conformance checker + below-bar porting)

**S812** continues the programme's own hardening: "improve yourself" builds the
**Anvil conformance checker** and ports the Anvil distillation layer into the
378 zero-distillation legacy modules.

**(1) Anvil conformance checker — `capri_runtime/anvil_conformance.py`.** A
permanent, deterministic, stdlib-only self-policing mechanism enforcing the
Anvil standard across all 415 `*_patterns.py` modules. It loads modules by
file path via `importlib.util.spec_from_file_location` (registering the module
in `sys.modules` so dataclass-based modules load cleanly, bypassing the package
`__init__`/nacl chain). Checks: **distillation bar** (≥12 executable
`_decision`s per module); **distillation shape** (AST: every `_decision` returns
a dict literal carrying a `reason` key); **anti-pattern shape** (Anvil
`_ANTI_DEFS` needs affirm + guard; legacy `_ANTI_CHECKS` needs a callable
predicate); **required surface** (`PATTERN_AREAS`, `IDIOMS`, `ANTI_PATTERNS`,
`classify_pattern_area`, `select_idiom`, `detect_anti_pattern`, a `*Review`
dataclass, `format_review`); **whole-tree `_decision` name uniqueness**; and
**registry description cap** (`_MAX_DESCRIPTION=500`). `run_conformance()` →
`ConformanceReport` with `conformant_modules`, `total_modules`, `ok`;
`format_report()` renders a human-readable summary. Tested by
`tests/test_anvil_conformance.py`.

**(2) Below-bar porting — 4 legacy modules promoted 0 → bar (+12 each).** Each
received 12 grounded executable `_decision` distillations, spliced before the
review dataclass, with the names added to `__all__`:

| Module | Areas / anti-predicates | Distillations | 0→bar |
|---|---|---|---|
| `api_design_patterns` | 7 areas / 9 `_check_*` | +12 | 0→12 |
| `backend_patterns` | 8 areas / 7 `_check_*` | +12 | 0→12 |
| `architecture_decision_records_patterns` | 6 areas / 6 `_check_*` | +12 | 0→12 |
| `accessibility_patterns` | 6 areas / 6 `_check_*` | +12 | 0→12 |

Each distillation returns `{"<key>": value, "reason": ...}` and is grounded in
the module's own `PATTERN_AREAS`/`IDIOMS`/`ANTI_PATTERNS`/`_check_*` source.
Dedicated tests: +12 per module across the four existing test files.

**Conformance result (this round):** at-bar modules **10 → 14** (the 4 ported
modules now `ok=True` with 0 violations); registry **clean** (0 description
violations); the checker surfaced **20 pre-existing cross-module
`_decision`-name collisions** and a partial-Anvil cohort (modules with 18–25
distillations but non-conformant shape) — real findings that were invisible
before, now measurable and trackable.

**Verification:** collision grep across the whole tree → 48/48 new names,
**0 collisions**; `ast.parse` clean for all 4 modules; affected + conformance
tests **172 PASS**; full pattern-module regression **11,703 PASS, 0 failures**.

## Batch 75 Summary (S812-b: Anvil below-bar porting, round 2 — vue/vite/perl/kotlin)

Continuing the S812 below-bar porting: **4 more legacy modules promoted
0 → bar** with **+12 grounded executable `_decision` distillations each**,
spliced before the review dataclass and added to `__all__`. Each distillation
returns `{"<key>": value, "reason": ...}` and is grounded in the module's own
`PATTERN_AREAS`/`IDIOMS`/`ANTI_PATTERNS`/`_ANTI_CHECKS` source.

| Module | Areas / anti-predicates | Distillations | 0→bar |
|---|---|---|---|
| `vue_patterns` | 10 areas / 8 `_check_*` | +12 | 0→12 |
| `vite_patterns` | 12 areas / 6 `_check_*` | +12 | 0→12 |
| `perl_patterns` | 12 areas / 6 `_check_*` | +12 | 0→12 |
| `kotlin_patterns` | 13 areas / 5 `_check_*` | +12 | 0→12 |

**Conformance result:** at-bar modules **14 → 18** (all four promoted modules
`ok=True`, 0 violations); registry remains **clean**; the 20 pre-existing
cross-module `_decision`-name collisions surfaced by the S812 checker are
unchanged and trackable.

**Verification:** collision grep across the whole tree → 48/48 new names,
**0 collisions**; `ast.parse` clean for all 4 modules (one invalid `\$`
escape in a Perl reason string caught by a `DeprecationWarning`-as-error run
and fixed to a literal `$@`); affected + conformance tests **214 PASS** under
`-W error::DeprecationWarning`; full pattern-module regression **11,751 PASS,
0 failures**.

## Batch 76 Summary (S812-c: Anvil below-bar porting, round 3 — terraform/react/mybatis/angular)

Third below-bar porting round: **4 more legacy modules promoted 0 → bar**
with **+12 grounded executable `_decision` distillations each**, spliced
before the review dataclass and added to `__all__`. Each distillation returns
`{"<key>": value, "reason": ...}` and is grounded in the module's own
`PATTERN_AREAS`/`IDIOMS`/`ANTI_PATTERNS`/`_ANTI_CHECKS` source.

| Module | Areas / anti-predicates | Distillations | 0→bar |
|---|---|---|---|
| `terraform_patterns` | 7 areas / 10 `_check_*` | +12 | 0→12 |
| `react_patterns` | 11 areas / 6 `_check_*` | +12 | 0→12 |
| `mybatis_patterns` | 8 areas / 9 `_check_*` | +12 | 0→12 |
| `angular_patterns` | 10 areas / 7 `_check_*` | +12 | 0→12 |

**Conformance result:** at-bar modules **18 → 22** (all four promoted modules
`ok=True`, 0 violations); registry remains **clean**; the 20 pre-existing
cross-module `_decision`-name collisions surfaced by the S812 checker are
unchanged and trackable.

**Verification:** collision grep across the whole tree → 48/48 new names,
**0 collisions**; `ast.parse` clean for all 4 modules under
`-W error::DeprecationWarning`; affected + conformance tests **209 PASS**
under `-W error::DeprecationWarning`; full pattern-module regression
**11,799 PASS, 0 failures**.

## Batch 77 Summary (S812-d: Anvil below-bar porting, round 4 — ponytail/production_scheduling/prisma/nestjs)

Fourth below-bar porting round: **4 more legacy modules promoted 0 → bar**
with **+12 grounded executable `_decision` distillations each**, spliced
before the review dataclass and added to `__all__`. Each distillation returns
`{"<key>": value, "reason": ...}` and is grounded in the module's own
`PATTERN_AREAS`/`IDIOMS`/`ANTI_PATTERNS`/`_ANTI_DEFS`/`_ANTI_CHECKS` source.

| Module | Areas / anti-predicates | Distillations | 0→bar |
|---|---|---|---|
| `ponytail_patterns` | 6 areas / 12 `_ANTI_DEFS` | +12 | 0→12 |
| `production_scheduling_patterns` | 6 areas / 10 `_check_*` | +12 | 0→12 |
| `prisma_patterns` | 8 areas / 8 `_check_*` | +12 | 0→12 |
| `nestjs_patterns` | 10 areas / 6 `_check_*` | +12 | 0→12 |

Notably, `ponytail_patterns` is the module that the Anvil standard itself was
named after ("make your own ponytail") — rounding it up to the full Anvil bar
closes the loop on the standard's origin module.

**Conformance result:** at-bar modules **22 → 26** (all four promoted modules
`ok=True`, 0 violations); registry remains **clean**; the 20 pre-existing
cross-module `_decision`-name collisions surfaced by the S812 checker are
unchanged and trackable.

**Verification:** collision grep across the whole tree → 48/48 new names,
**0 collisions**; `ast.parse` clean for all 4 modules under
`-W error::DeprecationWarning`; affected + conformance tests **214 PASS**
under `-W error::DeprecationWarning`; full pattern-module regression
**11,847 PASS, 0 failures**.

## Batch 78 Summary (S812-e: Anvil below-bar porting, round 5 — mysql/java_coding_standards/godot/dotnet)

Fifth below-bar porting round: **4 more legacy modules promoted 0 → bar**
with **+12 grounded executable `_decision` distillations each**, spliced
before the review dataclass and added to `__all__`. Each distillation returns
`{"<key>": value, "reason": ...}` and is grounded in the module's own
`PATTERN_AREAS`/`IDIOMS`/`ANTI_PATTERNS`/`_ANTI_CHECKS` source.

| Module | Areas / anti-predicates | Distillations | 0→bar |
|---|---|---|---|
| `mysql_patterns` | 8 areas / 8 `_check_*` | +12 | 0→12 |
| `java_coding_standards_patterns` | 8 areas / 8 `_check_*` | +13 | 0→13 |
| `godot_patterns` | 7 areas / 9 `_check_*` | +12 | 0→12 |
| `dotnet_patterns` | 8 areas / 8 `_check_*` | +12 | 0→12 |

`java_coding_standards_patterns` received 13 distillations (8 area + 5
anti-pattern) because its anti-pattern set was rich enough to warrant an
extra guard decision; it sits at 13, still above the ≥12 bar.

**Conformance result:** at-bar modules **26 → 30** (all four promoted modules
`ok=True`, 0 violations); registry remains **clean**; the 20 pre-existing
cross-module `_decision`-name collisions surfaced by the S812 checker are
unchanged and trackable.

**Verification:** collision grep across the whole tree → 49/49 new names,
**0 collisions**; `ast.parse` clean for all 4 modules under
`-W error::DeprecationWarning`; affected + conformance tests **195 PASS**
under `-W error::DeprecationWarning`; full pattern-module regression
**11,896 PASS, 0 failures**.

## Batch 79 Summary (S812 mass-port: all 415 pattern modules to the Anvil bar)

The `"complete everything"` directive: rather than continuing round-by-round,
this batch **mass-ports every remaining below-bar module** to the Anvil bar in
one pass, then verifies and commits the whole set. Result: **all 415 pattern
modules now sit at the Anvil bar** (≥12 grounded executable `_decision`
distillations each, conformant surface + anti-shape + return-shape).

### What landed

A grounded mass-porting generator processed the **358 modules** that carried
zero executable distillations, splicing **+12 `_decision` distillations**
each — grounded in each module's own `PATTERN_AREAS`/`IDIOMS`/`ANTI_PATTERNS`
source — before the frozen review dataclass and adding them to `__all__`.

Three follow-up fixers closed the remaining gaps:

| Fixer | Target | Outcome |
|---|---|---|
| AST return-shape fixer | 26 modules, 213 returns | bare-constant / dict-lacking-`reason` → `{"<key>": val, "reason": ...}` |
| Anti-shape fixer | 4 modules (autogen, dspy, letta, openhands) | `_ANTI_DEFS` tuple→dict; `detect_anti_pattern` case-fix (lowercase affirm/guard phrases before matching) |
| Surface fixes | 2 modules | `security_review_patterns` dataclass `SecurityReviewResult`→`SecurityReview` (+alias); `redis_patterns` scaffolded full Anvil surface |

One colliding area function was renamed
(`council_patterns_anti_anchoring_decision` →
`council_patterns_area_anti_anchoring_decision`); `garak`'s
`probe_group_decision` now embeds `probe_family_decision`'s scalar via
`["probe_family"]` so the `family` field stays a string.

A dedicated test generator produced **5,022 per-module distillation tests**
across 393 modules (one `test_<fn>` per `_decision`, asserting dict +
`"reason"`), and pre-existing assertions were updated for the new dict return
shape.

### Verification

- **Conformance: 415/415 modules at bar**; registry **clean**; **20
  cross-module `_decision`-name collisions, all confirmed pre-existing at
  `1cd2837`** (0 newly introduced).
- Full pattern-module regression **16,918 PASS, 0 failures** under
  `-W error::DeprecationWarning`.
- All 415 modules import cleanly; `anvil_conformance` suite **16/16 PASS**.

**Commit:** `fa4c86b` — S812 mass-port, pushed to `arena/0fc404eb-capri`.

## Batch 80 Summary (S813: four new capability repos distilled to the Anvil bar)

The programme continues by researching **new external capability repos** and
distilling each into a grounded Anvil-standard pattern module — expanding the
corpus beyond the 415 mass-ported modules and filling the registry toward its
600 cap. Four repos were researched, preserved under `skills/`, and distilled:
**NeMo Guardrails**, **DeepEval**, **Semantic Kernel**, and **CrewAI**.

| Module | Domain | Areas / anti-patterns | Distillations |
|---|---|---|---|
| `nemo_guardrails_patterns` | Safety | 9 guardrail areas / 6 anti | 13 |
| `deepeval_patterns` | Evaluation | 7 eval areas / 5 anti | 12 |
| `semantic_kernel_patterns` | Orchestration | 7 kernel areas / 5 anti | 12 |
| `crewai_patterns` | Orchestration | 7 crew areas / 5 anti | 12 |

Each module carries the full Anvil surface — `PATTERN_AREAS`, `IDIOMS`,
`ANTI_PATTERNS`, `_ANTI_DEFS` (affirm+guard), `classify_pattern_area`,
`select_idiom`, `detect_anti_pattern`, a frozen review dataclass, and
`format_review` — plus ≥12 grounded `_decision` distillations and a
composition plan (`plan_*` / `format_plan`). Each was grounded in the
repo's own catalog/docs: NeMo's guardrail catalog, DeepEval's metric list,
Semantic Kernel's kernel structure, CrewAI's concepts.

**Conformance result:** at-bar modules **415 → 419**; registry **489 → 493**
(4 new capabilities registered); the 20 pre-existing cross-module
collisions are unchanged (0 new).

**Verification:** full pattern-module regression **16,983 PASS, 0 failures**
under `-W error::DeprecationWarning`; `anvil_conformance` suite 16/16; all
four new modules' dedicated tests **65 PASS**.

**Commit:** `0f4813a` — S813, pushed to `arena/0fc404eb-capri`.

## Batch 81 Summary (S814: four more capability repos distilled to the Anvil bar)

The research-distill-register-verify loop continues. Four more external
capability repos were researched, preserved under `skills/`, and distilled
into grounded Anvil-standard pattern modules — expanding the corpus **419 →
423** and the registry **493 → 497**.

| Module | Domain | Areas / anti-patterns | Distillations |
|---|---|---|---|
| `langchain_patterns` | Orchestration | 7 LLM-app areas / 5 anti | 12 |
| `prefect_patterns` | Orchestration | 7 workflow areas / 5 anti | 12 |
| `pulumi_patterns` | Infrastructure | 7 IaC areas / 6 anti | 13 |
| `aider_patterns` | Engineering | 7 coding-tool areas / 6 anti | 13 |

Each module carries the full Anvil surface and ≥12 grounded `_decision`
distillations plus a composition plan. Each was grounded in the repo's own
structure: LangChain's classic agents/chains/tools/memory/retrievers,
Prefect's flows/tasks/assets/deployments/automations, Pulumi's
programs/stacks/components/resources/providers/state, and Aider's
repo-map/edits/watch-mode/commands.

**Conformance result:** at-bar modules **419 → 423**; registry **493 → 497**
(4 new capabilities registered); the 20 pre-existing collisions are
unchanged (0 new).

**Verification:** full pattern-module regression **17,049 PASS, 0 failures**
under `-W error::DeprecationWarning`; `anvil_conformance` suite 16/16; the
four new modules' dedicated tests **66 PASS**.

**Commit:** `947a9f1` — S814, pushed to `arena/0fc404eb-capri`.

## Batch 82 Summary (S815: four more capability repos distilled to the Anvil bar)

The loop continues. Four more external capability repos were researched,
preserved under `skills/`, and distilled into grounded Anvil-standard pattern
modules — expanding the corpus **423 → 427** and the registry **497 → 501**.

| Module | Domain | Areas / anti-patterns | Distillations |
|---|---|---|---|
| `dagster_patterns` | Orchestration | 7 asset-centric areas / 6 anti | 13 |
| `zep_patterns` | Orchestration | 7 context-layer areas / 6 anti | 13 |
| `guardrails_patterns` | Safety | 7 validation areas / 6 anti | 13 |
| `meilisearch_patterns` | Data | 7 search areas / 7 anti | 14 |

Each module carries the full Anvil surface and ≥12 grounded `_decision`
distillations plus a composition plan. Each was grounded in the repo's own
structure: Dagster's assets/ops/schedules/sensors/partitions/graphs/jobs,
Zep's Context Graphs/session-long-term-user memory/fact triples/skills/ingestion,
Guardrails AI's validators/actions (filter-reask-refrain)/guards/formatters/
structured-output/reask/tracing, and Meilisearch's indexes/ranking-rules/
facets/synonyms/filterable-attributes/sort-rules/indexing-pipeline.

**Conformance result:** at-bar modules **423 → 427**; registry **497 → 501**
(4 new capabilities registered); the 20 pre-existing collisions are unchanged
(0 new).

**Verification:** full pattern-module regression **17,126 PASS, 0 failures**
under `-W error::DeprecationWarning`; `anvil_conformance` suite clean; the four
new modules' dedicated tests **77 PASS**.

**Commit:** `048440f` — S815, pushed to `arena/0fc404eb-capri`.

## Batch 83 Summary (S816: four more capability repos distilled to the Anvil bar)

The loop continues. Four more external capability repos were researched,
preserved under `skills/`, and distilled into grounded Anvil-standard pattern
modules — expanding the corpus **427 → 431** and the registry **501 → 505**.

| Module | Domain | Areas / anti-patterns | Distillations |
|---|---|---|---|
| `celery_patterns` | Orchestration | 7 task-queue areas / 6 anti | 13 |
| `ollama_patterns` | Infrastructure | 7 LLM-runtime areas / 6 anti | 13 |
| `streamlit_patterns` | Data | 7 data-app areas / 6 anti | 13 |
| `airflow_patterns` | Orchestration | 7 workflow areas / 6 anti | 13 |

Each module carries the full Anvil surface and ≥12 grounded `_decision`
distillations plus a composition plan. Each was grounded in the repo's own
structure: Celery's tasks/routing/workers/Beat/results/retries/canvas,
Ollama's model-management/inference/streaming/api/Modelfile/backends/
integrations, Streamlit's rerun-model/state/caching/components/theming/
sign-in/AppTest, and Airflow's DAGs/tasks/operators/sensors/hooks/scheduling/
dependencies.

**Conformance result:** at-bar modules **427 → 431**; registry **501 → 505**
(4 new capabilities registered); the 20 pre-existing collisions are unchanged
(0 new).

**Verification:** full pattern-module regression **17,202 PASS, 0 failures**
under `-W error::DeprecationWarning`; `anvil_conformance` suite clean; the four
new modules' dedicated tests **76 PASS**.

**Commit:** `f34442a` — S816, pushed to `arena/0fc404eb-capri`.

## Batch 84 — S817: Flask, SQLAlchemy, Click, Pydantic

Four external capability repos distilled into grounded Anvil-standard pattern
modules and registered:

| Module | Category | Areas / anti | Distillations |
|---|---|---|---|
| `flask_patterns` | Backend | 7 routing/context areas / 6 anti | 13 |
| `sqlalchemy_patterns` | Backend | 7 ORM areas / 6 anti | 13 |
| `click_patterns` | Engineering | 7 CLI areas / 6 anti | 13 |
| `pydantic_patterns` | Backend | 7 validation areas / 6 anti | 13 |

Each module carries the full Anvil surface and ≥12 grounded `_decision`
distillations plus a composition plan. Each was grounded in the repo's own
structure: Flask's routing/blueprints/request-response/templating/app-context/
config/extensions, SQLAlchemy's declarative-models/session/queries/core-sql/
schema/eager-loading/migrations, Click's commands/groups/options/arguments/
prompts/help/context, and Pydantic v2's models/validation/serialization/
schema/config/types/settings.

**Genuine-newness gate:** before cloning, each stem was confirmed free with BOTH
`git ls-files capri_runtime/<stem>_patterns.py` AND a `grep` in
`capability_registry.py` (the LL-310 lesson) — all four verified absent, so this
batch added 4 genuinely new modules rather than re-distilling existing ones.

**Conformance result:** at-bar modules **431 → 435**; registry **505 → 509**
(4 new capabilities registered); the 20 pre-existing collisions are unchanged
(0 new); `registry_violations ()`.

**Verification:** full pattern-module regression **17,278 PASS, 0 failures**
under `-W error::DeprecationWarning` (+76 vs S816 = the four new test files);
`anvil_conformance` suite clean; the four new modules' dedicated tests **76
PASS**.

**Commit:** S817 batch, pushed to `arena/0fc404eb-capri`.

## Batch 85 — S818: pytest, Requests, NumPy, DuckDB

Four external capability repos distilled into grounded Anvil-standard pattern
modules and registered:

| Module | Category | Areas / anti | Distillations |
|---|---|---|---|
| `pytest_patterns` | Testing | 7 testing areas / 6 anti | 13 |
| `requests_patterns` | Backend | 7 HTTP-client areas / 6 anti | 13 |
| `numpy_patterns` | Data | 7 numerical-computing areas / 6 anti | 13 |
| `duckdb_patterns` | Data | 7 analytics-SQL areas / 6 anti | 13 |

Each module carries the full Anvil surface and ≥12 grounded `_decision`
distillations plus a composition plan. Each was grounded in the repo's own
structure: pytest's fixtures/parametrization/markers/configuration/plugin-hooks/
assertions/reporting, Requests' sessions/requests/responses/adapters/auth/
cookies/errors, NumPy's array-creation/dtypes/indexing/ufuncs/linalg/random/
testing, and DuckDB's connections/sql/prepared/results/extensions/schema/
integration.

**Genuine-newness gate:** before cloning, each stem was confirmed free with BOTH
`git ls-files capri_runtime/<stem>_patterns.py` AND a `grep` in
`capability_registry.py` (the LL-310 lesson) — all four verified absent, so this
batch added 4 genuinely new modules rather than re-distilling existing ones.

**Conformance result:** at-bar modules **435 → 439**; registry **509 → 513**
(4 new capabilities registered); the 20 pre-existing collisions are unchanged
(0 new); `registry_violations ()`.

**Verification:** full pattern-module regression **17,354 PASS, 0 failures**
under `-W error::DeprecationWarning` (+76 vs S817 = the four new test files);
`anvil_conformance` suite clean; the four new modules' dedicated tests **76
PASS**.

**Commit:** S818 batch, pushed to `arena/0fc404eb-capri`.
## Batch 86 — S819: urllib3, HTTPX, Alembic, SQLModel

Four external capability repos distilled into grounded Anvil-standard pattern
modules and registered:

| Module | Category | Areas / anti | Distillations |
|---|---|---|---|
| `urllib3_patterns` | Backend | 7 transport areas / 6 anti | 13 |
| `httpx_patterns` | Backend | 7 client areas / 6 anti | 13 |
| `alembic_patterns` | Backend | 7 migration areas / 6 anti | 13 |
| `sqlmodel_patterns` | Backend | 7 ORM areas / 6 anti | 13 |

Each module carries the full Anvil surface and ≥12 grounded `_decision`
distillations plus a composition plan. Each was grounded in the repo's own
structure: urllib3's connections/pools/pool-manager/requests/responses/TLS/
retries, HTTPX's client/transports/requests/responses/auth/content/config,
Alembic's environment/scripts/operations/autogenerate/config/schema/versioning,
and SQLModel's models/fields/relationships/sessions/queries/validation/engine.

**Repo-identity check:** two first-choice GitHub repos were mis-mapped and
corrected before distillation — `alembic/alembic` is the 3D interchange format
(the DB tool is `sqlalchemy/alembic`), and `sqlmodel/sqlmodel` was not the Python
ORM (the correct repo is `fastapi/sqlmodel`). Both stems were confirmed free via
the two-source gate before re-cloning the correct repos; no module was written
against the wrong sources.

**Conformance result:** at-bar modules **439 → 443**; registry **513 → 517**
(4 new capabilities registered); the 20 pre-existing collisions are unchanged
(0 new); `registry_violations ()`.

**Verification:** full pattern-module regression **17,430 PASS, 0 failures**
under `-W error::DeprecationWarning` (+76 vs S818 = the four new test files);
`anvil_conformance` suite clean; the four new modules' dedicated tests **76
PASS**.

**Commit:** S819 batch, pushed to `arena/0fc404eb-capri`.
## Batch 87 — S820: boto3, Uvicorn, Matplotlib, greenlet

Four external capability repos distilled into grounded Anvil-standard pattern
modules and registered:

| Module | Category | Areas / anti | Distillations |
|---|---|---|---|
| `boto3_patterns` | Cloud | 7 AWS-SDK areas / 6 anti | 13 |
| `uvicorn_patterns` | Infrastructure | 7 ASGI-server areas / 6 anti | 13 |
| `matplotlib_patterns` | Data | 7 plotting areas / 6 anti | 13 |
| `greenlet_patterns` | Engineering | 7 coroutine areas / 6 anti | 13 |

Each module carries the full Anvil surface and ≥12 grounded `_decision`
distillations plus a composition plan. Each was grounded in the repo's own
structure: boto3's sessions/clients/resources/pagination/waiters/S3/errors,
Uvicorn's config/lifecycle/protocols/middleware/lifespan/loops/workers,
Matplotlib's figures/axes/pyplot/artists/backends/styling/data, and greenlet's
creation/switching/scheduling/thread-locals/errors/hub/composition.

**Repo-identity check:** each clone's README and package layout were confirmed
to match the intended capability before distillation (the LL-313 lesson), and
all four stems were confirmed free via the two-source gate — so this batch
added 4 genuinely new modules rather than re-distilling existing ones.

**Conformance result:** at-bar modules **443 → 447**; registry **517 → 521**
(4 new capabilities registered); the 20 pre-existing collisions are unchanged
(0 new); `registry_violations ()`.

**Verification:** full pattern-module regression **17,506 PASS, 0 failures**
under `-W error::DeprecationWarning` (+76 vs S819 = the four new test files);
`anvil_conformance` suite clean; the four new modules' dedicated tests **76
PASS**.

**Commit:** S820 batch, pushed to `arena/0fc404eb-capri`.
