# Market Intelligence Research Core

Status: **point-in-time research foundation with storage, prices, event studies, surprise datasets, scenario forecasting and report assembly; no live feed, trained model, or trading signal**.

This module is isolated under `research/` and is not part of Capri's production runtime. It has no network access, broker integration, API keys, paid dependencies or order execution. The whole module uses only the Python standard library.

## What exists

**Events and surprises** (`core.py`)
- Immutable, versioned `MarketEvent` records.
- Separate underlying event occurrence, source publication, version-availability and collector-observation timestamps.
- UTC normalization and rejection of timezone-naive timestamps.
- Point-in-time selection of the latest event version known at a decision timestamp.
- Raw and direction-adjusted numeric surprise calculations.
- Probability-weighted scenario return, simple returns and benchmark-relative abnormal returns.

**Persistent storage** (`storage.py`)
- Deterministic, hash-tagged event serialization.
- Append-only, hash-chained JSONL `EventStore`: a correction is appended, never overwritten.
- Load-time verification of content hashes and the chain, so tampering or gaps are detected.

**Prices and corporate actions** (`prices.py`)
- Point-in-time `PriceSeries` with `as_of` visibility (no future price leakage).
- OHLCV `PriceObservation` validation.
- Retroactive split and dividend adjustment for continuous adjusted returns.
- Benchmark-relative return and multi-instrument `aligned_returns`.

**Event studies** (`event_windows.py`)
- `EventWindow` construction around an event timestamp.
- OLS market model (`alpha`, `beta`, `r_squared`) fit on a separate estimation window.
- Market-model abnormal returns, event-window returns, and cumulative abnormal return (CAR).

**Surprise datasets** (`datasets.py`)
- `EarningsRecord` and `MacroReleaseRecord` with direction-aware surprises.
- Point-in-time `ForecastSnapshot` (consensus, dispersion, analyst count) with `snapshot_at` lookup.
- `SurpriseDataset` aggregation and `forecast_dispersion`.

**Forecasting and scoring** (`forecasting.py`)
- `Scenario` and `ScenarioForecast` with expected return, variance and volatility.
- `PredictionScorecard`: Brier score, log loss, direction accuracy, and calibration bins for out-of-sample scoring.

**News- and event-driven prediction** (`news_signals.py`)
- The "how do you predict from news and events" teaching layer, built on the
  primitives above. Fully transparent and standard-library only.
- `classify_event`: turns a news headline into a semantic category with a
  directional lean via an inspectable lexicon, scaled by source-tier trust.
- `build_features`: assembles the "many aspects" feature vector — sentiment,
  standardized surprise, recency, source quality, category diversity,
  intensity — using only events available before the decision time
  (point-in-time, no leakage).
- `SignalModel` / `generate_forecast`: maps the composite score through a
  logistic curve into a probability-weighted bullish/flat/bearish scenario
  forecast with expected return and explicit invalidation conditions.
- `WalkForwardValidator`: the honest validation step. Expanding-window
  folds train on the past and score the next slice out of sample, with a
  final holdout scored once and never tuned on. This is what separates a
  real method from a backtest that lies.
- `cross_asset_transmission`: propagates a source event's lean to correlated
  instruments, dampened by a transmission factor, so macro/sector events
  can be followed across a basket rather than a single name.
- `calibrate_probability`: recalibrates a predicted probability against the
  empirical up-rate in the scorecard's calibration bins, so confidence is
  measured rather than assumed.
- A runnable `_demo()` (`python -m market_intelligence.news_signals`) shows
  the whole pipeline on synthetic data. It is illustrative, not real market
  data and not financial advice.

**Structured knowledge prediction system** (`knowledge.py`)
- A stdlib-only **knowledge prediction system** designed to be consumed by AI
  agents and LLMs. It codifies the prediction methodology as structured,
  machine-readable Capri knowledge and grounds predictions in that knowledge
  (retrieval-augmented reasoning, not a black box).
- `KnowledgeEntry` records carry a stable `id`, `kind`, `topic`, `statement`,
  `detail`, `tags`, `confidence`, `applies_to`, and `related` (cross-links),
  forming a lightweight knowledge graph.
- `KnowledgeBase.retrieve(query, top_k)` ranks entries by transparent
  keyword/tag relevance so an agent pulls only the knowledge it needs.
- `to_dict()` / `to_json()` emit a clean `capri-knowledge/v2` JSON schema for
  programmatic ingestion; `render_for_llm()` produces a compact, labeled
  context block optimized for LLM reasoning.
- `KnowledgePredictor.predict(query)` retrieves relevant knowledge and returns
  a structured, auditable `KnowledgePrediction` (direction, capped confidence,
  reasoning, invalidation, caveats, and the knowledge IDs used) — with honesty
  caveats wired in so it cannot overstate. `python -m market_intelligence.knowledge`
  demos the full system.
