"""News- and event-driven stock-movement prediction: a transparent teaching layer.

This module is the "how do you actually predict from news and events" layer,
built on top of the point-in-time foundation in ``core.py``, ``prices.py``,
``event_windows.py`` and ``forecasting.py``. It is deliberately transparent:
every signal is a sum of explainable, weighted components — no black box, no
network, no third-party dependency. The standard library only.

The pipeline, in order:

1. **Classify** each news event into a semantic category with a directional
   lean (positive / negative / neutral) using a lexicon. This is the
   "understand the news" step.
2. **Build features** from the events that were actually available before a
   decision timestamp: sentiment, surprise, source quality, recency,
   intensity, and cross-asset transmission. This is the "many aspects" step.
3. **Generate a forecast** by combining features into a composite score and
   mapping it to a probability-weighted set of scenarios (up / flat / down)
   with an expected return and invalidation conditions.
4. **Validate honestly** with walk-forward evaluation: train on the past,
   predict the next slice, score it out of sample, and keep a final holdout
   that is never tuned on. This is the step that separates a real method
   from a backtest that lies.

What this module is NOT:
- It is not a live data feed. Events and prices are supplied by the caller.
- It is not a trained neural model. The lexicon and weights are explicit and
  editable so you can see and question every input.
- It is not financial advice or an execution path. It is a research and
  learning tool under ``research/``, isolated from the runtime.

The single most important lesson in this file: **a forecast is only as good
as its out-of-sample validation.** A signal that looks brilliant in
backtest and fails live is the norm, not the exception, because markets are
non-stationary. Walk-forward evaluation is how you find out before you
believe it.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Iterable, Mapping, Sequence

from .core import MarketEvent, events_as_of, parse_utc_timestamp
from .forecasting import (
    PredictionScorecard,
    Scenario,
    ScenarioForecast,
)


# ---------------------------------------------------------------------------
# 1. Event classification: turning news text into a directional category
# ---------------------------------------------------------------------------

# Semantic event categories. Each carries a default directional lean and a
# set of lexicon triggers. The lean is a starting prior; the lexicon
# refines it from the actual headline.
EVENT_CATEGORIES: dict[str, dict] = {
    "earnings": {
        "default_lean": 0.0,  # depends on the surprise, computed separately
        "keywords": {
            "beat": 1.0, "beats": 1.0, "surpassed": 1.0, "above estimates": 1.0,
            "missed": -1.0, "misses": -1.0, "below estimates": -1.0,
            "record revenue": 1.0, "record profit": 1.0, "loss": -1.0,
            "profit": 0.5, "revenue": 0.0, "guidance": 0.0,
        },
    },
    "guidance": {
        "default_lean": 0.0,
        "keywords": {
            "raises guidance": 1.0, "raises outlook": 1.0, "upgrades outlook": 1.0,
            "cuts guidance": -1.0, "lowers outlook": -1.0, "downgrades outlook": -1.0,
            "withdraws guidance": -1.0, "suspends guidance": -1.0,
        },
    },
    "product": {
        "default_lean": 0.5,
        "keywords": {
            "launch": 1.0, "launches": 1.0, "unveils": 1.0, "introduces": 1.0,
            "breakthrough": 1.0, "approval": 1.0, "approved": 1.0,
            "delay": -1.0, "delays": -1.0, "setback": -1.0, "halt": -1.0,
        },
    },
    "regulatory": {
        "default_lean": -0.5,
        "keywords": {
            "investigation": -1.0, "probe": -1.0, "fine": -1.0, "fined": -1.0,
            "charges": -1.0, "settlement": 0.5, "approval": 1.0, "cleared": 1.0,
            "ban": -1.0, "blocked": -1.0,
        },
    },
    "management": {
        "default_lean": 0.0,
        "keywords": {
            "ceo resigns": -1.0, "resigns": -1.0, "steps down": -1.0,
            "appoints": 0.5, "hires": 0.5, "buyback": 1.0, "buybacks": 1.0,
            "dividend": 0.5, "raises dividend": 1.0, "cuts dividend": -1.0,
        },
    },
    "ma": {
        "default_lean": 0.4,
        "keywords": {
            "acquires": 1.0, "acquisition": 0.8, "merger": 0.8, "to buy": 1.0,
            "deal": 0.3, "spinoff": 0.3, "buyout": 0.6,
        },
    },
    "macro": {
        "default_lean": 0.0,
        "keywords": {
            "inflation": 0.0, "rate": 0.0, "gdp": 0.0, "employment": 0.0,
            "cpi": 0.0, "fed": 0.0, "stimulus": 1.0, "recession": -1.0,
        },
    },
    "litigation": {
        "default_lean": -0.6,
        "keywords": {
            "lawsuit": -1.0, "sued": -1.0, "sue": -1.0, "lawsuit filed": -1.0,
            "settles": 0.5, "settlement": 0.5,
        },
    },
}

# Source-tier weights: how much to trust a signal from each source tier.
# Primary filings and company announcements carry the most weight;
# unverified chatter carries almost none.
SOURCE_TIER_WEIGHT: dict[str, float] = {
    "primary": 1.0,
    "official_secondary": 0.8,
    "reputable_secondary": 0.6,
    "community": 0.2,
    "unverified": 0.1,
}

# Words that intensify or dampen a headline's lean.
INTENSIFIERS = {"very": 1.5, "extremely": 1.8, "sharp": 1.4, "massive": 1.5}
DAMPENERS = {"slightly": 0.6, "marginally": 0.6, "mild": 0.7}


@dataclass(frozen=True)
class EventClassification:
    """The result of classifying one event's headline into a category + lean."""

    event_id: str
    category: str
    lean: float  # -1 (very bearish) .. +1 (very bullish)
    matched_keywords: tuple[str, ...]
    source_weight: float


