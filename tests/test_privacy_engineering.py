"""Tests for S72 — privacy engineering."""

from __future__ import annotations

import unittest

from capri_runtime.privacy_engineering import (
    DataField,
    DPIAReport,
    ProcessingActivity,
    Record,
    PrivacyError,
    classification_policy,
    k_anonymize,
    reidentification_risk,
)


class TestClassification(unittest.TestCase):
    def test_policy(self) -> None:
        field = DataField("ssn", "restricted", is_personal=True)
        self.assertIn("strict", classification_policy(field))

    def test_invalid_sensitivity(self) -> None:
        with self.assertRaises(PrivacyError):
            DataField("x", "bogus")


class TestKAnonymity(unittest.TestCase):
    def test_groups_and_k(self) -> None:
        records = [
            Record({"zip": "12345", "age": "34"}),
            Record({"zip": "12345", "age": "41"}),
            Record({"zip": "12345", "age": "52"}),
            Record({"zip": "99999", "age": "30"}),
        ]
        anonymized = k_anonymize(records, ["zip", "age"], levels=0)
        # zip 12345 group has 3, zip 99999 group has 1 -> k = 1
        self.assertEqual(anonymized.k, 1)
        self.assertFalse(anonymized.is_k_anonymous(3))

    def test_generalization_raises_k(self) -> None:
        # Zip codes differ in the last digit; generalization drops it so
        # all three records group together (same age bucket too).
        records = [
            Record({"zip": "12345", "age": "34"}),
            Record({"zip": "12346", "age": "34"}),
            Record({"zip": "12347", "age": "34"}),
        ]
        anonymized = k_anonymize(records, ["zip", "age"], levels=1)
        self.assertEqual(anonymized.k, 3)
        self.assertTrue(anonymized.is_k_anonymous(3))


class TestReidentification(unittest.TestCase):
    def test_risk_levels(self) -> None:
        # k=3 -> medium
        records = [
            Record({"zip": "12345"}),
            Record({"zip": "12345"}),
            Record({"zip": "12345"}),
        ]
        anonymized = k_anonymize(records, ["zip"], levels=0)
        risk = reidentification_risk(anonymized)
        self.assertEqual(risk.k, 3)
        self.assertEqual(risk.risk, "medium")

    def test_high_risk(self) -> None:
        records = [Record({"zip": "12345"}), Record({"zip": "99999"})]
        anonymized = k_anonymize(records, ["zip"], levels=0)
        risk = reidentification_risk(anonymized)
        self.assertEqual(risk.risk, "high")


class TestDPIA(unittest.TestCase):
    def test_score_and_mitigation(self) -> None:
        report = DPIAReport()
        report.add(ProcessingActivity(
            "health records", "treatment", uses_personal_data=True,
            sensitivity="restricted", scale=4))
        self.assertGreater(report.score(), 0)
        self.assertTrue(report.requires_mitigation())
        self.assertIn("pseudonymization", report.mitigations())

    def test_low_risk_no_mitigation(self) -> None:
        report = DPIAReport()
        report.add(ProcessingActivity(
            "public website", "marketing", uses_personal_data=False,
            sensitivity="public", scale=1))
        self.assertFalse(report.requires_mitigation())
        self.assertEqual(report.mitigations(), [])


if __name__ == "__main__":
    unittest.main()
