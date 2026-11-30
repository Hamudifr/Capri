"""Tests for S107 — third-party / vendor risk management."""

from __future__ import annotations

import unittest

from capri_runtime.vendor_risk import (
    AssessmentQuestion,
    AssessmentVerdict,
    ContractCheck,
    Vendor,
    VendorAssessment,
    VendorRiskError,
    VendorRiskManager,
    VendorRiskScore,
    QuestionnaireResponse,
    QuestionnaireTemplate,
    score_assessment,
)


class TestVendor(unittest.TestCase):
    def test_invalid_criticality(self) -> None:
        with self.assertRaises(VendorRiskError):
            Vendor("v1", criticality="ultra")


class TestAssessment(unittest.TestCase):
    def test_scoring(self) -> None:
        assessment = VendorAssessment("acme")
        assessment.add_question(AssessmentQuestion("has-soc2", 30.0))
        assessment.add_question(AssessmentQuestion("has-encryption", 30.0))
        assessment.add_question(AssessmentQuestion("has-breach-plan", 40.0))
        assessment.answer("has-soc2", True)
        assessment.answer("has-encryption", True)
        assessment.answer("has-breach-plan", False)
        verdict: AssessmentVerdict = score_assessment(assessment)
        self.assertEqual(verdict.score, 60.0)
        self.assertEqual(verdict.level, "medium")

    def test_missing_required(self) -> None:
        assessment = VendorAssessment("acme")
        assessment.add_question(AssessmentQuestion("has-soc2", 50.0))
        verdict = score_assessment(assessment)
        self.assertEqual(verdict.score, 0.0)
        self.assertEqual(verdict.missing, ["has-soc2"])


class TestQuestionnaire(unittest.TestCase):
    def test_completion(self) -> None:
        template = QuestionnaireTemplate("security-q")
        template.add(AssessmentQuestion("q1"))
        template.add(AssessmentQuestion("q2"))
        response = QuestionnaireResponse("acme", "security-q")
        response.answer("q1", True)
        self.assertAlmostEqual(response.completion(template), 0.5)


class TestVendorRiskManager(unittest.TestCase):
    def test_composite_score(self) -> None:
        manager = VendorRiskManager()
        manager.register(Vendor("acme", criticality="critical",
                                data_access="pii"))
        assessment = VendorAssessment("acme")
        assessment.add_question(AssessmentQuestion("has-soc2", 100.0))
        assessment.answer("has-soc2", True)
        manager.assess(assessment)
        manager.check_contract("acme", [
            ContractCheck("encryption", True),
            ContractCheck("breach-notification", True),
        ])
        score: VendorRiskScore = manager.composite_score("acme")
        # base 100 + criticality 20 = 120 -> capped 100.
        self.assertEqual(score.score, 100.0)
        self.assertEqual(score.level, "low")

    def test_missing_clauses(self) -> None:
        manager = VendorRiskManager()
        manager.register(Vendor("acme", criticality="high"))
        assessment = VendorAssessment("acme")
        assessment.add_question(AssessmentQuestion("q", 100.0))
        assessment.answer("q", True)
        manager.assess(assessment)
        manager.check_contract("acme", [
            ContractCheck("encryption", False, required=True),
        ])
        score = manager.composite_score("acme")
        # base 100 + high criticality +10 - missing clause 15 = 95.
        self.assertEqual(score.score, 95.0)

    def test_unknown_vendor(self) -> None:
        manager = VendorRiskManager()
        score = manager.composite_score("ghost")
        self.assertEqual(score.score, 0.0)
        self.assertIn("unknown-vendor", score.factors)


if __name__ == "__main__":
    unittest.main()
