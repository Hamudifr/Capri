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

## Combined suite

All four compose with the Verified Research Pipeline and the prior stack.
Combined suite (this batch + prior capability modules): **285 tests green**.

Run: `python -m unittest tests.test_audit_report tests.test_memory_retrieval
tests.test_forecasting tests.test_pagination tests.test_agent_pipeline
tests.test_provenance tests.test_proof tests.test_swarm tests.test_swarm_learning
tests.test_swarm_eval tests.test_source_adapters tests.test_authz_matrix`
