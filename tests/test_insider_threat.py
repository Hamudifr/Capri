"""Tests for S95 — insider threat."""

from __future__ import annotations

import unittest

from capri_runtime.insider_threat import (
    ActivityEvent,
    InsiderError,
    InsiderRiskAssessment,
    InsiderThreatAnalyzer,
    RiskFactor,
    UserBaseline,
    assess_insider,
)


class TestBaseline(unittest.TestCase):
    def test_hours(self) -> None:
        baseline = UserBaseline("alice")
        self.assertTrue(baseline.within_hours(12.0))
        self.assertFalse(baseline.within_hours(2.0))


class TestAnalyzer(unittest.TestCase):
    def _analyzer(self) -> InsiderThreatAnalyzer:
        analyzer = InsiderThreatAnalyzer()
        analyzer.add_baseline(UserBaseline(
            "alice", typical_data_volume=10_000.0, sensitive_access=True))
        return analyzer

    def test_off_hours(self) -> None:
        analyzer = self._analyzer()
        anomaly = analyzer.analyze(
            ActivityEvent("alice", "data_access", hour=2.0))
        self.assertIsNotNone(anomaly)
        self.assertEqual(anomaly.kind, "off-hours")

    def test_volume_spike(self) -> None:
        analyzer = self._analyzer()
        anomaly = analyzer.analyze(
            ActivityEvent("alice", "download", volume=50_000.0))
        self.assertEqual(anomaly.kind, "volume-spike")

    def test_mass_download(self) -> None:
        analyzer = self._analyzer()
        anomaly = analyzer.analyze(
            ActivityEvent("alice", "download", volume=200_000.0))
        self.assertEqual(anomaly.kind, "mass-download")

    def test_sensitive_access(self) -> None:
        analyzer = self._analyzer()
        analyzer.add_baseline(UserBaseline("bob", sensitive_access=False))
        anomaly = analyzer.analyze(
            ActivityEvent("bob", "data_access", detail="secrets"))
        self.assertEqual(anomaly.kind, "sensitive-access")

    def test_no_baseline(self) -> None:
        analyzer = self._analyzer()
        self.assertIsNone(analyzer.analyze(
            ActivityEvent("mallory", "data_access")))


class TestRiskLevels(unittest.TestCase):
    def test_risk_score_and_level(self) -> None:
        analyzer = InsiderThreatAnalyzer()
        analyzer.add_baseline(UserBaseline("alice", typical_data_volume=1000.0))
        analyzer.observe(ActivityEvent("alice", "download", volume=100_000.0))
        analyzer.update_factors("alice", [
            RiskFactor("access-escalation", 20.0, present=True),
        ])
        self.assertGreaterEqual(analyzer.risk_score("alice"), 50.0)
        self.assertEqual(analyzer.risk_level("alice"), "critical")

    def test_low_risk(self) -> None:
        analyzer = InsiderThreatAnalyzer()
        analyzer.add_baseline(UserBaseline("alice"))
        self.assertEqual(analyzer.risk_level("alice"), "low")


class TestAssessment(unittest.TestCase):
    def test_assess(self) -> None:
        analyzer = InsiderThreatAnalyzer()
        analyzer.add_baseline(UserBaseline("alice", typical_data_volume=1000.0))
        analyzer.observe(ActivityEvent("alice", "download", volume=200_000.0))
        assessment: InsiderRiskAssessment = assess_insider("alice", analyzer)
        self.assertEqual(assessment.username, "alice")
        self.assertIn("mass-download", assessment.top_anomalies)
        self.assertEqual(assessment.anomaly_count, 1)

    def test_assess_unknown(self) -> None:
        analyzer = InsiderThreatAnalyzer()
        assessment = assess_insider("mallory", analyzer)
        self.assertEqual(assessment.score, 0.0)
        self.assertEqual(assessment.level, "low")


if __name__ == "__main__":
    unittest.main()
