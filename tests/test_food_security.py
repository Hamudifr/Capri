import unittest

import capri_runtime.food_security as m


class TestFoodProduction(unittest.TestCase):
    def test_all_healthy(self):
        p = m.ProductionLine("P1", True, True, True, True)
        self.assertTrue(m.check_production(p).safe)

    def test_access_uncontrolled(self):
        p = m.ProductionLine("P2", False, True, True, True)
        v = m.check_production(p)
        self.assertFalse(v.safe)
        self.assertIn("production-access-uncontrolled", v.reasons)

    def test_contamination_possible(self):
        p = m.ProductionLine("P3", True, False, True, True)
        self.assertIn("contamination-possible", m.check_production(p).reasons)

    def test_sanitation_unverified(self):
        p = m.ProductionLine("P4", True, True, False, True)
        self.assertIn("sanitation-unverified", m.check_production(p).reasons)

    def test_not_audited(self):
        p = m.ProductionLine("P5", True, True, True, False)
        self.assertIn("production-not-audited", m.check_production(p).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.FoodError):
            m.ProductionLine("  ", True, True, True, True)


class TestFoodStorage(unittest.TestCase):
    def test_all_healthy(self):
        s = m.StorageFacility("S1", True, True, True, True)
        self.assertTrue(m.check_storage(s).safe)

    def test_access_uncontrolled(self):
        s = m.StorageFacility("S2", False, True, True, True)
        self.assertFalse(m.check_storage(s).safe)

    def test_temperature_uncontrolled(self):
        s = m.StorageFacility("S3", True, False, True, True)
        self.assertIn("temperature-uncontrolled", m.check_storage(s).reasons)

    def test_integrity_unverified(self):
        s = m.StorageFacility("S4", True, True, False, True)
        self.assertIn("storage-integrity-unverified", m.check_storage(s).reasons)

    def test_tamper_not_evident(self):
        s = m.StorageFacility("S5", True, True, True, False)
        self.assertIn("storage-tamper-not-evident", m.check_storage(s).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.FoodError):
            m.StorageFacility("", True, True, True, True)


class TestFoodOperation(unittest.TestCase):
    def _op(self):
        p = m.ProductionLine("P", True, True, True, True)
        s = m.StorageFacility("S", True, True, True, True)
        return m.FoodOperation("O1", p, s, True, True)

    def test_healthy_score_low(self):
        op = self._op()
        score = m.score_food_risk(op, m.check_production(op.production),
                                  m.check_storage(op.storage))
        self.assertEqual(score.score, 0.0)
        self.assertEqual(score.level, "low")

    def test_adulteration_penalty(self):
        op = self._op()
        score = m.score_food_risk(op, m.check_production(op.production),
                                  m.check_storage(op.storage), adulteration=True)
        self.assertEqual(score.score, 30.0)
        self.assertIn("food-adulteration", score.factors)

    def test_distribution_unsecured(self):
        p = m.ProductionLine("P", True, True, True, True)
        s = m.StorageFacility("S", True, True, True, True)
        op = m.FoodOperation("O", p, s, False, True)
        score = m.score_food_risk(op, m.check_production(p), m.check_storage(s))
        self.assertEqual(score.score, 15.0)

    def test_provenance_untracked(self):
        p = m.ProductionLine("P", True, True, True, True)
        s = m.StorageFacility("S", True, True, True, True)
        op = m.FoodOperation("O", p, s, True, False)
        score = m.score_food_risk(op, m.check_production(p), m.check_storage(s))
        self.assertEqual(score.score, 10.0)

    def test_capped_at_100(self):
        p = m.ProductionLine("P", False, False, False, False)
        s = m.StorageFacility("S", False, False, False, False)
        op = m.FoodOperation("O", p, s, False, False)
        score = m.score_food_risk(op, m.check_production(p),
                                  m.check_storage(s), adulteration=True)
        self.assertEqual(score.score, 100.0)
        self.assertEqual(score.level, "critical")

    def test_empty_operation_id(self):
        p = m.ProductionLine("P", True, True, True, True)
        s = m.StorageFacility("S", True, True, True, True)
        with self.assertRaises(m.FoodError):
            m.FoodOperation("  ", p, s, True, True)


if __name__ == "__main__":
    unittest.main()
