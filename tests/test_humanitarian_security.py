import unittest

import capri_runtime.humanitarian_security as m


class TestHumanitarianConvoy(unittest.TestCase):
    def test_all_healthy(self):
        c = m.ConvoyMission("M1", True, True, True, True)
        self.assertTrue(m.check_convoy(c).safe)

    def test_route_unverified(self):
        c = m.ConvoyMission("M2", False, True, True, True)
        v = m.check_convoy(c)
        self.assertFalse(v.safe)
        self.assertIn("route-security-unverified", v.reasons)

    def test_escort_absent(self):
        c = m.ConvoyMission("M3", True, False, True, True)
        self.assertIn("convoy-escort-absent", m.check_convoy(c).reasons)

    def test_cargo_unverified(self):
        c = m.ConvoyMission("M4", True, True, False, True)
        self.assertIn("cargo-integrity-unverified", m.check_convoy(c).reasons)

    def test_communication_unsecured(self):
        c = m.ConvoyMission("M5", True, True, True, False)
        self.assertIn("communication-unsecured", m.check_convoy(c).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.HumanitarianError):
            m.ConvoyMission("  ", True, True, True, True)


class TestHumanitarianDistribution(unittest.TestCase):
    def test_all_healthy(self):
        d = m.AidDistribution("D1", True, True, True, True)
        self.assertTrue(m.check_distribution(d).safe)

    def test_access_uncontrolled(self):
        d = m.AidDistribution("D2", False, True, True, True)
        self.assertFalse(m.check_distribution(d).safe)

    def test_identity_unverified(self):
        d = m.AidDistribution("D3", True, False, True, True)
        self.assertIn("beneficiary-identity-unverified", m.check_distribution(d).reasons)

    def test_diversion_possible(self):
        d = m.AidDistribution("D4", True, True, False, True)
        self.assertIn("aid-diversion-possible", m.check_distribution(d).reasons)

    def test_not_audited(self):
        d = m.AidDistribution("D5", True, True, True, False)
        self.assertIn("distribution-not-audited", m.check_distribution(d).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.HumanitarianError):
            m.AidDistribution("", True, True, True, True)


class TestHumanitarianOperation(unittest.TestCase):
    def _op(self):
        c = m.ConvoyMission("M", True, True, True, True)
        d = m.AidDistribution("D", True, True, True, True)
        return m.HumanitarianOperation("O1", c, d, True, True)

    def test_healthy_score_low(self):
        op = self._op()
        score = m.score_humanitarian_risk(op, m.check_convoy(op.convoy),
                                          m.check_distribution(op.distribution))
        self.assertEqual(score.score, 0.0)
        self.assertEqual(score.level, "low")

    def test_attack_penalty(self):
        op = self._op()
        score = m.score_humanitarian_risk(op, m.check_convoy(op.convoy),
                                          m.check_distribution(op.distribution),
                                          attack=True)
        self.assertEqual(score.score, 30.0)
        self.assertIn("operation-attack", score.factors)

    def test_personnel_unprotected(self):
        c = m.ConvoyMission("M", True, True, True, True)
        d = m.AidDistribution("D", True, True, True, True)
        op = m.HumanitarianOperation("O", c, d, False, True)
        score = m.score_humanitarian_risk(op, m.check_convoy(c),
                                          m.check_distribution(d))
        self.assertEqual(score.score, 15.0)

    def test_neutrality_lost(self):
        c = m.ConvoyMission("M", True, True, True, True)
        d = m.AidDistribution("D", True, True, True, True)
        op = m.HumanitarianOperation("O", c, d, True, False)
        score = m.score_humanitarian_risk(op, m.check_convoy(c),
                                          m.check_distribution(d))
        self.assertEqual(score.score, 10.0)

    def test_capped_at_100(self):
        c = m.ConvoyMission("M", False, False, False, False)
        d = m.AidDistribution("D", False, False, False, False)
        op = m.HumanitarianOperation("O", c, d, False, False)
        score = m.score_humanitarian_risk(op, m.check_convoy(c),
                                          m.check_distribution(d), attack=True)
        self.assertEqual(score.score, 100.0)
        self.assertEqual(score.level, "critical")

    def test_empty_operation_id(self):
        c = m.ConvoyMission("M", True, True, True, True)
        d = m.AidDistribution("D", True, True, True, True)
        with self.assertRaises(m.HumanitarianError):
            m.HumanitarianOperation("  ", c, d, True, True)


if __name__ == "__main__":
    unittest.main()