def classify_event(event: MarketEvent) -> EventClassification:
    """Classify a news event into a category and a directional lean.

    The lean is a heuristic: the category's default lean is adjusted by any
    lexicon keywords found in the headline, scaled by the source tier's
    trust weight. This is intentionally simple and fully inspectable — you
    can read exactly which words drove the score. A production system would
    replace the lexicon with a trained classifier, but the pipeline shape
    (classify -> feature -> signal -> validate) stays the same.
    """
    if not isinstance(event, MarketEvent):
        raise TypeError("classify_event requires a MarketEvent")

    headline = event.headline.lower()
    category = event.category if event.category in EVENT_CATEGORIES else "macro"
    spec = EVENT_CATEGORIES[category]

    matched: list[str] = []
    lean = float(spec["default_lean"])
    keywords: dict[str, float] = spec["keywords"]
    # Longest-match first so "raises guidance" wins over a bare "guidance".
    for phrase in sorted(keywords, key=len, reverse=True):
        if phrase in headline:
            matched.append(phrase)
            # Scale by simple intensifier/dampener presence near the phrase.
            scale = 1.0
            for intensifier in INTENSIFIERS:
                if intensifier in headline:
                    scale = max(scale, INTENSIFIERS[intensifier])
            for dampener in DAMPENERS:
                if dampener in headline:
                    scale = min(scale, DAMPENERS[dampener])
            lean += keywords[phrase] * scale

    # Clamp to [-1, 1] and apply the source-tier trust weight.
    lean = max(-1.0, min(1.0, lean))
    weight = SOURCE_TIER_WEIGHT.get(event.source_tier, 0.1)
    return EventClassification(
        event_id=event.event_id,
        category=category,
        lean=lean * weight,
        matched_keywords=tuple(matched),
        source_weight=weight,
    )


