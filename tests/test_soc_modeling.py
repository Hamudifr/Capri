"""Tests for capri_runtime.soc_modeling (S115)."""

import unittest

from capri_runtime.soc_modeling import (
    Alert,
    Analyst,
    CoverageGap,
    EscalationPolicy,
    EscalationTier,
    RoutingVerdict,
    SOCModelingError,
    SOCMetrics,
    Shift,
    SOCSchedule,
    analyze_coverage,
    compute_metrics,
    route_alert,
)


def _policy() -> EscalationPolicy:
    policy = EscalationPolicy()
    policy.add_tier(EscalationTier(1, "L1", "medium"))
    policy.add_tier(EscalationTier(2, "L2", "high"))
    policy.add_tier(EscalationTier(3, "L3", "critical"))
    return policy


class TestSchedule(unittest.TestCase):

    def test_on_duty(self):
        schedule = SOCSchedule()
        schedule.add(Shift("alice", 0.0, 8.0))
        schedule.add(Shift("bob", 8.0, 16.0))
        self.assertEqual(schedule.on_duty(4.0), ["alice"])
        self.assertEqual(schedule.on_duty(12.0), ["bob"])
        self.assertEqual(schedule.on_duty(20.0), [])


class TestCoverage(unittest.TestCase):

    def test_gap_detected(self):
        schedule = SOCSchedule()
        schedule.add(Shift("alice", 8.0, 16.0))
        gaps: list[CoverageGap] = analyze_coverage(schedule)
        self.assertEqual(len(gaps), 2)
        self.assertEqual(gaps[0].start_hour, 0.0)
        self.assertEqual(gaps[0].end_hour, 8.0)

    def test_full_coverage(self):
        schedule = SOCSchedule()
        schedule.add(Shift("alice", 0.0, 12.0))
        schedule.add(Shift("bob", 12.0, 24.0))
        gaps = analyze_coverage(schedule)
        self.assertEqual(gaps, [])


class TestRouting(unittest.TestCase):

    def test_alert_validation(self):
        with self.assertRaises(SOCModelingError):
            Alert("a1", "severe")

    def test_route_high_alert_to_l2(self):
        analysts = [Analyst("alice", tier=1), Analyst("bob", tier=2)]
        alert = Alert("a1", "high", escalation_level=2)
        verdict: RoutingVerdict = route_alert(alert, analysts, _policy())
        self.assertTrue(verdict.routed)
        self.assertEqual(verdict.analyst, "bob")

    def test_route_with_skill(self):
        analysts = [Analyst("alice", frozenset({"malware"}), tier=2)]
        alert = Alert("a1", "high", skill="malware")
        verdict = route_alert(alert, analysts, _policy())
        self.assertTrue(verdict.routed)
        self.assertEqual(verdict.analyst, "alice")

    def test_no_analyst_at_tier(self):
        analysts = [Analyst("alice", tier=1)]
        alert = Alert("a1", "critical", escalation_level=3)
        verdict = route_alert(alert, analysts, _policy())
        self.assertFalse(verdict.routed)
        self.assertIn("no-analyst-at-tier", verdict.reason)


class TestMetrics(unittest.TestCase):

    def test_metrics(self):
        schedule = SOCSchedule()
        schedule.add(Shift("alice", 0.0, 12.0))
        schedule.add(Shift("bob", 12.0, 24.0))
        analysts = [Analyst("alice", tier=1), Analyst("bob", tier=2)]
        alerts = [
            Alert("a1", "low", escalation_level=1),
            Alert("a2", "critical", escalation_level=3),
            Alert("a3", "medium", escalation_level=2),
        ]
        metrics: SOCMetrics = compute_metrics(
            schedule, alerts, analysts, hour=6.0)
        self.assertEqual(metrics.coverage_ratio, 1.0)
        self.assertEqual(metrics.escalations, 2)
        self.assertGreaterEqual(metrics.max_analyst_load, 0)


if __name__ == "__main__":
    unittest.main()
