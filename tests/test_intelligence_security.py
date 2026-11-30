"""Tests for S206 intelligence/espionage security."""

import unittest

from capri_runtime.intelligence_security import (
    AgentRecord,
    ClassifiedDocument,
    IntelligenceError,
    IntelligenceOperation,
    check_agent,
    check_document,
    score_intelligence_risk,
)


class TestModel(unittest.TestCase):
    def test_document(self):
        d = ClassifiedDocument("d1", True, True, True, True)
        self.assertEqual(d.document_id, "d1")

    def test_document_requires_id(self):
        with self.assertRaises(IntelligenceError):
            ClassifiedDocument("", True, True, True, True)

    def test_agent(self):
        a = AgentRecord("a1", True, True, True, True)
        self.assertEqual(a.agent_id, "a1")

    def test_operation(self):
        d = ClassifiedDocument("d1", True, True, True, True)
        a = AgentRecord("a1", True, True, True, True)
        o = IntelligenceOperation("o1", d, a, True, True)
        self.assertEqual(o.operation_id, "o1")


class TestDocument(unittest.TestCase):
    def test_safe(self):
        v = check_document(ClassifiedDocument("d1", True, True, True,
                                             True))
        self.assertTrue(v.safe)

    def test_classification_not_enforced(self):
        v = check_document(ClassifiedDocument("d1", False, True, True,
                                             True))
        self.assertIn("classification-not-enforced", v.reasons)

    def test_clearance_unverified(self):
        v = check_document(ClassifiedDocument("d1", True, False, True,
                                             True))
        self.assertIn("clearance-unverified", v.reasons)

    def test_access_unrestricted(self):
        v = check_document(ClassifiedDocument("d1", True, True, False,
                                             True))
        self.assertIn("document-access-unrestricted", v.reasons)

    def test_handling_unaudited(self):
        v = check_document(ClassifiedDocument("d1", True, True, True,
                                             False))
        self.assertIn("document-handling-unaudited", v.reasons)


class TestAgent(unittest.TestCase):
    def test_safe(self):
        v = check_agent(AgentRecord("a1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_identity_unprotected(self):
        v = check_agent(AgentRecord("a1", False, True, True, True))
        self.assertIn("agent-identity-unprotected", v.reasons)

    def test_communications_unsecured(self):
        v = check_agent(AgentRecord("a1", True, False, True, True))
        self.assertIn("agent-communications-unsecured", v.reasons)

    def test_record_access_unrestricted(self):
        v = check_agent(AgentRecord("a1", True, True, False, True))
        self.assertIn("agent-record-access-unrestricted", v.reasons)

    def test_handling_unaudited(self):
        v = check_agent(AgentRecord("a1", True, True, True, False))
        self.assertIn("agent-handling-unaudited", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        d = ClassifiedDocument("d1", True, True, True, True)
        a = AgentRecord("a1", True, True, True, True)
        op = IntelligenceOperation("o1", d, a, True, True)
        return score_intelligence_risk(op, check_document(d),
                                       check_agent(a))

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_exposure(self):
        d = ClassifiedDocument("d1", True, True, True, True)
        a = AgentRecord("a1", True, True, True, True)
        op = IntelligenceOperation("o1", d, a, True, True)
        risk = score_intelligence_risk(op, check_document(d),
                                       check_agent(a), True)
        self.assertIn("intelligence-exposure", risk.factors)

    def test_bad_document_agent(self):
        d = ClassifiedDocument("d1", False, False, False, False)
        a = AgentRecord("a1", False, False, False, False)
        op = IntelligenceOperation("o1", d, a, False, False)
        risk = score_intelligence_risk(op, check_document(d),
                                       check_agent(a))
        self.assertIn("classification-not-enforced", risk.factors)
        self.assertIn("agent-identity-unprotected", risk.factors)
        self.assertIn("operation-plan-unsecured", risk.factors)
        self.assertIn("counterintelligence-inactive", risk.factors)

    def test_critical(self):
        d = ClassifiedDocument("d1", False, False, False, False)
        a = AgentRecord("a1", False, False, False, False)
        op = IntelligenceOperation("o1", d, a, False, False)
        risk = score_intelligence_risk(op, check_document(d),
                                       check_agent(a), True)
        self.assertGreaterEqual(risk.score, 70.0)
        self.assertEqual(risk.level, "critical")


if __name__ == "__main__":
    unittest.main()
