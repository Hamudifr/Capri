"""Tests for S177 legal/e-discovery security."""

import unittest

from capri_runtime.legal_security import (
    CaseRecord,
    DiscoveryRequest,
    LegalError,
    LegalOperation,
    check_case,
    check_discovery,
    score_legal_risk,
)


class TestModel(unittest.TestCase):
    def test_case(self):
        c = CaseRecord("c1", True, True, True, True)
        self.assertEqual(c.case_id, "c1")

    def test_case_requires_id(self):
        with self.assertRaises(LegalError):
            CaseRecord("", True, True, True, True)

    def test_discovery(self):
        d = DiscoveryRequest("d1", True, True, True, True)
        self.assertEqual(d.request_id, "d1")

    def test_operation(self):
        c = CaseRecord("c1", True, True, True, True)
        d = DiscoveryRequest("d1", True, True, True, True)
        o = LegalOperation("o1", c, d, True, True)
        self.assertEqual(o.operation_id, "o1")


class TestCase(unittest.TestCase):
    def test_safe(self):
        v = check_case(CaseRecord("c1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_unencrypted(self):
        v = check_case(CaseRecord("c1", False, True, True, True))
        self.assertIn("case-unencrypted", v.reasons)

    def test_privilege_unmarked(self):
        v = check_case(CaseRecord("c1", True, False, True, True))
        self.assertIn("case-privilege-unmarked", v.reasons)

    def test_access_unrestricted(self):
        v = check_case(CaseRecord("c1", True, True, False, True))
        self.assertIn("case-access-unrestricted", v.reasons)

    def test_not_audited(self):
        v = check_case(CaseRecord("c1", True, True, True, False))
        self.assertIn("case-not-audited", v.reasons)


class TestDiscovery(unittest.TestCase):
    def test_safe(self):
        v = check_discovery(DiscoveryRequest("d1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_custodian_unidentified(self):
        v = check_discovery(DiscoveryRequest("d1", False, True, True, True))
        self.assertIn("discovery-custodian-unidentified", v.reasons)

    def test_scope_undefined(self):
        v = check_discovery(DiscoveryRequest("d1", True, False, True, True))
        self.assertIn("discovery-scope-undefined", v.reasons)

    def test_privilege_unscreened(self):
        v = check_discovery(DiscoveryRequest("d1", True, True, False, True))
        self.assertIn("discovery-privilege-unscreened", v.reasons)

    def test_response_incomplete(self):
        v = check_discovery(DiscoveryRequest("d1", True, True, True, False))
        self.assertIn("discovery-response-incomplete", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        c = CaseRecord("c1", True, True, True, True)
        d = DiscoveryRequest("d1", True, True, True, True)
        op = LegalOperation("o1", c, d, True, True)
        return score_legal_risk(op, check_case(c), check_discovery(d))

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_exfiltration(self):
        c = CaseRecord("c1", True, True, True, True)
        d = DiscoveryRequest("d1", True, True, True, True)
        op = LegalOperation("o1", c, d, True, True)
        r = score_legal_risk(op, check_case(c), check_discovery(d), True)
        self.assertIn("record-exfiltration", r.factors)

    def test_bad_case_discovery(self):
        c = CaseRecord("c1", False, False, False, False)
        d = DiscoveryRequest("d1", False, False, False, False)
        op = LegalOperation("o1", c, d, False, False)
        r = score_legal_risk(op, check_case(c), check_discovery(d))
        self.assertIn("case-unencrypted", r.factors)
        self.assertIn("discovery-custodian-unidentified", r.factors)
        self.assertIn("custody-unverified", r.factors)
        self.assertIn("communications-exposed", r.factors)

    def test_critical(self):
        c = CaseRecord("c1", False, False, False, False)
        d = DiscoveryRequest("d1", False, False, False, False)
        op = LegalOperation("o1", c, d, False, False)
        r = score_legal_risk(op, check_case(c), check_discovery(d), True)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
