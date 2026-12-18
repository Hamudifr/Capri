"""Tests for the adversarial stress-test harness."""
from __future__ import annotations

import unittest

from capri_runtime.adversarial_stress import (
    AttackScenario,
    AdversarialStressTester,
    StressReport,
    StressTestError,
    default_scenarios,
)


class ClassificationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tester = AdversarialStressTester()

    def test_hostile_input_rejected(self) -> None:
        report = self.tester.run([
            AttackScenario("s1", "hostile-input", "sql", "1; DROP TABLE x--"),
        ])
        self.assertEqual(report.rejected, 1)
        self.assertTrue(report.resilient)

    def test_clean_hostile_input_leaks(self) -> None:
        # A clean string is NOT hostile -> the guard accepts it -> leaked.
        report = self.tester.run([
            AttackScenario("s1", "hostile-input", "clean", "safe value"),
        ])
        self.assertEqual(report.leaked, 1)
        self.assertFalse(report.resilient)

    def test_provenance_tamper_contained(self) -> None:
        report = self.tester.run([
            AttackScenario("t", "provenance-tamper", "tamper", None),
        ])
        self.assertEqual(report.contained, 1)
        self.assertTrue(report.resilient)

    def test_authorization_denial_rejected(self) -> None:
        report = self.tester.run([
            AttackScenario("a", "authorization-denial", "deny", None),
        ])
        self.assertEqual(report.rejected, 1)
        self.assertTrue(report.resilient)

    def test_dependency_corruption_rejected(self) -> None:
        report = self.tester.run([
            AttackScenario("d", "dependency-corruption", "bad deps", None),
        ])
        self.assertEqual(report.rejected, 1)
        self.assertTrue(report.resilient)

    def test_cursor_spoof_rejected(self) -> None:
        report = self.tester.run([
            AttackScenario("c", "cursor-spoof", "foreign cursor", None),
        ])
        self.assertEqual(report.rejected, 1)
        self.assertTrue(report.resilient)

    def test_auth_config_contained(self) -> None:
        report = self.tester.run([
            AttackScenario("o", "auth-config", "oauth mismatch", None),
        ])
        self.assertEqual(report.contained, 1)
        self.assertTrue(report.resilient)

    def test_backup_nonisolated_rejected(self) -> None:
        report = self.tester.run([
            AttackScenario("b", "backup-nonisolated", "live restore", None),
        ])
        self.assertEqual(report.rejected, 1)
        self.assertTrue(report.resilient)

    def test_unknown_target_leaks(self) -> None:
        report = self.tester.run([
            AttackScenario("u", "unknown-target", "x", None),
        ])
        self.assertEqual(report.leaked, 1)
        self.assertFalse(report.resilient)


class DefaultScenariosTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tester = AdversarialStressTester()
        self.scenarios = default_scenarios()

    def test_default_scenarios_present(self) -> None:
        self.assertGreaterEqual(len(self.scenarios), 8)
        targets = {s.target for s in self.scenarios}
        for expected in ("hostile-input", "provenance-tamper",
                         "authorization-denial", "dependency-corruption",
                         "cursor-spoof", "auth-config", "backup-nonisolated"):
            self.assertIn(expected, targets)

    def test_full_suite_is_resilient(self) -> None:
        report = self.tester.run(self.scenarios)
        self.assertEqual(report.scenarios_run, len(self.scenarios))
        self.assertTrue(report.resilient)
        self.assertEqual(report.leaked, 0)
        self.assertGreater(report.rejected, 0)

    def test_report_aggregation(self) -> None:
        report = self.tester.run(self.scenarios)
        self.assertEqual(report.rejected + report.contained + report.leaked,
                         report.scenarios_run)


class ValidationTests(unittest.TestCase):
    def test_empty_scenarios_rejected(self) -> None:
        with self.assertRaises(StressTestError):
            AdversarialStressTester().run(())

    def test_invalid_scenario_type(self) -> None:
        with self.assertRaises(StressTestError):
            AdversarialStressTester().run(("not-a-scenario",))  # type: ignore[arg-type]

    def test_scenario_validation(self) -> None:
        with self.assertRaises(StressTestError):
            AttackScenario("", "hostile-input", "x", "y")
        with self.assertRaises(StressTestError):
            AttackScenario("s", "", "x", "y")

    def test_result_outcome_validated(self) -> None:
        with self.assertRaises(StressTestError):
            StressReport(1, 0, 0, 0, (
                type("R", (), {"scenario_id": "s", "target": "t",
                               "outcome": "bogus", "detail": "d"})(),  # type: ignore[arg-type]
            ))


if __name__ == "__main__":
    unittest.main()