# ---------------------------------------------------------------------------
# 2. Feature engineering: combining many aspects into one vector
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class FeatureVector:
    """The composite features derived from events available at a decision time.

    Each field is a transparent, inspectable component. The composite
    ``score`` is what the signal model turns into a forecast.
    """

    decision_at: datetime
    sentiment_score: float   # sum of directional leans, weighted
    surprise_score: float    # standardized surprise contribution (0 if none)
    intensity: float         # how many events, normalized
    recency_score: float     # how recent the events are (0..1)
    source_quality: float    # mean source-tier weight
    category_diversity: float  # breadth of event categories (0..1)
    score: float             # weighted composite


# Weights for the composite score. These are explicit choices; tune them on
# VALIDATION data only, never on the final holdout.
DEFAULT_SCORE_WEIGHTS: dict[str, float] = {
    "sentiment": 0.50,
    "surprise": 0.25,
    "recency": 0.10,
    "source_quality": 0.05,
    "category_diversity": 0.05,
    "intensity": 0.05,
}


def build_features(
    events: Iterable[MarketEvent],
    decision_at: str | datetime,
    *,
    surprise: float = 0.0,
    weights: dict[str, float] | None = None,
    reference_time: datetime | None = None,
) -> FeatureVector:
    """Build a feature vector from events available at ``decision_at``.

    Only events whose ``available_at`` is <= ``decision_at`` are used
    (point-in-time). The ``surprise`` argument carries a precomputed
    standardized surprise (from ``core.compute_surprise``) for numeric
    events like earnings; it is 0 when there is no numeric surprise.

    ``reference_time`` defaults to ``decision_at`` and is used to compute
    recency. Pass a later time only if you are deliberately studying a
    window; otherwise leakage occurs.
    """
    cutoff = parse_utc_timestamp(decision_at)
    known = events_as_of(events, cutoff)
    if not known:
        return FeatureVector(
            decision_at=cutoff,
            sentiment_score=0.0,
            surprise_score=0.0,
            intensity=0.0,
            recency_score=0.0,
            source_quality=0.0,
            category_diversity=0.0,
            score=0.0,
        )

    classifications = [classify_event(event) for event in known]
    sentiment = math.fsum(c.lean for c in classifications)
    source_quality = math.fsum(c.source_weight for c in classifications) / len(classifications)

    categories = {c.category for c in classifications}
    category_diversity = len(categories) / len(EVENT_CATEGORIES)

    ref = parse_utc_timestamp(reference_time) if reference_time is not None else cutoff
    # Recency: 1.0 if an event happened at the decision time, decaying to 0
    # over a 30-day horizon.
    age = (ref - max(e.available_at for e in known)).total_seconds()
    recency = max(0.0, 1.0 - age / (30 * 86400.0))

    intensity = min(1.0, len(known) / 10.0)

    effective_weights = DEFAULT_SCORE_WEIGHTS if weights is None else weights
    composite = (
        effective_weights["sentiment"] * sentiment
        + effective_weights["surprise"] * surprise
        + effective_weights["recency"] * recency
        + effective_weights["source_quality"] * source_quality
        + effective_weights["category_diversity"] * category_diversity
        + effective_weights["intensity"] * intensity
    )
    return FeatureVector(
        decision_at=cutoff,
        sentiment_score=sentiment,
        surprise_score=float(surprise),
        intensity=intensity,
        recency_score=recency,
        source_quality=source_quality,
        category_diversity=category_diversity,
        score=composite,
    )


# ---------------------------------------------------------------------------
# 2b. Cross-asset transmission: propagating events across correlated assets
# ---------------------------------------------------------------------------

def cross_asset_transmission(
    source_lean: float,
    correlations: Mapping[str, float],
    *,
    dampening: float = 0.6,
) -> dict[str, float]:
    """Propagate a source event's lean to correlated instruments.

    A macro or sector event rarely affects one instrument alone. This
    spreads a source lean to other instruments proportionally to their
    correlation with the source, dampened by a transmission lag factor.

    ``correlations`` maps instrument -> correlation coefficient in
    [-1, 1] with the source instrument. The source itself receives the
    full lean; correlated instruments receive ``dampening * corr * lean``.
    Returns a mapping of instrument -> propagated lean.
    """
    result: dict[str, float] = {}
    for instrument, corr in correlations.items():
        if not -1.0 <= corr <= 1.0:
            raise ValueError("correlation must be between -1 and 1")
        propagated = dampening * corr * source_lean
        result[instrument] = max(-1.0, min(1.0, propagated))
    return result


