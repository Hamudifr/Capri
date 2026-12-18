"""Tests for S79 — GRC workflows."""

from __future__ import annotations

import unittest

from capri_runtime.grc import (
    AuditCalendar,
    AuditEvent,
    ControlTest,
    ControlTesting,
    GRCError,
    Issue,
    IssueTracker,
    Policy,
    PolicyRegistry,
    Risk,
    RiskRegister,
    Treatment,
    risk_score,
)


class TestRisk(unittest.TestCase):
    def test_scoring(self) -> None:
        self.assertEqual(risk_score("low", "low").score, 1)
        self.assertEqual(risk_score("high", "high").score, 9)
        self.assertEqual(risk_score("very-high", "very-high").level, "critical")

    def test_invalid_levels(self) -> None:
        with self.assertRaises(GRCError):
            risk_score("bogus", "low")

    def test_register(self) -> None:
        register = RiskRegister()
        register.add(Risk("R1", "fire", "medium", "high"))
        register.add(Risk("R2", "flood", "low", "medium"))
        highest = register.highest()
        self.assertEqual(highest.risk_id, "R1")
        self.assertEqual(register.summary()["total"], 2)

    def test_treatment(self) -> None:
        risk = Risk("R1", "fire", "medium", "high")
        risk.update_treatment(Treatment.MITIGATE, "owner-a")
        self.assertEqual(risk.status, "treated")
        risk.close()
        self.assertEqual(risk.status, "closed")


class TestControlTesting(unittest.TestCase):
    def test_coverage(self) -> None:
        testing = ControlTesting()
        testing.add(ControlTest("AC-1", "T1", "pass"))
        testing.add(ControlTest("AU-2", "T2", "fail"))
        self.assertAlmostEqual(testing.coverage(["AC-1", "AU-2", "SC-1"]), 2 / 3)

    def test_failing(self) -> None:
        testing = ControlTesting()
        testing.add(ControlTest("AC-1", "T1", "pass"))
        testing.add(ControlTest("AC-1", "T2", "fail"))  # latest wins
        self.assertEqual(testing.failing_controls(), ["AC-1"])


class TestAuditCalendar(unittest.TestCase):
    def test_overdue(self) -> None:
        calendar = AuditCalendar(now=100.0)
        calendar.add(AuditEvent("E1", "Q1 audit", due=50.0))
        calendar.add(AuditEvent("E2", "Q2 audit", due=100.0))
        self.assertEqual(len(calendar.overdue()), 1)
        self.assertEqual(len(calendar.evidence_due_now()), 1)

    def test_submit(self) -> None:
        calendar = AuditCalendar(now=100.0)
        event = AuditEvent("E1", "Q1", due=50.0)
        calendar.add(event)
        event.submit("evidence-doc")
        self.assertEqual(calendar.overdue(), [])
        self.assertAlmostEqual(calendar.completion_rate(), 1.0)


class TestPolicies(unittest.TestCase):
    def test_due_review(self) -> None:
        registry = PolicyRegistry()
        registry.add(Policy("P1", "AUP", last_review=0.0, review_cycle_days=30))
        registry.add(Policy("P2", "DLP", last_review=0.0, review_cycle_days=365))
        due = registry.due_for_review(now=60.0)
        self.assertEqual([p.policy_id for p in due], ["P1"])


class TestIssues(unittest.TestCase):
    def test_lifecycle(self) -> None:
        tracker = IssueTracker()
        tracker.add(Issue("I1", "fix patch", "high", due=10.0))
        tracker.add(Issue("I2", "update docs", "low", due=50.0))
        self.assertEqual(len(tracker.open_issues()), 2)
        self.assertEqual([i.issue_id for i in tracker.overdue(now=20.0)], ["I1"])
        tracker.issues["I1"].resolve()
        self.assertAlmostEqual(tracker.resolution_rate(), 0.5)

    def test_waive(self) -> None:
        tracker = IssueTracker()
        tracker.add(Issue("I1", "fix", "high"))
        tracker.issues["I1"].waive()
        self.assertEqual(len(tracker.open_issues()), 0)
        self.assertAlmostEqual(tracker.resolution_rate(), 1.0)


if __name__ == "__main__":
    unittest.main()
