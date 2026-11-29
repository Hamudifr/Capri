"""Tests for the non-destructive audit reports and hostile-input guard (S15)."""
from __future__ import annotations

import unittest

from capri_runtime.audit_report import (
    AuditReportError,
    AuditFinding,
    AuditReport,
    AuditReporter,
    HostileInputGuard,
    subject_unchanged,
)


class GuardTests(unittest.TestCase):
    def setUp(self) -> None:
        self.guard = HostileInputGuard()

    def test_clean_text_passes(self) -> None:
        res = self.guard.inspect("Apple Inc. reported revenues of 394328")
        self.assertTrue(res.clean)
        self.assertEqual(res.reasons, ())

    def test_none_is_clean(self) -> None:
        self.assertTrue(self.guard.inspect(None).clean)

    def test_numbers_are_clean(self) -> None:
        self.assertTrue(self.guard.inspect(42).clean)
        self.assertTrue(self.guard.inspect(True).clean)

    def test_oversized_rejected(self) -> None:
        res = self.guard.inspect("x" * 5000)
        self.assertFalse(res.clean)
        self.assertIn("oversized", res.reasons)

    def test_surrogate_rejected(self) -> None:
        res = self.guard.inspect("bad\ud800")
        self.assertFalse(res.clean)
        self.assertIn("invalid-unicode", res.reasons)

    def test_control_chars_rejected(self) -> None:
        res = self.guard.inspect("ok\x00bad")
        self.assertFalse(res.clean)
        self.assertIn("control-characters", res.reasons)

    def test_newline_and_tab_allowed(self) -> None:
        self.assertTrue(self.guard.inspect("line1\nline2\ttabbed").clean)

    def test_sql_injection_detected(self) -> None:
        res = self.guard.inspect("1; DROP TABLE users--")
        self.assertFalse(res.clean)
        self.assertIn("sql", res.reasons)

    def test_template_injection_detected(self) -> None:
        res = self.guard.inspect("hello ${bad} world")
        self.assertFalse(res.clean)
        self.assertIn("template", res.reasons)

    def test_path_traversal_detected(self) -> None:
        res = self.guard.inspect("../../etc/passwd")
        self.assertFalse(res.clean)
        self.assertIn("path-traversal", res.reasons)

    def test_command_injection_detected(self) -> None:
        res = self.guard.inspect("run `whoami` now")
        self.assertFalse(res.clean)
        self.assertTrue(any("command" in r for r in res.reasons))

    def test_non_text_scalar_rejected(self) -> None:
        res = self.guard.inspect(["list"])
        self.assertFalse(res.clean)

    def test_max_text_bounds_validated(self) -> None:
        with self.assertRaises(AuditReportError):
            HostileInputGuard(max_text=0)


class ReporterTests(unittest.TestCase):
    def setUp(self) -> None:
        self.reporter = AuditReporter()

    def test_clean_subject_report(self) -> None:
        subject = {"entity": "Apple Inc.", "revenue": "394328", "status": "ok"}
        report = self.reporter.report("goal-1", subject)
        self.assertTrue(report.clean)
        self.assertEqual(report.findings, ())
        self.assertEqual(report.critical_count, 0)

    def test_hostile_subject_flagged(self) -> None:
        subject = {"entity": "Apple", "payload": "1; DROP TABLE x--"}
        report = self.reporter.report("goal-1", subject)
        self.assertFalse(report.clean)
        self.assertTrue(any(f.category == "hostile-input" for f in report.findings))
        self.assertGreater(report.critical_count, 0)

    def test_non_destructive_subject_unchanged(self) -> None:
        subject = {"entity": "Apple Inc.", "note": "hello ${world}"}
        report = self.reporter.report("goal-1", subject)
        # The subject dict is not mutated by reporting.
        self.assertEqual(subject["note"], "hello ${world}")
        self.assertTrue(subject_unchanged(subject, report.subject_digest, self.reporter))

    def test_digest_detects_tampering(self) -> None:
        subject = {"entity": "Apple Inc.", "value": "100"}
        report = self.reporter.report("goal-1", subject)
        # Tamper with the subject after reporting.
        subject["value"] = "999"
        self.assertFalse(subject_unchanged(subject, report.subject_digest, self.reporter))

    def test_report_id_derives_from_digest(self) -> None:
        report = self.reporter.report("goal-1", {"a": "1"})
        self.assertTrue(report.report_id.startswith("audit-"))

    def test_invalid_subject_id(self) -> None:
        with self.assertRaises(AuditReportError):
            self.reporter.report("", {"a": "1"})

    def test_oversized_subject_rejected(self) -> None:
        big = {f"f{i}": "x" for i in range(250)}
        with self.assertRaises(AuditReportError):
            self.reporter.report("goal-1", big)


class DataclassValidationTests(unittest.TestCase):
    def test_finding_severity_validated(self) -> None:
        with self.assertRaises(AuditReportError):
            AuditFinding("bad", "cat", "msg")

    def test_report_findings_bounded(self) -> None:
        findings = tuple(AuditFinding("info", "c", f"m{i}") for i in range(201))
        with self.assertRaises(AuditReportError):
            AuditReport("r", "s", findings, "d", True)


if __name__ == "__main__":
    unittest.main()
