import unittest

import capri_runtime.gdpr_security as m


class TestGdprProcessing(unittest.TestCase):
    def test_all_healthy(self):
        p = m.DataProcessing("P1", True, True, True, True)
        self.assertTrue(m.check_processing(p).safe)

    def test_basis_undocumented(self):
        p = m.DataProcessing("P2", False, True, True, True)
        v = m.check_processing(p)
        self.assertFalse(v.safe)
        self.assertIn("lawful-basis-undocumented", v.reasons)

    def test_consent_not_captured(self):
        p = m.DataProcessing("P3", True, False, True, True)
        self.assertIn("consent-not-captured", m.check_processing(p).reasons)

    def test_data_not_minimized(self):
        p = m.DataProcessing("P4", True, True, False, True)
        self.assertIn("data-not-minimized", m.check_processing(p).reasons)

    def test_retention_unenforced(self):
        p = m.DataProcessing("P5", True, True, True, False)
        self.assertIn("retention-policy-unenforced", m.check_processing(p).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.GdprError):
            m.DataProcessing("  ", True, True, True, True)


class TestGdprRights(unittest.TestCase):
    def test_all_healthy(self):
        r = m.SubjectRights("S1", True, True, True, True)
        self.assertTrue(m.check_rights(r).safe)

    def test_access_unfulfilled(self):
        r = m.SubjectRights("S2", False, True, True, True)
        self.assertFalse(m.check_rights(r).safe)

    def test_erasure_unfulfilled(self):
        r = m.SubjectRights("S3", True, False, True, True)
        self.assertIn("erasure-requests-unfulfilled", m.check_rights(r).reasons)

    def test_portability_unfulfilled(self):
        r = m.SubjectRights("S4", True, True, False, True)
        self.assertIn("portability-requests-unfulfilled", m.check_rights(r).reasons)

    def test_response_time_noncompliant(self):
        r = m.SubjectRights("S5", True, True, True, False)
        self.assertIn("response-time-noncompliant", m.check_rights(r).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.GdprError):
            m.SubjectRights("", True, True, True, True)


class TestGdprOperation(unittest.TestCase):
    def _op(self):
        p = m.DataProcessing("P", True, True, True, True)
        r = m.SubjectRights("S", True, True, True, True)
        return m.ComplianceOperation("O1", p, r, True, True)

    def test_healthy_score_low(self):
        op = self._op()
        score = m.score_gdpr_risk(op, m.check_processing(op.processing),
                                  m.check_rights(op.rights))
        self.assertEqual(score.score, 0.0)
        self.assertEqual(score.level, "low")

    def test_data_breach_penalty(self):
        op = self._op()
        score = m.score_gdpr_risk(op, m.check_processing(op.processing),
                                  m.check_rights(op.rights), data_breach=True)
        self.assertEqual(score.score, 30.0)
        self.assertIn("data-breach", score.factors)

    def test_transfer_unverified(self):
        p = m.DataProcessing("P", True, True, True, True)
        r = m.SubjectRights("S", True, True, True, True)
        op = m.ComplianceOperation("O", p, r, False, True)
        score = m.score_gdpr_risk(op, m.check_processing(p), m.check_rights(r))
        self.assertEqual(score.score, 15.0)

    def test_notification_unready(self):
        p = m.DataProcessing("P", True, True, True, True)
        r = m.SubjectRights("S", True, True, True, True)
        op = m.ComplianceOperation("O", p, r, True, False)
        score = m.score_gdpr_risk(op, m.check_processing(p), m.check_rights(r))
        self.assertEqual(score.score, 10.0)

    def test_capped_at_100(self):
        p = m.DataProcessing("P", False, False, False, False)
        r = m.SubjectRights("S", False, False, False, False)
        op = m.ComplianceOperation("O", p, r, False, False)
        score = m.score_gdpr_risk(op, m.check_processing(p),
                                  m.check_rights(r), data_breach=True)
        self.assertEqual(score.score, 100.0)
        self.assertEqual(score.level, "critical")

    def test_empty_operation_id(self):
        p = m.DataProcessing("P", True, True, True, True)
        r = m.SubjectRights("S", True, True, True, True)
        with self.assertRaises(m.GdprError):
            m.ComplianceOperation("  ", p, r, True, True)


if __name__ == "__main__":
    unittest.main()
