import unittest

import capri_runtime.journalism_security as m


class TestJournalismSource(unittest.TestCase):
    def test_all_healthy(self):
        s = m.SourceProtection("SP1", True, True, True, True)
        self.assertTrue(m.check_source(s).safe)

    def test_identity_unprotected(self):
        s = m.SourceProtection("SP2", False, True, True, True)
        v = m.check_source(s)
        self.assertFalse(v.safe)
        self.assertIn("source-identity-unprotected", v.reasons)

    def test_communications_unsecured(self):
        s = m.SourceProtection("SP3", True, False, True, True)
        self.assertIn("source-communications-unsecured", m.check_source(s).reasons)

    def test_access_unrestricted(self):
        s = m.SourceProtection("SP4", True, True, False, True)
        self.assertIn("source-access-unrestricted", m.check_source(s).reasons)

    def test_not_audited(self):
        s = m.SourceProtection("SP5", True, True, True, False)
        self.assertIn("source-not-audited", m.check_source(s).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.JournalismError):
            m.SourceProtection("  ", True, True, True, True)


class TestJournalismNewsroom(unittest.TestCase):
    def test_all_healthy(self):
        n = m.NewsroomIntegrity("N1", True, True, True, True)
        self.assertTrue(m.check_newsroom(n).safe)

    def test_editorial_unverified(self):
        n = m.NewsroomIntegrity("N2", False, True, True, True)
        self.assertFalse(m.check_newsroom(n).safe)

    def test_access_uncontrolled(self):
        n = m.NewsroomIntegrity("N3", True, False, True, True)
        self.assertIn("newsroom-access-uncontrolled", m.check_newsroom(n).reasons)

    def test_reporting_unverified(self):
        n = m.NewsroomIntegrity("N4", True, True, False, True)
        self.assertIn("reporting-unverified", m.check_newsroom(n).reasons)

    def test_surveillance_undetected(self):
        n = m.NewsroomIntegrity("N5", True, True, True, False)
        self.assertIn("surveillance-undetected", m.check_newsroom(n).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.JournalismError):
            m.NewsroomIntegrity("", True, True, True, True)


class TestJournalismOperation(unittest.TestCase):
    def _op(self):
        s = m.SourceProtection("SP", True, True, True, True)
        n = m.NewsroomIntegrity("N", True, True, True, True)
        return m.JournalismOperation("O1", s, n, True, True)

    def test_healthy_score_low(self):
        op = self._op()
        score = m.score_journalism_risk(op, m.check_source(op.source),
                                        m.check_newsroom(op.newsroom))
        self.assertEqual(score.score, 0.0)
        self.assertEqual(score.level, "low")

    def test_attack_penalty(self):
        op = self._op()
        score = m.score_journalism_risk(op, m.check_source(op.source),
                                        m.check_newsroom(op.newsroom), attack=True)
        self.assertEqual(score.score, 30.0)
        self.assertIn("press-attack", score.factors)

    def test_reporter_safety_inactive(self):
        s = m.SourceProtection("SP", True, True, True, True)
        n = m.NewsroomIntegrity("N", True, True, True, True)
        op = m.JournalismOperation("O", s, n, False, True)
        score = m.score_journalism_risk(op, m.check_source(s), m.check_newsroom(n))
        self.assertEqual(score.score, 15.0)

    def test_legal_defense_unready(self):
        s = m.SourceProtection("SP", True, True, True, True)
        n = m.NewsroomIntegrity("N", True, True, True, True)
        op = m.JournalismOperation("O", s, n, True, False)
        score = m.score_journalism_risk(op, m.check_source(s), m.check_newsroom(n))
        self.assertEqual(score.score, 10.0)

    def test_capped_at_100(self):
        s = m.SourceProtection("SP", False, False, False, False)
        n = m.NewsroomIntegrity("N", False, False, False, False)
        op = m.JournalismOperation("O", s, n, False, False)
        score = m.score_journalism_risk(op, m.check_source(s),
                                        m.check_newsroom(n), attack=True)
        self.assertEqual(score.score, 100.0)
        self.assertEqual(score.level, "critical")

    def test_empty_operation_id(self):
        s = m.SourceProtection("SP", True, True, True, True)
        n = m.NewsroomIntegrity("N", True, True, True, True)
        with self.assertRaises(m.JournalismError):
            m.JournalismOperation("  ", s, n, True, True)


if __name__ == "__main__":
    unittest.main()
