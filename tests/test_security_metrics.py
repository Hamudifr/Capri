"""Tests for S57 — security metrics & quantitative risk."""

from __future__ import annotations

import unittest

from capri_runtime.security_metrics import (
    Asset,
    MetricsError,
    MetricsSnapshot,
    Risk,
    RiskRegister,
    compute_metrics,
    heat_map_band,
    mean_time,
    median_time,
)


class TestMetrics(unittest.TestCase):
    def test_mean_and_median(self) -> None:
        self.assertEqual(mean_time([10, 20, 30]), 20.0)
        self.assertEqual(median_time([10, 20, 30]), 20.0)

    def test_empty_raises(self) -> None:
        with self.assertRaises(MetricsError):
            mean_time([])
        with self.assertRaises(MetricsError):
            median_time([])

    def test_snapshot(self) -> None:
        snap = compute_metrics(
            detection_times=[10, 20],
            containment_times=[30, 50],
            resolution_times=[100, 300],
            alert_volume=10,
        )
        self.assertEqual(snap.mttd, 15.0)
        self.assertEqual(snap.mttc, 40.0)
        self.assertEqual(snap.mttr, 200.0)
        self.assertEqual(snap.detections, 2)
        self.assertTrue(snap.slack)

    def test_no_slack_when_overloaded(self) -> None:
        snap = MetricsSnapshot(mttr=5000.0, alert_volume=100)
        self.assertFalse(snap.slack)


class TestQuantitativeRisk(unittest.TestCase):
    def _risk(self, frequency: float = 2.0, exposure: float = 0.5) -> Risk:
        return Risk("phishing loss", Asset("revenue-system", 100000.0),
                    "phishers", "weak MFA", frequency, exposure)

    def test_sle_ale(self) -> None:
        risk = self._risk()
        self.assertEqual(risk.sle, 50000.0)
        self.assertEqual(risk.ale, 100000.0)

    def test_control_reduction(self) -> None:
        risk = self._risk()
        risk.apply_controls(0.5)
        self.assertEqual(risk.residual_ale, 50000.0)
        self.assertEqual(risk.treatment, "mitigate")

    def test_invalid_reduction(self) -> None:
        risk = self._risk()
        with self.assertRaises(MetricsError):
            risk.apply_controls(1.5)

    def test_treatment_bands(self) -> None:
        small = Risk("s", Asset("a", 100.0), "t", "v", 0.1, 0.5)
        self.assertEqual(small.treatment, "accept")
        mid = Risk("m", Asset("a", 10000.0), "t", "v", 0.5, 0.2)
        self.assertEqual(mid.treatment, "accept_with_monitoring")


class TestHeatMap(unittest.TestCase):
    def test_bands(self) -> None:
        self.assertEqual(heat_map_band(5, 5), "critical")
        self.assertEqual(heat_map_band(4, 3), "high")
        self.assertEqual(heat_map_band(3, 2), "medium")
        self.assertEqual(heat_map_band(1, 1), "low")

    def test_invalid(self) -> None:
        with self.assertRaises(MetricsError):
            heat_map_band(6, 1)
        with self.assertRaises(MetricsError):
            heat_map_band(1, 0)


class TestRegister(unittest.TestCase):
    def test_register_aggregation(self) -> None:
        register = RiskRegister()
        register.add(Risk("a", Asset("x", 100000.0), "t", "v", 1.0, 0.5))
        register.add(Risk("b", Asset("y", 1000.0), "t", "v", 2.0, 0.1))
        self.assertAlmostEqual(register.total_ale(), 50200.0)
        top = register.top_risks(1)
        self.assertEqual(top[0].name, "a")

    def test_band_counts(self) -> None:
        register = RiskRegister()
        register.add(Risk("big", Asset("x", 100000.0), "t", "v", 1.0, 0.5))  # critical
        register.add(Risk("mid", Asset("y", 10000.0), "t", "v", 1.0, 0.5))   # high
        register.add(Risk("tiny", Asset("z", 100.0), "t", "v", 1.0, 0.5))    # low
        counts = register.band_counts()
        self.assertEqual(counts["critical"], 1)
        self.assertEqual(counts["high"], 1)
        self.assertEqual(counts["low"], 1)


if __name__ == "__main__":
    unittest.main()
