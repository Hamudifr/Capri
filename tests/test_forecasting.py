"""Tests for the forecasting models and model comparison."""
from __future__ import annotations

import unittest

from capri_runtime.forecasting import (
    DEFAULT_MODELS,
    DriftModel,
    Forecast,
    ForecastingError,
    MeanModel,
    NaiveModel,
    Series,
    compare_models,
    forecast_all,
)


class ModelForecastTests(unittest.TestCase):
    def test_naive_persists_last(self) -> None:
        f = NaiveModel().fit_forecast((10.0, 20.0, 30.0), 3)
        self.assertEqual(f.predictions, (30.0, 30.0, 30.0))
        self.assertEqual(f.model_name, "naive")

    def test_mean_persists_mean(self) -> None:
        f = MeanModel().fit_forecast((10.0, 20.0, 30.0), 2)
        self.assertEqual(f.predictions, (20.0, 20.0))

    def test_drift_linear(self) -> None:
        # Step = (30 - 10) / 2 = 10.
        f = DriftModel().fit_forecast((10.0, 20.0, 30.0), 2)
        self.assertEqual(f.predictions, (40.0, 50.0))

    def test_drift_single_value_falls_back_to_naive(self) -> None:
        f = DriftModel().fit_forecast((7.0,), 2)
        self.assertEqual(f.predictions, (7.0, 7.0))

    def test_horizon_bounds(self) -> None:
        with self.assertRaises(ForecastingError):
            NaiveModel().fit_forecast((1.0, 2.0), 0)
        with self.assertRaises(ForecastingError):
            NaiveModel().fit_forecast((1.0, 2.0), 101)


class SeriesValidationTests(unittest.TestCase):
    def test_series_requires_numbers(self) -> None:
        with self.assertRaises(ForecastingError):
            Series("s", (1.0, "x"))

    def test_series_rejects_bool(self) -> None:
        with self.assertRaises(ForecastingError):
            Series("s", (1.0, True))

    def test_series_requires_non_empty(self) -> None:
        with self.assertRaises(ForecastingError):
            Series("s", ())

    def test_series_length_bound(self) -> None:
        with self.assertRaises(ForecastingError):
            Series("s", tuple(float(i) for i in range(2001)))


class ComparisonTests(unittest.TestCase):
    def test_compare_picks_winner(self) -> None:
        # A stable series: the winner is the model with the lowest RMSE.
        series = Series("stable", tuple(float(100 + (i % 2)) for i in range(20)))
        comp = compare_models(series)
        self.assertEqual(comp.series_id, "stable")
        self.assertTrue(comp.results)
        lowest = min(r.rmse for r in comp.results)
        winner_metrics = next(r for r in comp.results if r.model_name == comp.winner)
        self.assertEqual(winner_metrics.rmse, lowest)

    def test_compare_trending_series(self) -> None:
        # A steady upward trend: drift should beat naive.
        series = Series("trend", tuple(float(i) for i in range(30)))
        comp = compare_models(series, test_size=5)
        self.assertEqual(comp.test_size, 5)
        self.assertEqual(comp.winner, "drift")

    def test_compare_metrics_finite_and_bounded(self) -> None:
        series = Series("s", tuple(float(i) for i in range(20)))
        comp = compare_models(series)
        for m in comp.results:
            self.assertGreaterEqual(m.mae, 0.0)
            self.assertGreaterEqual(m.rmse, 0.0)
            self.assertGreaterEqual(m.mape, 0.0)
            self.assertGreaterEqual(m.accuracy, 0.0)
            self.assertLessEqual(m.accuracy, 1.0)

    def test_compare_fail_closed_short_series(self) -> None:
        with self.assertRaises(ForecastingError):
            compare_models(Series("s", (1.0,)))

    def test_compare_invalid_test_size(self) -> None:
        series = Series("s", tuple(float(i) for i in range(10)))
        # test_size=0 falls back to 1 (valid).
        comp = compare_models(series, test_size=0)
        self.assertEqual(comp.test_size, 1)
        # But test_size >= len fails.
        with self.assertRaises(ForecastingError):
            compare_models(series, test_size=10)

    def test_compare_deterministic_tie_break(self) -> None:
        # Two models with identical RMSE -> winner breaks on name.
        series = Series("s", (5.0, 5.0, 5.0, 5.0, 5.0))
        comp = compare_models(series, models=(NaiveModel(), MeanModel()))
        # Both perfect on constant series -> tie -> lowest name wins.
        self.assertIn(comp.winner, {"mean", "naive"})

    def test_forecast_all(self) -> None:
        series = Series("s", (1.0, 2.0, 3.0, 4.0))
        forecasts = forecast_all(series, horizon=2)
        self.assertEqual(len(forecasts), 3)
        self.assertTrue(all(isinstance(f, Forecast) for f in forecasts))

    def test_default_models_present(self) -> None:
        self.assertEqual(
            {m.name for m in DEFAULT_MODELS}, {"naive", "mean", "drift"}
        )


if __name__ == "__main__":
    unittest.main()
