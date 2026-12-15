import unittest

import capri_runtime.diplomacy_security as m


class TestDiplomacyFacility(unittest.TestCase):
    def test_all_healthy(self):
        f = m.MissionFacility("F1", True, True, True, True)
        self.assertTrue(m.check_facility(f).safe)

    def test_compound_unsecured(self):
        f = m.MissionFacility("F2", False, True, True, True)
        v = m.check_facility(f)
        self.assertFalse(v.safe)
        self.assertIn("compound-unsecured", v.reasons)

    def test_access_uncontrolled(self):
        f = m.MissionFacility("F3", True, False, True, True)
        self.assertIn("mission-access-uncontrolled", m.check_facility(f).reasons)

    def test_surveillance_inactive(self):
        f = m.MissionFacility("F4", True, True, False, True)
        self.assertIn("surveillance-inactive", m.check_facility(f).reasons)

    def test_panic_alert_unready(self):
        f = m.MissionFacility("F5", True, True, True, False)
        self.assertIn("panic-alert-unready", m.check_facility(f).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.DiplomacyError):
            m.MissionFacility("  ", True, True, True, True)


class TestDiplomacyCommunication(unittest.TestCase):
    def test_all_healthy(self):
        c = m.DiplomaticCommunication("C1", True, True, True, True)
        self.assertTrue(m.check_communication(c).safe)

    def test_unencrypted(self):
        c = m.DiplomaticCommunication("C2", False, True, True, True)
        self.assertFalse(m.check_communication(c).safe)

    def test_integrity_unverified(self):
        c = m.DiplomaticCommunication("C3", True, False, True, True)
        self.assertIn("communication-integrity-unverified", m.check_communication(c).reasons)

    def test_access_unrestricted(self):
        c = m.DiplomaticCommunication("C4", True, True, False, True)
        self.assertIn("communication-access-unrestricted", m.check_communication(c).reasons)

    def test_not_audited(self):
        c = m.DiplomaticCommunication("C5", True, True, True, False)
        self.assertIn("communication-not-audited", m.check_communication(c).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.DiplomacyError):
            m.DiplomaticCommunication("", True, True, True, True)


class TestDiplomacyOperation(unittest.TestCase):
    def _op(self):
        f = m.MissionFacility("F", True, True, True, True)
        c = m.DiplomaticCommunication("C", True, True, True, True)
        return m.DiplomaticOperation("O1", f, c, True, True)

    def test_healthy_score_low(self):
        op = self._op()
        score = m.score_diplomacy_risk(op, m.check_facility(op.facility),
                                      m.check_communication(op.communication))
        self.assertEqual(score.score, 0.0)
        self.assertEqual(score.level, "low")

    def test_breach_penalty(self):
        op = self._op()
        score = m.score_diplomacy_risk(op, m.check_facility(op.facility),
                                      m.check_communication(op.communication),
                                      breach=True)
        self.assertEqual(score.score, 30.0)
        self.assertIn("diplomatic-breach", score.factors)

    def test_personnel_unprotected(self):
        f = m.MissionFacility("F", True, True, True, True)
        c = m.DiplomaticCommunication("C", True, True, True, True)
        op = m.DiplomaticOperation("O", f, c, False, True)
        score = m.score_diplomacy_risk(op, m.check_facility(f), m.check_communication(c))
        self.assertEqual(score.score, 15.0)

    def test_immunity_not_respected(self):
        f = m.MissionFacility("F", True, True, True, True)
        c = m.DiplomaticCommunication("C", True, True, True, True)
        op = m.DiplomaticOperation("O", f, c, True, False)
        score = m.score_diplomacy_risk(op, m.check_facility(f), m.check_communication(c))
        self.assertEqual(score.score, 10.0)

    def test_capped_at_100(self):
        f = m.MissionFacility("F", False, False, False, False)
        c = m.DiplomaticCommunication("C", False, False, False, False)
        op = m.DiplomaticOperation("O", f, c, False, False)
        score = m.score_diplomacy_risk(op, m.check_facility(f),
                                      m.check_communication(c), breach=True)
        self.assertEqual(score.score, 100.0)
        self.assertEqual(score.level, "critical")

    def test_empty_operation_id(self):
        f = m.MissionFacility("F", True, True, True, True)
        c = m.DiplomaticCommunication("C", True, True, True, True)
        with self.assertRaises(m.DiplomacyError):
            m.DiplomaticOperation("  ", f, c, True, True)


if __name__ == "__main__":
    unittest.main()
