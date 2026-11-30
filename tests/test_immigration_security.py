"""Tests for S191 immigration/identity-document security."""

import unittest

from capri_runtime.immigration_security import (
    AdjudicationRecord,
    IdentityDocument,
    ImmigrationError,
    ImmigrationOperation,
    check_adjudication,
    check_document,
    score_immigration_risk,
)


class TestModel(unittest.TestCase):
    def test_document(self):
        d = IdentityDocument("d1", True, True, True, True)
        self.assertEqual(d.document_id, "d1")

    def test_document_requires_id(self):
        with self.assertRaises(ImmigrationError):
            IdentityDocument("", True, True, True, True)

    def test_case(self):
        c = AdjudicationRecord("c1", True, True, True, True)
        self.assertEqual(c.case_id, "c1")

    def test_operation(self):
        d = IdentityDocument("d1", True, True, True, True)
        c = AdjudicationRecord("c1", True, True, True, True)
        o = ImmigrationOperation("o1", d, c, True, True)
        self.assertEqual(o.operation_id, "o1")


class TestDocument(unittest.TestCase):
    def test_safe(self):
        v = check_document(IdentityDocument("d1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_not_authentic(self):
        v = check_document(IdentityDocument("d1", False, True, True, True))
        self.assertIn("document-not-authentic", v.reasons)

    def test_issuer_unverified(self):
        v = check_document(IdentityDocument("d1", True, False, True, True))
        self.assertIn("issuer-unverified", v.reasons)

    def test_integrity_unverified(self):
        v = check_document(IdentityDocument("d1", True, True, False, True))
        self.assertIn("document-integrity-unverified", v.reasons)

    def test_access_unrestricted(self):
        v = check_document(IdentityDocument("d1", True, True, True, False))
        self.assertIn("document-access-unrestricted", v.reasons)


class TestAdjudication(unittest.TestCase):
    def test_safe(self):
        v = check_adjudication(AdjudicationRecord("c1", True, True, True,
                                                 True))
        self.assertTrue(v.safe)

    def test_identity_unverified(self):
        v = check_adjudication(AdjudicationRecord("c1", False, True, True,
                                                 True))
        self.assertIn("applicant-identity-unverified", v.reasons)

    def test_decision_unchecked(self):
        v = check_adjudication(AdjudicationRecord("c1", True, False, True,
                                                 True))
        self.assertIn("decision-integrity-unchecked", v.reasons)

    def test_not_audited(self):
        v = check_adjudication(AdjudicationRecord("c1", True, True, False,
                                                 True))
        self.assertIn("adjudication-not-audited", v.reasons)

    def test_access_uncontrolled(self):
        v = check_adjudication(AdjudicationRecord("c1", True, True, True,
                                                 False))
        self.assertIn("adjudication-access-uncontrolled", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        d = IdentityDocument("d1", True, True, True, True)
        c = AdjudicationRecord("c1", True, True, True, True)
        op = ImmigrationOperation("o1", d, c, True, True)
        return score_immigration_risk(op, check_document(d),
                                      check_adjudication(c))

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_forgery(self):
        d = IdentityDocument("d1", True, True, True, True)
        c = AdjudicationRecord("c1", True, True, True, True)
        op = ImmigrationOperation("o1", d, c, True, True)
        r = score_immigration_risk(op, check_document(d),
                                   check_adjudication(c), True)
        self.assertIn("document-forgery", r.factors)

    def test_bad_document_case(self):
        d = IdentityDocument("d1", False, False, False, False)
        c = AdjudicationRecord("c1", False, False, False, False)
        op = ImmigrationOperation("o1", d, c, False, False)
        r = score_immigration_risk(op, check_document(d),
                                   check_adjudication(c))
        self.assertIn("document-not-authentic", r.factors)
        self.assertIn("applicant-identity-unverified", r.factors)
        self.assertIn("registry-integrity-unchecked", r.factors)
        self.assertIn("biometric-verification-not-performed", r.factors)

    def test_critical(self):
        d = IdentityDocument("d1", False, False, False, False)
        c = AdjudicationRecord("c1", False, False, False, False)
        op = ImmigrationOperation("o1", d, c, False, False)
        r = score_immigration_risk(op, check_document(d),
                                   check_adjudication(c), True)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