# ---------------------------------------------------------------------------
# 2c. Probability calibration: making confidence trustworthy
# ---------------------------------------------------------------------------

def calibrate_probability(
    predicted: float,
    scorecard: "PredictionScorecard",
    *,
    min_count: int = 5,
) -> float:
    """Recalibrate a predicted probability using empirical reliability.

    A model can be well-directed but overconfident: it says 0.80 but is
    right only 60% of the time. This function adjusts a prediction toward
    the empirical up-rate observed in the scorecard's calibration bins,
    weighted by how many samples back that bin has.

    Bins with fewer than ``min_count`` samples fall back to the overall
    empirical up-rate; with no records at all, the prediction is returned
    unchanged. This is a simple, transparent isotonic-style adjustment.
    """
    if not scorecard.records:
        return predicted
    records = scorecard.records
    overall_up = sum(1.0 for _, r in records if r > 0) / len(records)
    bins = scorecard.calibration(bins=5)
    # Find the bin the prediction falls into.
    target_bin = None
    for center, _predicted, count, rate in bins:
        if abs(center - predicted) <= 0.1:
            target_bin = (count, rate)
            break
    if target_bin is None or target_bin[0] < min_count:
        return max(0.05, min(0.95, overall_up))
    _count, rate = target_bin
    return max(0.05, min(0.95, rate))


# ---------------------------------------------------------------------------
# 3. Signal -> forecast: mapping a composite score to scenarios
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class SignalModel:
    """A transparent model mapping a feature score to a bullish probability.

    The score is squashed through a logistic curve into a probability in
    [0, 1]. The ``scale`` and ``bias`` control how sensitive the model is:
    a larger scale makes the model more confident (and more wrong when it
    is wrong). ``scale`` and ``bias`` must be fit on validation data only.
    """

    scale: float = 1.0
    bias: float = 0.0

    def bullish_probability(self, score: float) -> float:
        """Map a composite score to a bullish probability via the logistic curve."""
        # Numerical-stable logistic.
        if score * self.scale + self.bias >= 0:
            z = score * self.scale + self.bias
            return 1.0 / (1.0 + math.exp(-z))
        z = -(score * self.scale + self.bias)
        return math.exp(-z) / (1.0 + math.exp(-z))


def generate_forecast(
    features: FeatureVector,
    *,
    model: SignalModel | None = None,
    horizon_return: float = 0.02,
) -> ScenarioForecast:
    """Convert a feature vector into a probability-weighted scenario forecast.

    Three scenarios: bullish, flat, bearish. The bullish probability is
    high when the composite score is high; the bearish probability is high
    when it is low. The flat probability is the remainder. Expected returns
    are scaled by the horizon. Invalid conditions are stated explicitly so a
    forecast can be invalidated rather than held forever.
    """
    model = model or SignalModel()
    # Bullish and bearish are independent logistic reads of the score and
    # its negation, so direction follows the signal's sign.
    p_bull = model.bullish_probability(features.score)
    p_bear = model.bullish_probability(-features.score)
    # Keep a floor of "uncertainty" so no forecast is ever 100% confident.
    p_bull = max(0.05, min(0.95, p_bull))
    p_bear = max(0.05, min(0.95, p_bear))
    p_flat = max(0.0, 1.0 - p_bull - p_bear)
    # Renormalize if the floors pushed the total over one.
    total = p_bull + p_bear + p_flat
    if total > 0:
        p_bull, p_bear, p_flat = p_bull / total, p_bear / total, p_flat / total

    scenarios = (
        Scenario(name="bullish", probability=p_bull, return_value=horizon_return),
        Scenario(name="flat", probability=p_flat, return_value=0.0),
        Scenario(name="bearish", probability=p_bear, return_value=-horizon_return),
    )
    return ScenarioForecast(
        instrument=features.decision_at.isoformat(),
        decision_at=features.decision_at,
        scenarios=scenarios,
        invalidation=(
            "a new primary event contradicts the current sentiment",
            "the surprise component flips sign vs consensus",
            "recency decays below the invalidation threshold",
        ),
    )


