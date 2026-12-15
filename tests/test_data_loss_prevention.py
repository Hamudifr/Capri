"""Tests for S93 — data loss prevention."""

from __future__ import annotations

import unittest

from capri_runtime.data_loss_prevention import (
    DLPIncident,
    DLPIncidentTracker,
    DLPError,
    DLPPolicy,
    DLPRule,
    ExfiltrationDetector,
    ExfiltrationEvent,
    PolicyEngine,
    PolicyVerdict,
    classify_text,
)


class TestClassification(unittest.TestCase):
    def test_email(self) -> None:
        found = classify_text("contact me at alice@example.com")
        names = [c.name for c in found]
        self.assertIn("personal-data", names)

    def test_credit_card(self) -> None:
        found = classify_text("card 4111111111111111")
        names = [c.name for c in found]
        self.assertIn("pci-data", names)

    def test_api_key(self) -> None:
        found = classify_text("key: AKIAIOSFODNN7EXAMPLE")
        names = [c.name for c in found]
        self.assertIn("secrets", names)

    def test_clean(self) -> None:
        self.assertEqual(classify_text("hello world"), [])


class TestPolicyEngine(unittest.TestCase):
    def _policy(self) -> DLPPolicy:
        policy = DLPPolicy("strict")
        policy.add_rule(DLPRule("block-email-pii", "personal-data",
                                "email", "block"))
        policy.add_rule(DLPRule("warn-web-secrets", "secrets",
                                "web", "warn"))
        return policy

    def test_block(self) -> None:
        engine = PolicyEngine([self._policy()])
        verdict: PolicyVerdict = engine.evaluate(
            "email me at a@b.com", "email")
        self.assertEqual(verdict.action, "block")
        self.assertIn("block-email-pii", verdict.matched_rules)

    def test_channel_specific(self) -> None:
        engine = PolicyEngine([self._policy()])
        verdict = engine.evaluate("email me at a@b.com", "web")
        self.assertEqual(verdict.action, "none")

    def test_warn(self) -> None:
        engine = PolicyEngine([self._policy()])
        verdict = engine.evaluate("key AKIAIOSFODNN7EXAMPLE", "web")
        self.assertEqual(verdict.action, "warn")

    def test_invalid_rule(self) -> None:
        with self.assertRaises(DLPError):
            DLPRule("r", "secrets", "email", "quarantine")


class TestExfiltration(unittest.TestCase):
    def test_suspicious_volume(self) -> None:
        detector = ExfiltrationDetector(volume_threshold=1000)
        detector.observe(ExfiltrationEvent("web", 2000, "evil.com", 1.0))
        detector.observe(ExfiltrationEvent("web", 500, "evil.com", 2.0))
        self.assertEqual(len(detector.suspicious_events()), 1)
        self.assertEqual(detector.total_exfiltrated(), 2000)


class TestIncidents(unittest.TestCase):
    def test_report_and_resolve(self) -> None:
        tracker = DLPIncidentTracker()
        incident: DLPIncident = tracker.report("email", "block",
                                               "a@b.com data")
        self.assertEqual(incident.severity, "high")
        self.assertEqual(len(tracker.open_incidents()), 1)
        tracker.resolve(incident.incident_id)
        self.assertEqual(tracker.open_incidents(), [])

    def test_resolve_unknown(self) -> None:
        tracker = DLPIncidentTracker()
        with self.assertRaises(DLPError):
            tracker.resolve("DLP-9999")

    def test_report_from_verdict(self) -> None:
        tracker = DLPIncidentTracker()
        verdict = PolicyVerdict(action="block", matched_rules=["r1"])
        incident = tracker.report_from_verdict(verdict, "email", "x")
        self.assertIsNotNone(incident)
        none_verdict = PolicyVerdict(action="none")
        self.assertIsNone(tracker.report_from_verdict(none_verdict, "email", "x"))


if __name__ == "__main__":
    unittest.main()
