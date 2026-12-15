"""Tests for S181 law-enforcement/judicial security."""

import unittest

from capri_runtime.law_enforcement_security import (
    CustodyEvent,
    EvidenceRecord,
    LawEnforcementError,
    LawEnforcementOperation,
    check_custody,
    check_evidence,
    score_law_enforcement_risk,
)


class TestModel(unittest.TestCase):
    def test_evidence(self):
        e = EvidenceRecord("e1", True, True, True, True)
        self.assertEqual(e.evidence_id, "e1")

    def test_evidence_requires_id(self):
        with self.assertRaises(LawEnforcementError):
            EvidenceRecord("", True, True, True, True)

    def test_custody(self):
        c = CustodyEvent("c1", True, True, True, True)
        self.assertEqual(c.event_id, "c1")

    def test_operation(self):
        e = EvidenceRecord("e1", True, True, True, True)
        c = CustodyEvent("c1", True, True, True, True)
        o = LawEnforcementOperation("o1", e, c, True, True)
        self.assertEqual(o.operation_id, "o1")


class TestEvidence(unittest.TestCase):
    def test_safe(self):
        v = check_evidence(EvidenceRecord("e1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_collection_insecure(self):
        v = check_evidence(EvidenceRecord("e1", False, True, True, True))
        self.assertIn("evidence-collection-insecure", v.reasons)

    def test_not_sealed(self):
        v = check_evidence(EvidenceRecord("e1", True, False, True, True))
        self.assertIn("evidence-not-sealed", v.reasons)

    def test_integrity_unverified(self):
        v = check_evidence(EvidenceRecord("e1", True, True, False, True))
        self.assertIn("evidence-integrity-unverified", v.reasons)

    def test_access_unrestricted(self):
        v = check_evidence(EvidenceRecord("e1", True, True, True, False))
        self.assertIn("evidence-access-unrestricted", v.reasons)


class TestCustody(unittest.TestCase):
    def test_safe(self):
        v = check_custody(CustodyEvent("c1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_detainee_unidentified(self):
        v = check_custody(CustodyEvent("c1", False, True, True, True))
        self.assertIn("detainee-unidentified", v.reasons)

    def test_transfer_undocumented(self):
        v = check_custody(CustodyEvent("c1", True, False, True, True))
        self.assertIn("transfer-undocumented", v.reasons)

    def test_location_unverified(self):
        v = check_custody(CustodyEvent("c1", True, True, False, True))
        self.assertIn("custody-location-unverified", v.reasons)

    def test_nonauthorized_access(self):
        v = check_custody(CustodyEvent("c1", True, True, True, False))
        self.assertIn("nonauthorized-access", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        e = EvidenceRecord("e1", True, True, True, True)
        c = CustodyEvent("c1", True, True, True, True)
        op = LawEnforcementOperation("o1", e, c, True, True)
        return score_law_enforcement_risk(op, check_evidence(e),
                                          check_custody(c))

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_integrity_breach(self):
        e = EvidenceRecord("e1", True, True, True, True)
        c = CustodyEvent("c1", True, True, True, True)
        op = LawEnforcementOperation("o1", e, c, True, True)
        r = score_law_enforcement_risk(op, check_evidence(e),
                                       check_custody(c), True)
        self.assertIn("records-integrity-breach", r.factors)

    def test_bad_evidence_custody(self):
        e = EvidenceRecord("e1", False, False, False, False)
        c = CustodyEvent("c1", False, False, False, False)
        op = LawEnforcementOperation("o1", e, c, False, False)
        r = score_law_enforcement_risk(op, check_evidence(e),
                                       check_custody(c))
        self.assertIn("evidence-collection-insecure", r.factors)
        self.assertIn("detainee-unidentified", r.factors)
        self.assertIn("court-records-unchecked", r.factors)
        self.assertIn("personnel-credentials-unverified", r.factors)

    def test_critical(self):
        e = EvidenceRecord("e1", False, False, False, False)
        c = CustodyEvent("c1", False, False, False, False)
        op = LawEnforcementOperation("o1", e, c, False, False)
        r = score_law_enforcement_risk(op, check_evidence(e),
                                       check_custody(c), True)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
