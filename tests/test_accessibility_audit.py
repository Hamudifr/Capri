"""Tests for capri_runtime.accessibility_audit - WCAG 2.2 check contract."""
from __future__ import annotations

import unittest

from capri_runtime.accessibility_audit import (
    AccessibilityAudit,
    AccessibilityAuditError,
    AccessibilityCheck,
    AccessibilityLedger,
    build_audit,
)


def _chk(crit="1.4.3", desc="contrast", req=4.5, meas=5.0, unit=":1",
         comp="at_least"):
    return AccessibilityCheck(crit, desc, req, meas, unit, comp)


class AccessibilityCheckTests(unittest.TestCase):

    def test_at_least_pass(self) -> None:
        self.assertTrue(_chk(req=4.5, meas=5.0).passed)

    def test_at_least_fail(self) -> None:
        self.assertFalse(_chk(req=4.5, meas=3.8).passed)

    def test_at_least_boundary(self) -> None:
        self.assertTrue(_chk(req=4.5, meas=4.5).passed)

    def test_at_most_pass(self) -> None:
        self.assertTrue(_chk(req=1, meas=0, comp="at_most").passed)

    def test_at_most_fail(self) -> None:
        self.assertFalse(_chk(req=1, meas=2, comp="at_most").passed)

    def test_invalid_comparison_rejected(self) -> None:
        with self.assertRaises(AccessibilityAuditError):
            _chk(comp="exactly")

    def test_invalid_numbers_rejected(self) -> None:
        with self.assertRaises(AccessibilityAuditError):
            AccessibilityCheck("1.4.3", "c", "4.5", 5.0, ":1")
        with self.assertRaises(AccessibilityAuditError):
            AccessibilityCheck("1.4.3", "c", 4.5, "5.0", ":1")


class BuildAuditTests(unittest.TestCase):

    def test_all_pass(self) -> None:
        checks = (
            _chk("1.4.3", "contrast normal", 4.5, 5.2),
            _chk("2.5.8", "target size", 24, 28, "px"),
        )
        audit = build_audit("form", checks)
        self.assertTrue(audit.passed)
        self.assertEqual(audit.compliance_rate, 1.0)
        self.assertEqual(audit.failing_checks, ())

    def test_partial_compliance(self) -> None:
        checks = (
            _chk("1.4.3", "contrast normal", 4.5, 3.8),   # fails
            _chk("2.5.8", "target size", 24, 20, "px"),   # fails
            _chk("1.4.6", "contrast large", 3.0, 4.1),    # passes
        )
        audit = build_audit("form", checks)
        self.assertFalse(audit.passed)
        self.assertAlmostEqual(audit.compliance_rate, 1 / 3)
        self.assertEqual(len(audit.failing_checks), 2)
        self.assertEqual(len(audit.passed_checks), 1)

    def test_empty_audit(self) -> None:
        audit = build_audit("empty", ())
        self.assertFalse(audit.passed)
        self.assertEqual(audit.compliance_rate, 0.0)

    def test_invalid_inputs_rejected(self) -> None:
        with self.assertRaises(AccessibilityAuditError):
            build_audit("", (_chk(),))
        with self.assertRaises(AccessibilityAuditError):
            build_audit("t", "not-a-tuple")
        with self.assertRaises(AccessibilityAuditError):
            build_audit("t", (_chk(), "bad"))


class AccessibilityLedgerTests(unittest.TestCase):

    def test_record_and_retrieve(self) -> None:
        led = AccessibilityLedger(max_size=4)
        audit = led.record("form", (_chk(),))
        self.assertIsInstance(audit, AccessibilityAudit)
        self.assertEqual(led.count(), 1)
        self.assertEqual(led.all(), (audit,))

    def test_bounded_fifo(self) -> None:
        led = AccessibilityLedger(max_size=2)
        for i in range(4):
            led.record(f"t{i}", (_chk(),))
        self.assertEqual(led.count(), 2)
        self.assertEqual([a.target for a in led.all()], ["t2", "t3"])

    def test_invalid_max_size_rejected(self) -> None:
        with self.assertRaises(AccessibilityAuditError):
            AccessibilityLedger(max_size=0)
        with self.assertRaises(AccessibilityAuditError):
            AccessibilityLedger(max_size=100)


if __name__ == "__main__":
    unittest.main()
