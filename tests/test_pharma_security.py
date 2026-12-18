import unittest

import capri_runtime.pharma_security as m


class TestPharmaSite(unittest.TestCase):
    def test_all_healthy(self):
        s = m.ManufacturingSite("S1", True, True, True, True)
        self.assertTrue(m.check_site(s).safe)

    def test_access_uncontrolled(self):
        s = m.ManufacturingSite("S2", False, True, True, True)
        v = m.check_site(s)
        self.assertFalse(v.safe)
        self.assertIn("site-access-uncontrolled", v.reasons)

    def test_batch_unverified(self):
        s = m.ManufacturingSite("S3", True, False, True, True)
        self.assertIn("batch-integrity-unverified", m.check_site(s).reasons)

    def test_quality_inactive(self):
        s = m.ManufacturingSite("S4", True, True, False, True)
        self.assertIn("quality-systems-inactive", m.check_site(s).reasons)

    def test_not_audited(self):
        s = m.ManufacturingSite("S5", True, True, True, False)
        self.assertIn("site-not-audited", m.check_site(s).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.PharmaError):
            m.ManufacturingSite("  ", True, True, True, True)


class TestPharmaShipment(unittest.TestCase):
    def test_all_healthy(self):
        c = m.ColdChainShipment("C1", True, True, True, True)
        self.assertTrue(m.check_shipment(c).safe)

    def test_temperature_breach(self):
        c = m.ColdChainShipment("C2", False, True, True, True)
        self.assertFalse(m.check_shipment(c).safe)

    def test_integrity_unverified(self):
        c = m.ColdChainShipment("C3", True, False, True, True)
        self.assertIn("shipment-integrity-unverified", m.check_shipment(c).reasons)

    def test_tamper_not_evident(self):
        c = m.ColdChainShipment("C4", True, True, False, True)
        self.assertIn("shipment-tamper-not-evident", m.check_shipment(c).reasons)

    def test_custody_unaudited(self):
        c = m.ColdChainShipment("C5", True, True, True, False)
        self.assertIn("shipment-custody-unaudited", m.check_shipment(c).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.PharmaError):
            m.ColdChainShipment("", True, True, True, True)


class TestPharmaOperation(unittest.TestCase):
    def _op(self):
        s = m.ManufacturingSite("S", True, True, True, True)
        c = m.ColdChainShipment("C", True, True, True, True)
        return m.PharmaOperation("O1", s, c, True, True)

    def test_healthy_score_low(self):
        op = self._op()
        score = m.score_pharma_risk(op, m.check_site(op.site),
                                    m.check_shipment(op.shipment))
        self.assertEqual(score.score, 0.0)
        self.assertEqual(score.level, "low")

    def test_diversion_penalty(self):
        op = self._op()
        score = m.score_pharma_risk(op, m.check_site(op.site),
                                    m.check_shipment(op.shipment), diversion=True)
        self.assertEqual(score.score, 30.0)
        self.assertIn("drug-diversion", score.factors)

    def test_distribution_unsecured(self):
        s = m.ManufacturingSite("S", True, True, True, True)
        c = m.ColdChainShipment("C", True, True, True, True)
        op = m.PharmaOperation("O", s, c, False, True)
        score = m.score_pharma_risk(op, m.check_site(s), m.check_shipment(c))
        self.assertEqual(score.score, 15.0)

    def test_provenance_untracked(self):
        s = m.ManufacturingSite("S", True, True, True, True)
        c = m.ColdChainShipment("C", True, True, True, True)
        op = m.PharmaOperation("O", s, c, True, False)
        score = m.score_pharma_risk(op, m.check_site(s), m.check_shipment(c))
        self.assertEqual(score.score, 10.0)

    def test_capped_at_100(self):
        s = m.ManufacturingSite("S", False, False, False, False)
        c = m.ColdChainShipment("C", False, False, False, False)
        op = m.PharmaOperation("O", s, c, False, False)
        score = m.score_pharma_risk(op, m.check_site(s),
                                    m.check_shipment(c), diversion=True)
        self.assertEqual(score.score, 100.0)
        self.assertEqual(score.level, "critical")

    def test_empty_operation_id(self):
        s = m.ManufacturingSite("S", True, True, True, True)
        c = m.ColdChainShipment("C", True, True, True, True)
        with self.assertRaises(m.PharmaError):
            m.PharmaOperation("  ", s, c, True, True)


if __name__ == "__main__":
    unittest.main()