- `build_extended_prediction_knowledge()` adds deeper practical knowledge:
  per-category event deep-dives (earnings, guidance, product, regulatory,
  management, m&a, macro, litigation), feature-aspect definitions, failure modes
  (look-ahead, overfitting, survivorship, regime drift, overconfidence, costs,
  rumor-chasing, stale decay, confounded events, calibration neglect), risk
  management rules, evaluation metrics (Brier, log loss, direction accuracy,
  calibration), and LLM/agent usage guardrails. `build_full_prediction_knowledge()`
  combines core + extended into the complete 67-entry base.

**Reporting** (`reporting.py`)
- `MarketIntelligenceReport` assembling the standard nine-section report: market situation, developments, expectations, fundamental impact, technical/positioning, cross-market impact, prediction, risk/invalidation, and sourced verification.

A correction is represented as a new event version with the same `source_event_id` and a later `available_at`. Do not overwrite an earlier version. This is necessary to reconstruct what the market could have known at a historical decision time.

## First supported use

A caller can create event records from a verified company announcement, SEC filing, or macro release, then call `events_as_of(records, decision_at)` before building any features. This prevents a future announcement or later correction from leaking into an earlier prediction.

Example:

```python
from datetime import datetime, timezone
from market_intelligence import MarketEvent, events_as_of

event = MarketEvent(
    event_id="sec-8k-2026-001-v1",
    source_event_id="sec-8k-2026-001",
    instrument="NASDAQ:NVDA",
    category="earnings",
    headline="Quarterly results",
    source_name="Company investor relations",
    source_url="https://example.com/investors/news",
    source_tier="primary",
    published_at=datetime(2026, 11, 28, 10, 0, tzinfo=timezone.utc),
    available_at=datetime(2026, 11, 28, 10, 0, tzinfo=timezone.utc),
    observed_at=datetime(2026, 11, 28, 10, 1, tzinfo=timezone.utc),
)

known_at_decision = events_as_of(
    [event], datetime(2026, 11, 28, 10, 0, 30, tzinfo=timezone.utc)
)
```

The example is illustrative; it is not a real announcement.

## What does not exist yet

- News discovery, scraping, or live source adapters (the `SOURCES.md` register documents access and limits; no provider is called).
- Automated market price-history ingestion (price data is supplied by the caller).
- Automated consensus-estimate history collection (snapshots are supplied by the caller).
- Macro-release calendars and vintage-aware automated adapters.
- Event classification, entity resolution, deduplication and claim extraction.
- Trained probabilistic models, factor/market-model estimation on real data, or walk-forward model selection.
- Dashboards, alerts, background scheduling or broker connections.

Do not describe the current module as an AI prediction engine. It is a transparent foundation for preserving point-in-time evidence and calculating defensible quantities; the forecasting and scoring layers measure whether a method works rather than asserting that it does.

## Research sequence

1. ✅ Stabilize timestamp and source-version contracts. (`core.py`)
2. ✅ Add validated deterministic event serialization and append-only storage. (`storage.py`)
3. ⬜ Add source adapters only after documenting access, cost, rate limits, licensing and historical coverage. (`SOURCES.md` documents the landscape; no adapter is implemented.)
4. ✅ Build point-in-time price and benchmark series with corporate-action adjustment. (`prices.py`)
5. ✅ Implement event windows and market-model abnormal returns. (`event_windows.py`)
6. ✅ Build earnings and macro surprise datasets, including snapshots and forecast dispersion. (`datasets.py`)
7. ✅ Add event categories and a transparent news-to-signal prediction layer (classification, features, forecast) with actual publication lags handled via point-in-time selection. (`news_signals.py`)
8. ✅ Add walk-forward out-of-sample validation with a final holdout, so a method's quality is measured rather than asserted. (`news_signals.WalkForwardValidator`, `forecasting.PredictionScorecard`)
9. ✅ Keep paper research separate from real-money execution. (Module is isolated under `research/` with no execution path.)

## Validation rules

- All timestamps are timezone-aware and normalized to UTC.
- Store publication time, correction/version availability and ingestion/observation time separately.
- Use only data available at the prediction cutoff.
- Preserve first releases and later revisions as distinct vintages.
- Keep consensus as it stood before the release, not a value revised after it.
- Exclude overlapping/confounded events or model them explicitly.
- Include splits, dividends, delistings, trading halts, market hours and benchmark alignment.
- Include spread, commission, slippage, borrow/funding, market impact and realistic execution delays in any later strategy simulation.
- Keep chronological train/validation/test splits and an untouched final holdout.
- Report sample sizes, uncertainty, calibration and regime-specific results.
- Record failed experiments; do not tune on the final holdout.

## Runtime and verification

The repository supports Python 3.15.x. The whole module uses only the standard library. The committed contract tests cover every layer (157 tests across core, storage, prices, event windows, datasets, forecasting, news signals, knowledge and reporting) and run offline via `python -m unittest discover -s tests`. The repository's full quality workflow is the authoritative verification gate.
