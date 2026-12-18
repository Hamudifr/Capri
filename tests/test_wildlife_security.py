import unittest

import capri_runtime.wildlife_security as m


class TestWildlifePatrol(unittest.TestCase):
    def test_all_healthy(self):
        p = m.PatrolAssignment("A1", True, True, True, True)
        self.assertTrue(m.check_patrol(p).safe)

    def test_patrol_inactive(self):
        p = m.PatrolAssignment("A2", False, True, True, True)
        v = m.check_patrol(p)
        self.assertFalse(v.safe)
        self.assertIn("patrol-inactive", v.reasons)

    def test_coverage_unverified(self):
        p = m.PatrolAssignment("A3", True, False, True, True)
        self.assertIn("area-coverage-unverified", m.check_patrol(p).reasons)

    def test_detection_inactive(self):
        p = m.PatrolAssignment("A4", True, True, False, True)
        self.assertIn("detection-inactive", m.check_patrol(p).reasons)

    def test_reporting_unsecured(self):
        p = m.PatrolAssignment("A5", True, True, True, False)
        self.assertIn("reporting-unsecured", m.check_patrol(p).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.WildlifeError):
            m.PatrolAssignment("  ", True, True, True, True)


class TestWildlifeInventory(unittest.TestCase):
    def test_all_healthy(self):
        i = m.ResourceInventory("I1", True, True, True, True)
        self.assertTrue(m.check_inventory(i).safe)

    def test_stock_unaccounted(self):
        i = m.ResourceInventory("I2", False, True, True, True)
        self.assertFalse(m.check_inventory(i).safe)

    def test_harvest_unreported(self):
        i = m.ResourceInventory("I3", True, False, True, True)
        self.assertIn("harvest-unreported", m.check_inventory(i).reasons)

    def test_trade_uncontrolled(self):
        i = m.ResourceInventory("I4", True, True, False, True)
        self.assertIn("trade-transit-uncontrolled", m.check_inventory(i).reasons)

    def test_not_audited(self):
        i = m.ResourceInventory("I5", True, True, True, False)
        self.assertIn("inventory-not-audited", m.check_inventory(i).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.WildlifeError):
            m.ResourceInventory("", True, True, True, True)


class TestWildlifeOperation(unittest.TestCase):
    def _op(self):
        p = m.PatrolAssignment("A", True, True, True, True)
        i = m.ResourceInventory("I", True, True, True, True)
        return m.WildlifeOperation("O1", p, i, True, True)

    def test_healthy_score_low(self):
        op = self._op()
        score = m.score_wildlife_risk(op, m.check_patrol(op.patrol),
                                      m.check_inventory(op.inventory))
        self.assertEqual(score.score, 0.0)
        self.assertEqual(score.level, "low")

    def test_trafficking_penalty(self):
        op = self._op()
        score = m.score_wildlife_risk(op, m.check_patrol(op.patrol),
                                      m.check_inventory(op.inventory),
                                      trafficking=True)
        self.assertEqual(score.score, 30.0)
        self.assertIn("illegal-trafficking", score.factors)

    def test_enforcement_inactive(self):
        p = m.PatrolAssignment("A", True, True, True, True)
        i = m.ResourceInventory("I", True, True, True, True)
        op = m.WildlifeOperation("O", p, i, False, True)
        score = m.score_wildlife_risk(op, m.check_patrol(p), m.check_inventory(i))
        self.assertEqual(score.score, 15.0)

    def test_community_inactive(self):
        p = m.PatrolAssignment("A", True, True, True, True)
        i = m.ResourceInventory("I", True, True, True, True)
        op = m.WildlifeOperation("O", p, i, True, False)
        score = m.score_wildlife_risk(op, m.check_patrol(p), m.check_inventory(i))
        self.assertEqual(score.score, 10.0)

    def test_capped_at_100(self):
        p = m.PatrolAssignment("A", False, False, False, False)
        i = m.ResourceInventory("I", False, False, False, False)
        op = m.WildlifeOperation("O", p, i, False, False)
        score = m.score_wildlife_risk(op, m.check_patrol(p),
                                      m.check_inventory(i), trafficking=True)
        self.assertEqual(score.score, 100.0)
        self.assertEqual(score.level, "critical")

    def test_empty_operation_id(self):
        p = m.PatrolAssignment("A", True, True, True, True)
        i = m.ResourceInventory("I", True, True, True, True)
        with self.assertRaises(m.WildlifeError):
            m.WildlifeOperation("  ", p, i, True, True)


if __name__ == "__main__":
    unittest.main()
