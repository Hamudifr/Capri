import unittest

import capri_runtime.carrier_security as m


class TestCarrierBackbone(unittest.TestCase):
    def test_all_healthy(self):
        b = m.FiberBackbone("B1", True, True, True, True)
        self.assertTrue(m.check_backbone(b).safe)

    def test_integrity_unchecked(self):
        b = m.FiberBackbone("B2", False, True, True, True)
        v = m.check_backbone(b)
        self.assertFalse(v.safe)
        self.assertIn("backbone-integrity-unchecked", v.reasons)

    def test_access_uncontrolled(self):
        b = m.FiberBackbone("B3", True, False, True, True)
        self.assertIn("backbone-access-uncontrolled", m.check_backbone(b).reasons)

    def test_tap_undetected(self):
        b = m.FiberBackbone("B4", True, True, False, True)
        self.assertIn("backbone-tap-undetected", m.check_backbone(b).reasons)

    def test_unencrypted(self):
        b = m.FiberBackbone("B5", True, True, True, False)
        self.assertIn("backbone-unencrypted", m.check_backbone(b).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.CarrierError):
            m.FiberBackbone("  ", True, True, True, True)


class TestCarrierCable(unittest.TestCase):
    def test_all_healthy(self):
        c = m.UnderseaCable("U1", True, True, True, True)
        self.assertTrue(m.check_cable(c).safe)

    def test_landfall_uncontrolled(self):
        c = m.UnderseaCable("U2", False, True, True, True)
        self.assertFalse(m.check_cable(c).safe)

    def test_cable_integrity_unchecked(self):
        c = m.UnderseaCable("U3", True, False, True, True)
        self.assertIn("cable-integrity-unchecked", m.check_cable(c).reasons)

    def test_landing_station_unsecured(self):
        c = m.UnderseaCable("U4", True, True, False, True)
        self.assertIn("landing-station-unsecured", m.check_cable(c).reasons)

    def test_monitoring_inactive(self):
        c = m.UnderseaCable("U5", True, True, True, False)
        self.assertIn("cable-monitoring-inactive", m.check_cable(c).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.CarrierError):
            m.UnderseaCable("", True, True, True, True)


class TestCarrierOperation(unittest.TestCase):
    def _op(self, **kw):
        b = m.FiberBackbone("B", True, True, True, True)
        c = m.UnderseaCable("U", True, True, True, True)
        return m.CarrierOperation("O1", b, c, True, True)

    def test_healthy_score_low(self):
        op = self._op()
        score = m.score_carrier_risk(op, m.check_backbone(op.backbone),
                                     m.check_cable(op.cable))
        self.assertEqual(score.score, 0.0)
        self.assertEqual(score.level, "low")

    def test_interception_penalty(self):
        op = self._op()
        score = m.score_carrier_risk(op, m.check_backbone(op.backbone),
                                     m.check_cable(op.cable), interception=True)
        self.assertEqual(score.score, 30.0)
        self.assertIn("traffic-interception", score.factors)

    def test_network_ops_unsecured(self):
        b = m.FiberBackbone("B", True, True, True, True)
        c = m.UnderseaCable("U", True, True, True, True)
        op = m.CarrierOperation("O", b, c, False, True)
        score = m.score_carrier_risk(op, m.check_backbone(b), m.check_cable(c))
        self.assertEqual(score.score, 15.0)

    def test_compliance_unaudited(self):
        b = m.FiberBackbone("B", True, True, True, True)
        c = m.UnderseaCable("U", True, True, True, True)
        op = m.CarrierOperation("O", b, c, True, False)
        score = m.score_carrier_risk(op, m.check_backbone(b), m.check_cable(c))
        self.assertEqual(score.score, 10.0)

    def test_capped_at_100(self):
        b = m.FiberBackbone("B", False, False, False, False)
        c = m.UnderseaCable("U", False, False, False, False)
        op = m.CarrierOperation("O", b, c, False, False)
        score = m.score_carrier_risk(op, m.check_backbone(b),
                                     m.check_cable(c), interception=True)
        self.assertEqual(score.score, 100.0)
        self.assertEqual(score.level, "critical")

    def test_empty_operation_id(self):
        b = m.FiberBackbone("B", True, True, True, True)
        c = m.UnderseaCable("U", True, True, True, True)
        with self.assertRaises(m.CarrierError):
            m.CarrierOperation("  ", b, c, True, True)


if __name__ == "__main__":
    unittest.main()
