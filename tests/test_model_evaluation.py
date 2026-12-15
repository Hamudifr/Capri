"""Tests for the empirical model-comparison evaluation harness."""
from __future__ import annotations

import math
import unittest

from capri_runtime.model_evaluation import (
    ModelAggregate,
    ModelEvaluationError,
    ModelEvaluationReport,
    deterministic_series,
    default_evaluation_series,
    evaluate_models,
)


class DeterministicSeriesTests(unittest.TestCase):
    def test_deterministic_for_same_seed(self) -> None:
        a = deterministic_series("s", seed=7, pattern="trend")
        b = deterministic_series("s", seed=7, pattern="trend")
        self.assertEqual(a.values, b.values)

    def test_different_seed_differs(self) -> None:
        a = deterministic_series("s", seed=7, pattern="trend")
        b = deterministic_series("s", seed=8, pattern="trend")
        self.assertNotEqual(a.values, b.values)

    def test_all_patterns_valid(self) -> None:
        for pattern in ("trend", "mean_revert", "noise", "seasonal"):
            series = deterministic_series(f"s-{pattern}", seed=1, pattern=pattern)
            self.assertGreaterEqual(len(series.values), 2)

    def test_invalid_pattern(self) -> None:
        with self.assertRaises(ModelEvaluationError):
            deterministic_series("s", seed=1, pattern="bogus")

    def test_invalid_length(self) -> None:
        with self.assertRaises(ModelEvaluationError):
            deterministic_series("s", seed=1, length=1)

    def test_invalid_id(self) -> None:
        with self.assertRaises(ModelEvaluationError):
            deterministic_series("", seed=1)


class EvaluationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.series = default_evaluation_series()
        self.report = evaluate_models(self.series)

    def test_report_covers_all_series(self) -> None:
        self.assertEqual(self.report.series_count, len(self.series))
        self.assertEqual(len(self.report.comparisons), len(self.series))

    def test_one_aggregate_per_model(self) -> None:
        names = {a.model_name for a in self.report.aggregates}
        self.assertEqual(names, {"naive", "mean", "drift"})

    def test_winner_is_lowest_mean_rmse(self) -> None:
        lowest = min(self.report.aggregates, key=lambda a: a.mean_rmse)
        self.assertEqual(self.report.winner, lowest.model_name)

    def test_ranking_ordered_by_rmse(self) -> None:
        ranks = self.report.ranking
        rmses = [agg.mean_rmse for _, agg in ranks]
        self.assertEqual(ranks[0][0], 1)
        self.assertEqual(rmses, sorted(rmses))

    def test_win_counts_consistent(self) -> None:
        total_wins = sum(a.win_count for a in self.report.aggregates)
        self.assertEqual(total_wins, self.report.series_count)

    def test_aggregate_metrics_finite(self) -> None:
        for agg in self.report.aggregates:
            for value in (agg.mean_rmse, agg.mean_mae, agg.mean_mape, agg.mean_accuracy):
                self.assertTrue(math.isfinite(value))

    def test_summary_mentions_winner(self) -> None:
        text = self.report.summary()
        self.assertIn(self.report.winner, text)

    def test_deterministic_across_runs(self) -> None:
        again = evaluate_models(self.series)
        self.assertEqual(
            tuple(agg.model_name for _, agg in self.report.ranking),
            tuple(agg.model_name for _, agg in again.ranking),
        )
        self.assertEqual(self.report.winner, again.winner)


class ValidationTests(unittest.TestCase):
    def test_empty_series_rejected(self) -> None:
        with self.assertRaises(ModelEvaluationError):
            evaluate_models(())

    def test_empty_models_rejected(self) -> None:
        with self.assertRaises(ModelEvaluationError):
            evaluate_models(default_evaluation_series(), models=())

    def test_aggregate_validation(self) -> None:
        with self.assertRaises(ModelEvaluationError):
            ModelAggregate("m", True, 0.1, 0.1, 0.1, 0.1, 0)  # bool series_count
        with self.assertRaises(ModelEvaluationError):
            ModelAggregate("m", 1, float("nan"), 0.1, 0.1, 0.1, 0)

    def test_report_winner_mismatch_rejected(self) -> None:
        agg = ModelAggregate("naive", 1, 0.1, 0.1, 0.1, 0.1, 1)
        with self.assertRaises(ModelEvaluationError):
            ModelEvaluationReport(
                aggregates=(agg,),
                comparisons=(),
                winner="mean",  # wrong: lowest-RMSE model is 'naive'
                series_count=1,
            )

    def test_report_gate_series_count_mismatch(self) -> None:
        agg = ModelAggregate("naive", 1, 0.1, 0.1, 0.1, 0.1, 1)
        with self.assertRaises(ModelEvaluationError):
            ModelEvaluationReport(
                aggregates=(agg,),
                comparisons=(),
                winner="naive",
                series_count=2,  # mismatched
            )


if __name__ == "__main__":
    unittest.main()