# ---------------------------------------------------------------------------
# 4. Walk-forward validation: the honest way to know if it works
# ---------------------------------------------------------------------------

@dataclass
class WalkForwardResult:
    """Outcome of a walk-forward evaluation of a signal model."""

    scorecard: PredictionScorecard
    folds: list[dict] = field(default_factory=list)
    final_holdout_score: dict | None = None

    def summary(self) -> dict[str, float]:
        return self.scorecard.summary()


class WalkForwardValidator:
    """Evaluate a signal model with expanding-window walk-forward folds.

    The data is split chronologically into folds. For each fold:
      - the model parameters are fit on all data BEFORE the fold (training),
      - the model predicts the fold (validation),
      - predictions are scored against realized outcomes (out-of-sample).

    A final holdout is reserved and scored only once, at the very end, and
    never used to tune parameters. This is the discipline that prevents
    overfitting and gives a realistic estimate of live performance.

    The validator works on (decision_at, realized_return) pairs where each
    decision has a feature vector and a subsequent realized return.
    """

    def __init__(
        self,
        *,
        n_folds: int = 5,
        holdout_fraction: float = 0.2,
    ) -> None:
        if n_folds < 2:
            raise ValueError("n_folds must be at least two")
        if not 0.0 < holdout_fraction < 0.5:
            raise ValueError("holdout_fraction must be between 0 and 0.5")
        self.n_folds = n_folds
        self.holdout_fraction = holdout_fraction

    def run(
        self,
        samples: Sequence[tuple[FeatureVector, float]],
    ) -> WalkForwardResult:
        """Run walk-forward evaluation over chronological samples.

        Each sample is (feature_vector, realized_return). Samples must be
        chronologically ordered. The realized return is the actual return
        that followed the decision — the ground truth we score against.
        """
        if len(samples) < self.n_folds + 2:
            raise ValueError("too few samples for the requested folds")

        n = len(samples)
        n_holdout = max(1, int(n * self.holdout_fraction))
        train_plus_val = samples[: n - n_holdout]
        holdout = samples[n - n_holdout :]

        scorecard = PredictionScorecard()
        folds: list[dict] = []
        fold_size = max(1, len(train_plus_val) // self.n_folds)

        for i in range(self.n_folds):
            start = i * fold_size
            end = (i + 1) * fold_size if i < self.n_folds - 1 else len(train_plus_val)
            if start >= len(train_plus_val):
                break
            train = train_plus_val[:start]
            val = train_plus_val[start:end]
            if not train or not val:
                continue
            # Fit scale/bias on training data by matching the mean score to
            # the mean realized direction (a simple, transparent fit).
            model = self._fit(train)
            # Predict and score the validation fold out of sample.
            fold_scorecard = PredictionScorecard()
            for features, realized in val:
                p_bull = model.bullish_probability(features.score)
                fold_scorecard.add(p_bull, realized)
                scorecard.add(p_bull, realized)
            folds.append({
                "fold": i,
                "train_size": len(train),
                "val_size": len(val),
                "scale": model.scale,
                "bias": model.bias,
                "direction_accuracy": fold_scorecard.direction_accuracy(),
                "brier_score": fold_scorecard.brier_score(),
            })

        # Final holdout: score once, never tune on it.
        holdout_scorecard = PredictionScorecard()
        if holdout:
            # Use the last fitted model (trained on everything before holdout).
            model = self._fit(train_plus_val)
            for features, realized in holdout:
                p_bull = model.bullish_probability(features.score)
                holdout_scorecard.add(p_bull, realized)
        final_holdout = holdout_scorecard.summary() if holdout else None

        return WalkForwardResult(
            scorecard=scorecard,
            folds=folds,
            final_holdout_score=final_holdout,
        )

    @staticmethod
    def _fit(
        samples: Sequence[tuple[FeatureVector, float]],
    ) -> SignalModel:
        """Fit scale/bias so the model's mean bullish probability matches the
        mean realized-up rate in the training sample.

        This is a deliberately simple, transparent fit. A real model would
        use logistic regression or a richer model — but the walk-forward
        discipline is identical regardless of the model's complexity.
        """
        if not samples:
            return SignalModel()
        up_rate = sum(1.0 for _, r in samples if r > 0) / len(samples)
        # Map the target up-rate to a logistic z so the model is centered.
        # logit(p) = log(p / (1 - p)); guard against 0/1.
        p = min(max(up_rate, 0.01), 0.99)
        target_z = math.log(p / (1.0 - p))
        # Use a fixed scale and set bias to hit the target mean probability
        # at the mean training score.
        mean_score = math.fsum(f.score for f, _ in samples) / len(samples)
        bias = target_z - mean_score
        return SignalModel(scale=1.0, bias=bias)


# ---------------------------------------------------------------------------
# Demo: run the whole pipeline on synthetic data so you can see it work
# ---------------------------------------------------------------------------

def _demo() -> None:
    """Build a small synthetic news stream and run the full pipeline.

    The data is synthetic and illustrative only — it is NOT real market data
    and NOT a prediction of any real instrument. Its purpose is to show the
    pipeline end to end and demonstrate walk-forward validation.
    """
    from datetime import timezone

    base = datetime(2026, 1, 1, tzinfo=timezone.utc)

    # Synthetic events: (days_offset, category, headline, tier, lean_true).
    event_specs = [
        (0, "earnings", "Company beats estimates with record profit", "primary", 1.0),
        (5, "guidance", "Company raises guidance for the next quarter", "primary", 1.0),
        (10, "product", "Company launches a breakthrough product", "official_secondary", 0.8),
        (15, "regulatory", "Regulator opens an investigation", "reputable_secondary", -0.8),
        (20, "management", "CEO resigns amid strategic disagreement", "reputable_secondary", -1.0),
        (25, "ma", "Company acquires a competitor in a major deal", "primary", 0.7),
        (30, "earnings", "Company misses estimates and cuts guidance", "primary", -1.0),
        (35, "litigation", "Company sued over product safety", "reputable_secondary", -0.9),
        (40, "guidance", "Company raises outlook after strong demand", "primary", 1.0),
        (45, "product", "Company unveils a new platform", "official_secondary", 0.7),
    ]

    events: list[MarketEvent] = []
    for i, (day_offset, category, headline, tier, _true) in enumerate(event_specs):
        ts = base + timedelta(days=day_offset)
        events.append(
            MarketEvent(
                event_id=f"demo-{i}-v1",
                source_event_id=f"demo-{i}",
                instrument="NASDAQ:DEMO",
                category=category,
                headline=headline,
                source_name="Synthetic demo source",
                source_url="https://example.invalid/demo",
                source_tier=tier,
                published_at=ts,
                available_at=ts,
                observed_at=ts + timedelta(minutes=1),
            )
        )

    # Build daily decision samples: each day, build features from events
    # available so far, and attach a synthetic realized return that follows
    # the true lean with noise (so the signal has real but imperfect signal).
    samples: list[tuple[FeatureVector, float]] = []
    for day in range(0, 60):
        decision_at = base + timedelta(days=day)
        features = build_features(events, decision_at)
        # Synthetic realized return: driven by recent true lean + noise.
        recent = [s for s in event_specs if s[0] <= day]
        true_lean = (
            sum(s[4] for s in recent[-3:]) / max(1, len(recent[-3:]))
            if recent else 0.0
        )
        # Deterministic pseudo-noise from the day index (no randomness so
        # the demo is reproducible).
        noise = ((day * 37) % 100) / 100.0 - 0.5
        realized = true_lean * 0.02 + noise * 0.01
        samples.append((features, realized))

    print("=" * 68)
    print("NEWS-DRIVEN STOCK-MOVEMENT PREDICTION — DEMO (SYNTHETIC DATA)")
    print("=" * 68)
    print(f"Synthetic events: {len(events)} | decision samples: {len(samples)}")
    print()

    # Show classification on a couple of events.
    print("--- Example classifications ---")
    for event in events[:3]:
        c = classify_event(event)
        print(
            f"  [{c.category:<11}] lean={c.lean:+.2f}  "
            f"keywords={list(c.matched_keywords)}  :: {event.headline}"
        )
    print()

    # Show one forecast.
    last_features = samples[-1][0]
    forecast = generate_forecast(last_features)
    print("--- Example forecast (latest decision) ---")
    print(f"  composite score: {last_features.score:+.3f}")
    for scenario in forecast.scenarios:
        print(
            f"  {scenario.name:<8} p={scenario.probability:.2f}  "
            f"return={scenario.return_value:+.3f}"
        )
    print(f"  expected return: {forecast.expected_return:+.4f}")
    print(f"  invalidation: {forecast.invalidation[0]}")
    print()

    # Cross-asset transmission: how the source lean spreads to correlated
    # instruments (a macro/sector event rarely hits one name alone).
    print("--- Cross-asset transmission (source lean to correlated names) ---")
    source_lean = last_features.score
    transmission = cross_asset_transmission(
        source_lean,
        {"NASDAQ:DEMO": 1.0, "NASDAQ:PEER_A": 0.7, "NASDAQ:PEER_B": -0.4},
    )
    for instrument, lean in transmission.items():
        marker = "source" if instrument == "NASDAQ:DEMO" else "peer"
        print(f"  {instrument:<14} ({marker}): propagated lean={lean:+.3f}")
    print()

    # Walk-forward validation — the honest part.
    validator = WalkForwardValidator(n_folds=5, holdout_fraction=0.2)
    result = validator.run(samples)
    print("--- Walk-forward validation (out-of-sample) ---")
    print(f"  folds: {len(result.folds)}")
    for fold in result.folds:
        print(
            f"    fold {fold['fold']}: train={fold['train_size']:>3} "
            f"val={fold['val_size']:>2}  "
            f"dir_acc={fold['direction_accuracy']:.2f}  "
            f"brier={fold['brier_score']:.3f}"
        )
    print()
    s = result.summary()
    print(f"  overall direction accuracy: {s['direction_accuracy']:.2f}")
    print(f"  overall Brier score:       {s['brier_score']:.3f}")
    print(f"  overall log loss:          {s['log_loss']:.3f}")
    if result.final_holdout_score:
        h = result.final_holdout_score
        print()
        print("--- Final holdout (scored once, never tuned on) ---")
        print(f"  holdout direction accuracy: {h['direction_accuracy']:.2f}")
        print(f"  holdout Brier score:       {h['brier_score']:.3f}")
    print()

    # Probability calibration: is the model's confidence trustworthy?
    print("--- Probability calibration ---")
    calibrated_p = calibrate_probability(
        forecast.scenarios[0].probability, result.scorecard,
    )
    print(f"  raw bullish probability:  {forecast.scenarios[0].probability:.3f}")
    print(f"  calibrated bullish prob.: {calibrated_p:.3f}")
    print(f"  calibration samples:      {len(result.scorecard.records)}")
    print()
    print("Reminder: this is synthetic demo data. Real markets are")
    print("non-stationary, noisy, and far harder to predict out of sample.")
    print("=" * 68)


if __name__ == "__main__":
    _demo()
