import unittest

import capri_runtime.marine_security as m


class TestMarineCatch(unittest.TestCase):
    def test_all_healthy(self):
        c = m.CatchRecord("C1", True, True, True, True)
        self.assertTrue(m.check_catch(c).safe)

    def test_catch_unaccounted(self):
        c = m.CatchRecord("C2", False, True, True, True)
        v = m.check_catch(c)
        self.assertFalse(v.safe)
        self.assertIn("catch-unaccounted", v.reasons)

    def test_quota_noncompliant(self):
        c = m.CatchRecord("C3", True, False, True, True)
        self.assertIn("quota-noncompliant", m.check_catch(c).reasons)

    def test_reporting_unverified(self):
        c = m.CatchRecord("C4", True, True, False, True)
        self.assertIn("reporting-unverified", m.check_catch(c).reasons)

    def test_not_audited(self):
        c = m.CatchRecord("C5", True, True, True, False)
        self.assertIn("catch-not-audited", m.check_catch(c).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.MarineError):
            m.CatchRecord("  ", True, True, True, True)


class TestMarineVessel(unittest.TestCase):
    def test_all_healthy(self):
        v = m.MarineVessel("V1", True, True, True, True)
        self.assertTrue(m.check_vessel(v).safe)

    def test_tracking_inactive(self):
        v = m.MarineVessel("V2", False, True, True, True)
        self.assertFalse(m.check_vessel(v).safe)

    def test_identification_unverified(self):
        v = m.MarineVessel("V3", True, False, True, True)
        self.assertIn("vessel-identification-unverified", m.check_vessel(v).reasons)

    def test_activity_unmonitored(self):
        v = m.MarineVessel("V4", True, True, False, True)
        self.assertIn("vessel-activity-unmonitored", m.check_vessel(v).reasons)

    def test_area_violation(self):
        v = m.MarineVessel("V5", True, True, True, False)
        self.assertIn("area-restrictions-violated", m.check_vessel(v).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.MarineError):
            m.MarineVessel("", True, True, True, True)


class TestMarineOperation(unittest.TestCase):
    def _op(self):
        c = m.CatchRecord("C", True, True, True, True)
        v = m.MarineVessel("V", True, True, True, True)
        return m.MarineOperation("O1", c, v, True, True)

    def test_healthy_score_low(self):
        op = self._op()
        score = m.score_marine_risk(op, m.check_catch(op.catch),
                                    m.check_vessel(op.vessel))
        self.assertEqual(score.score, 0.0)
        self.assertEqual(score.level, "low")

    def test_poaching_penalty(self):
        op = self._op()
        score = m.score_marine_risk(op, m.check_catch(op.catch),
                                    m.check_vessel(op.vessel), poaching=True)
        self.assertEqual(score.score, 30.0)
        self.assertIn("illegal-poaching", score.factors)

    def test_protected_area_unsecured(self):
        c = m.CatchRecord("C", True, True, True, True)
        v = m.MarineVessel("V", True, True, True, True)
        op = m.MarineOperation("O", c, v, False, True)
        score = m.score_marine_risk(op, m.check_catch(c), m.check_vessel(v))
        self.assertEqual(score.score, 15.0)

    def test_pollution_inactive(self):
        c = m.CatchRecord("C", True, True, True, True)
        v = m.MarineVessel("V", True, True, True, True)
        op = m.MarineOperation("O", c, v, True, False)
        score = m.score_marine_risk(op, m.check_catch(c), m.check_vessel(v))
        self.assertEqual(score.score, 10.0)

    def test_capped_at_100(self):
        c = m.CatchRecord("C", False, False, False, False)
        v = m.MarineVessel("V", False, False, False, False)
        op = m.MarineOperation("O", c, v, False, False)
        score = m.score_marine_risk(op, m.check_catch(c),
                                    m.check_vessel(v), poaching=True)
        self.assertEqual(score.score, 100.0)
        self.assertEqual(score.level, "critical")

    def test_empty_operation_id(self):
        c = m.CatchRecord("C", True, True, True, True)
        v = m.MarineVessel("V", True, True, True, True)
        with self.assertRaises(m.MarineError):
            m.MarineOperation("  ", c, v, True, True)


if __name__ == "__main__":
    unittest.main()
