"""Tests for the capability regression harness."""
from __future__ import annotations

import unittest

from capri_runtime.capability_regression import (
    DEFAULT_SCENARIOS,
    RegressionError,
    RegressionReport,
    RegressionResult,
    run_regression,
)


class ReportTests(unittest.TestCase):
    def setUp(self) -> None:
        self.report = run_regression()

    def test_all_scenarios_run(self) -> None:
        self.assertEqual(self.report.total, len(DEFAULT_SCENARIOS))

    def test_all_pass(self) -> None:
        self.assertTrue(self.report.all_passed)
        self.assertEqual(self.report.failed, 0)
        self.assertEqual(self.report.passed, self.report.total)

    def test_no_failures(self) -> None:
        self.assertEqual(self.report.failures, ())

    def test_summary_mentions_pass(self) -> None:
        text = self.report.summary()
        self.assertIn("PASS", text)
        self.assertIn(f"{self.report.total}", text)

    def test_scenario_names_present(self) -> None:
        names = {r.scenario for r in self.report.results}
        for expected in (
            "fact_extraction", "graph_consolidation", "graph_context",
            "provenance", "model_evaluation", "positioning",
            "event_transmission", "capability_registry",
            "adversarial_stress", "backup_restore",
        ):
            self.assertIn(expected, names)


class DeterminismTests(unittest.TestCase):
    def test_two_runs_identical(self) -> None:
        a = run_regression()
        b = run_regression()
        self.assertEqual(
            tuple((r.scenario, r.passed) for r in a.results),
            tuple((r.scenario, r.passed) for r in b.results),
        )


class FailureHandlingTests(unittest.TestCase):
    def test_raising_scenario_recorded_as_failure(self) -> None:
        def boom() -> tuple[bool, str]:
            raise RuntimeError("simulated capability failure")

        report = run_regression((("boom", boom),))
        self.assertFalse(report.all_passed)
        self.assertEqual(report.failed, 1)
        self.assertIn("RuntimeError", report.failures[0].detail)

    def test_false_scenario_recorded_as_failure(self) -> None:
        report = run_regression((("false", lambda: (False, "intentional failure")),))
        self.assertFalse(report.all_passed)
        self.assertEqual(report.failures[0].detail, "intentional failure")

    def test_empty_scenarios_rejected(self) -> None:
        with self.assertRaises(RegressionError):
            run_regression(())


class ValidationTests(unittest.TestCase):
    def test_result_validation(self) -> None:
        with self.assertRaises(RegressionError):
            RegressionResult("s", "not-a-bool", "detail")
        with self.assertRaises(RegressionError):
            RegressionResult("", True, "detail")

    def test_report_validation(self) -> None:
        with self.assertRaises(RegressionError):
            RegressionReport(results=())


if __name__ == "__main__":
    unittest.main()
