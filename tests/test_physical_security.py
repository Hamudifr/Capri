"""Tests for capri_runtime.physical_security (S110)."""

import unittest

from capri_runtime.physical_security import (
    AccessDecision,
    AccessEvent,
    AccessZone,
    Badge,
    EnvironmentalMonitor,
    EnvironmentalSensor,
    PhysicalSecurityError,
    PhysicalRiskAssessment,
    ZoneGuard,
    detect_tailgating,
    score_physical_risk,
)


class TestZonesAndBadges(unittest.TestCase):

    def test_zone_validation(self):
        with self.assertRaises(PhysicalSecurityError):
            AccessZone("vault", sensitivity="extreme")

    def test_zone_guard_decisions(self):
        guard = ZoneGuard()
        guard.add_zone(AccessZone("lobby", "standard"))
        guard.add_zone(AccessZone("vault", "sensitive"))
        guard.add_badge(Badge("b1", "alice", frozenset({"lobby", "vault"})))
        guard.add_badge(Badge("b2", "bob", frozenset({"lobby"})))

        self.assertEqual(guard.check("b1", "lobby", 100.0).reason,
                         "badge-authorized")
        denied = guard.check("b2", "vault", 100.0)
        self.assertFalse(denied.allowed)
        self.assertEqual(denied.reason, "badge-not-authorized")
        self.assertEqual(guard.check("b9", "lobby", 100.0).reason,
                         "unknown-badge")
        self.assertEqual(guard.check("b1", "nope", 100.0).reason,
                         "unknown-zone")

    def test_expired_badge(self):
        guard = ZoneGuard()
        guard.add_zone(AccessZone("lab", "restricted"))
        guard.add_badge(Badge("b1", "alice", frozenset({"lab"}),
                             expires_at=100.0))
        self.assertEqual(guard.check("b1", "lab", 150.0).reason,
                         "expired-badge")
        self.assertEqual(guard.check("b1", "lab", 50.0).reason,
                         "badge-authorized")

    def test_open_zone(self):
        guard = ZoneGuard()
        guard.add_zone(AccessZone("lobby", "standard", requires_badge=False))
        decision = guard.check("b1", "lobby", 0.0)
        self.assertTrue(decision.allowed)
        self.assertEqual(decision.reason, "zone-open")


class TestTailgating(unittest.TestCase):

    def test_tailgating_detected(self):
        events = [
            AccessEvent(100.0, "lobby", "b1", True, 2.0),
            AccessEvent(102.0, "lobby", "b1", True, 2.0),
        ]
        verdict = detect_tailgating(events)
        self.assertTrue(verdict.tailgating)

    def test_no_tailgating(self):
        events = [
            AccessEvent(100.0, "lobby", "b1", True, 2.0),
            AccessEvent(200.0, "lobby", "b1", True, 2.0),
        ]
        verdict = detect_tailgating(events)
        self.assertFalse(verdict.tailgating)

    def test_no_events(self):
        verdict = detect_tailgating([])
        self.assertFalse(verdict.tailgating)
        self.assertEqual(verdict.reason, "no-events")


class TestEnvironmental(unittest.TestCase):

    def test_alerts(self):
        monitor = EnvironmentalMonitor()
        monitor.add(EnvironmentalSensor("temp", "temperature", 40.0, 30.0))
        monitor.add(EnvironmentalSensor("hum", "humidity", 30.0, 30.0))
        self.assertEqual(len(monitor.alerts()), 1)
        self.assertEqual(monitor.alerts()[0].name, "temp")


class TestPhysicalRisk(unittest.TestCase):

    def test_clean_site_low_risk(self):
        no_tail = detect_tailgating(
            [AccessEvent(100.0, "lobby", "b1")])
        monitor = EnvironmentalMonitor()
        assessment: PhysicalRiskAssessment = score_physical_risk(
            no_tail, monitor)
        self.assertEqual(assessment.level, "low")

    def test_tailgating_high_risk(self):
        tail = detect_tailgating([
            AccessEvent(100.0, "lobby", "b1"),
            AccessEvent(102.0, "lobby", "b1"),
        ])
        monitor = EnvironmentalMonitor()
        assessment = score_physical_risk(tail, monitor, expired_badges=3)
        self.assertIn("tailgating", assessment.factors)
        self.assertGreaterEqual(assessment.score, 50.0)
        self.assertEqual(assessment.level, "high")

    def test_capped_at_100(self):
        tail = detect_tailgating([
            AccessEvent(100.0, "lobby", "b1"),
            AccessEvent(102.0, "lobby", "b1"),
        ])
        monitor = EnvironmentalMonitor()
        for i in range(5):
            monitor.add(EnvironmentalSensor(f"t{i}", "temperature",
                                            100.0, 30.0))
        assessment = score_physical_risk(tail, monitor, expired_badges=10)
        self.assertEqual(assessment.score, 100.0)
        self.assertEqual(assessment.level, "critical")


if __name__ == "__main__":
    unittest.main()
