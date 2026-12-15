"""Contract tests for the news- and event-driven prediction layer.

Covers event classification, feature engineering, signal-to-forecast
mapping, and walk-forward validation.
"""

from __future__ import annotations

import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

RESEARCH_ROOT = Path(__file__).resolve().parents[1] / "research"
sys.path.insert(0, str(RESEARCH_ROOT))

from market_intelligence.core import MarketEvent  # noqa: E402
from market_intelligence.forecasting import PredictionScorecard  # noqa: E402
from market_intelligence.news_signals import (  # noqa: E402
    EVENT_CATEGORIES,
    FeatureVector,
    SignalModel,
    WalkForwardValidator,
    build_features,
    calibrate_probability,
    classify_event,
    cross_asset_transmission,
    generate_forecast,
)


def stamp(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def event(
    event_id: str,
    *,
    category: str = "earnings",
    headline: str = "Company reports results",
    tier: str = "primary",
    instrument: str = "NASDAQ:DEMO",
    days: int = 0,
    base: datetime | None = None,
) -> MarketEvent:
    base = base or datetime(2026, 1, 1, tzinfo=timezone.utc)
    ts = base + timedelta(days=days)
    return MarketEvent(
        event_id=event_id,
        source_event_id=event_id.rsplit("-v", 1)[0],
        instrument=instrument,
        category=category,
        headline=headline,
        source_name="Test source",
        source_url="https://example.com/news",
        source_tier=tier,
        published_at=ts,
        available_at=ts,
        observed_at=ts + timedelta(minutes=1),
    )


class ClassificationTests(unittest.TestCase):
    def test_positive_earnings_beat(self) -> None:
        c = classify_event(
            event("e1", category="earnings", headline="Company beats estimates with record profit")
        )
        self.assertEqual(c.category, "earnings")
        self.assertGreater(c.lean, 0.0)
        self.assertIn("beats", c.matched_keywords)

    def test_negative_earnings_miss(self) -> None:
        c = classify_event(
            event("e2", category="earnings", headline="Company misses estimates")
        )
        self.assertLess(c.lean, 0.0)

    def test_guidance_raise_is_positive(self) -> None:
        c = classify_event(
            event("e3", category="guidance", headline="Company raises guidance")
        )
        self.assertGreater(c.lean, 0.0)

    def test_guidance_cut_is_negative(self) -> None:
        c = classify_event(
            event("e4", category="guidance", headline="Company cuts guidance")
        )
        self.assertLess(c.lean, 0.0)

    def test_source_tier_weights_lean(self) -> None:
        # Same headline, primary vs unverified: primary carries more weight.
        primary = classify_event(
            event("e5", headline="Company beats estimates", tier="primary")
        )
        unverified = classify_event(
            event("e6", headline="Company beats estimates", tier="unverified")
        )
        self.assertGreater(primary.lean, unverified.lean)
        self.assertAlmostEqual(primary.source_weight, 1.0)
        self.assertAlmostEqual(unverified.source_weight, 0.1)

    def test_intensifier_boosts_lean(self) -> None:
        plain = classify_event(
            event("e7", headline="Company beats estimates", tier="primary")
        )
        intensified = classify_event(
            event("e8", headline="Company very sharply beats estimates", tier="primary")
        )
        self.assertGreaterEqual(intensified.lean, plain.lean)

    def test_unknown_category_falls_back_to_macro(self) -> None:
        c = classify_event(
            event("e9", category="unknown_category", headline="something happens")
        )
        self.assertEqual(c.category, "macro")

    def test_lean_clamped_to_range(self) -> None:
        c = classify_event(
            event("e10", category="management", headline="CEO resigns and company collapses", tier="primary")
        )
        self.assertGreaterEqual(c.lean, -1.0)
        self.assertLessEqual(c.lean, 1.0)

    def test_all_categories_have_lexicon(self) -> None:
        for name, spec in EVENT_CATEGORIES.items():
            self.assertIn("default_lean", spec)
            self.assertIn("keywords", spec)
            self.assertIsInstance(spec["keywords"], dict)


class FeatureTests(unittest.TestCase):
    def test_empty_features_are_zero(self) -> None:
        f = build_features([], stamp("2026-01-01T00:00:00Z"))
        self.assertEqual(f.score, 0.0)
        self.assertEqual(f.sentiment_score, 0.0)
        self.assertEqual(f.intensity, 0.0)

    def test_point_in_time_no_leakage(self) -> None:
        # An event available AFTER the decision time must not contribute.
        base = datetime(2026, 1, 1, tzinfo=timezone.utc)
        future = event("e-future", headline="Company beats estimates", days=10, base=base)
        f = build_features([future], stamp("2026-01-01T00:00:00Z"))
        self.assertEqual(f.sentiment_score, 0.0)
        self.assertEqual(f.score, 0.0)

    def test_available_event_contributes(self) -> None:
        base = datetime(2026, 1, 1, tzinfo=timezone.utc)
        past = event("e-past", headline="Company beats estimates", days=-1, base=base)
        f = build_features([past], stamp("2026-01-01T00:00:00Z"))
        self.assertGreater(f.sentiment_score, 0.0)
        self.assertGreater(f.score, 0.0)

    def test_surprise_component(self) -> None:
        base = datetime(2026, 1, 1, tzinfo=timezone.utc)
        past = event("e-surprise", headline="Company reports results", days=-1, base=base)
        f = build_features([past], stamp("2026-01-01T00:00:00Z"), surprise=2.0)
        self.assertAlmostEqual(f.surprise_score, 2.0)
        # A positive surprise increases the composite score.
        f_no_surprise = build_features([past], stamp("2026-01-01T00:00:00Z"), surprise=0.0)
        self.assertGreater(f.score, f_no_surprise.score)

    def test_recency_decays(self) -> None:
        base = datetime(2026, 1, 1, tzinfo=timezone.utc)
        recent = event("e-recent", headline="Company beats estimates", days=-1, base=base)
        f_recent = build_features([recent], stamp("2026-01-01T00:00:00Z"))
        # 30+ days old event has decayed recency.
        old = event("e-old", headline="Company beats estimates", days=-40, base=base)
        f_old = build_features([old], stamp("2026-01-01T00:00:00Z"))
        self.assertGreater(f_recent.recency_score, f_old.recency_score)

    def test_category_diversity(self) -> None:
        base = datetime(2026, 1, 1, tzinfo=timezone.utc)
        events = [
            event("d1", category="earnings", headline="beats", days=-1, base=base),
            event("d2", category="guidance", headline="raises", days=-1, base=base),
            event("d3", category="product", headline="launches", days=-1, base=base),
        ]
        f = build_features(events, stamp("2026-01-01T00:00:00Z"))
        self.assertGreater(f.category_diversity, 0.0)


class SignalModelTests(unittest.TestCase):
    def test_logistic_monotonic(self) -> None:
        model = SignalModel()
        self.assertLess(
            model.bullish_probability(-1.0),
            model.bullish_probability(0.0),
        )
        self.assertLess(
            model.bullish_probability(0.0),
            model.bullish_probability(1.0),
        )

    def test_logistic_bounds(self) -> None:
        model = SignalModel(scale=10.0)
        for score in (-100.0, -10.0, 0.0, 10.0, 100.0):
            p = model.bullish_probability(score)
            self.assertGreaterEqual(p, 0.0)
            self.assertLessEqual(p, 1.0)

    def test_scale_affects_confidence(self) -> None:
        score = 1.0
        flat = SignalModel(scale=0.5)
        sharp = SignalModel(scale=5.0)
        # A sharper scale pushes probability further from 0.5.
        self.assertGreater(
            sharp.bullish_probability(score),
            flat.bullish_probability(score),
        )


class ForecastTests(unittest.TestCase):
    def test_probabilities_sum_to_one(self) -> None:
        base = datetime(2026, 1, 1, tzinfo=timezone.utc)
        f = build_features(
            [event("e1", headline="Company beats estimates", days=-1, base=base)],
            stamp("2026-01-01T00:00:00Z"),
        )
        forecast = generate_forecast(f)
        total = sum(s.probability for s in forecast.scenarios)
        self.assertAlmostEqual(total, 1.0, places=6)

    def test_direction_follows_score(self) -> None:
        # Positive score -> bullish outweighs bearish.
        positive = FeatureVector(
            decision_at=stamp("2026-01-01T00:00:00Z"),
            sentiment_score=2.0, surprise_score=0.0, intensity=0.5,
            recency_score=1.0, source_quality=1.0, category_diversity=0.5,
            score=2.0,
        )
        f_pos = generate_forecast(positive)
        bullish = next(s for s in f_pos.scenarios if s.name == "bullish")
        bearish = next(s for s in f_pos.scenarios if s.name == "bearish")
        self.assertGreater(bullish.probability, bearish.probability)
        self.assertGreater(f_pos.expected_return, 0.0)

        # Negative score -> bearish outweighs bullish.
        negative = FeatureVector(
            decision_at=stamp("2026-01-01T00:00:00Z"),
            sentiment_score=-2.0, surprise_score=0.0, intensity=0.5,
            recency_score=1.0, source_quality=1.0, category_diversity=0.5,
            score=-2.0,
        )
        f_neg = generate_forecast(negative)
        bullish_n = next(s for s in f_neg.scenarios if s.name == "bullish")
        bearish_n = next(s for s in f_neg.scenarios if s.name == "bearish")
        self.assertGreater(bearish_n.probability, bullish_n.probability)
        self.assertLess(f_neg.expected_return, 0.0)

    def test_forecast_has_invalidation(self) -> None:
        f = build_features([], stamp("2026-01-01T00:00:00Z"))
        forecast = generate_forecast(f)
        self.assertTrue(forecast.invalidation)


class WalkForwardTests(unittest.TestCase):
    def _samples(self, n: int = 30) -> list[tuple[FeatureVector, float]]:
        # Synthetic chronological samples with a weak, learnable signal.
        samples: list[tuple[FeatureVector, float]] = []
        for i in range(n):
            score = float(i % 7) - 3.0
            realized = score * 0.01 + ((i * 13) % 5 - 2) * 0.005
            fv = FeatureVector(
                decision_at=stamp("2026-01-01T00:00:00Z") + timedelta(days=i),
                sentiment_score=score, surprise_score=0.0, intensity=0.5,
                recency_score=1.0, source_quality=1.0, category_diversity=0.5,
                score=score,
            )
            samples.append((fv, realized))
        return samples

    def test_produces_folds(self) -> None:
        validator = WalkForwardValidator(n_folds=4, holdout_fraction=0.2)
        result = validator.run(self._samples(40))
        self.assertGreater(len(result.folds), 0)
        self.assertIsNotNone(result.final_holdout_score)

    def test_holdout_scored_once(self) -> None:
        validator = WalkForwardValidator(n_folds=4, holdout_fraction=0.2)
        result = validator.run(self._samples(40))
        self.assertIsNotNone(result.final_holdout_score)
        self.assertIn("direction_accuracy", result.final_holdout_score)
        self.assertIn("brier_score", result.final_holdout_score)

    def test_scorecard_has_records(self) -> None:
        validator = WalkForwardValidator(n_folds=3, holdout_fraction=0.2)
        result = validator.run(self._samples(40))
        summary = result.summary()
        self.assertGreater(summary["count"], 0.0)
        self.assertIn("brier_score", summary)
        self.assertIn("direction_accuracy", summary)

    def test_too_few_samples_raises(self) -> None:
        validator = WalkForwardValidator(n_folds=5, holdout_fraction=0.2)
        with self.assertRaises(ValueError):
            validator.run(self._samples(4))

    def test_invalid_holdout_fraction_raises(self) -> None:
        with self.assertRaises(ValueError):
            WalkForwardValidator(holdout_fraction=0.8)
        with self.assertRaises(ValueError):
            WalkForwardValidator(n_folds=1)


class CrossAssetTests(unittest.TestCase):
    def test_transmission_spreads_lean(self) -> None:
        # A bullish source lean propagates to positively correlated assets.
        result = cross_asset_transmission(
            1.0, {"NASDAQ:A": 0.8, "NASDAQ:B": -0.3, "NASDAQ:C": 0.0},
        )
        self.assertGreater(result["NASDAQ:A"], 0.0)
        self.assertLess(result["NASDAQ:B"], 0.0)
        self.assertEqual(result["NASDAQ:C"], 0.0)

    def test_transmission_is_dampened(self) -> None:
        # Full correlation does not transmit the full lean — dampening applies.
        result = cross_asset_transmission(1.0, {"X": 1.0}, dampening=0.5)
        self.assertAlmostEqual(result["X"], 0.5)

    def test_transmission_clamped(self) -> None:
        result = cross_asset_transmission(
            1.0, {"X": 1.0}, dampening=1.0,
        )
        self.assertLessEqual(result["X"], 1.0)

    def test_transmission_rejects_bad_correlation(self) -> None:
        with self.assertRaises(ValueError):
            cross_asset_transmission(1.0, {"X": 1.5})


class CalibrationTests(unittest.TestCase):
    def test_no_records_returns_predicted(self) -> None:
        self.assertEqual(calibrate_probability(0.7, PredictionScorecard()), 0.7)

    def test_recalibrates_toward_empirical_rate(self) -> None:
        # Model is overconfident: predicts 0.8 but is right only ~50%.
        card = PredictionScorecard()
        for _ in range(10):
            card.add(0.8, 0.01)   # up
            card.add(0.8, -0.01)  # down
        # 50% up rate; calibration should pull 0.8 down toward ~0.5.
        calibrated = calibrate_probability(0.8, card)
        self.assertLess(calibrated, 0.8)
        self.assertGreater(calibrated, 0.0)

    def test_low_count_falls_back_to_overall(self) -> None:
        # A single record in the bin is below min_count; use overall rate.
        card = PredictionScorecard()
        card.add(0.8, 0.01)
        calibrated = calibrate_probability(0.8, card, min_count=5)
        self.assertGreaterEqual(calibrated, 0.05)
        self.assertLessEqual(calibrated, 0.95)


if __name__ == "__main__":
    unittest.main()
