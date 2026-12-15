"""Tests for S187 industrial-control (ICS/SCADA/PLC) security."""

import unittest

from capri_runtime.ics_security import (
    ICSController,
    ICSError,
    ICSNetwork,
    ICSOperation,
    check_controller,
    check_network,
    score_ics_risk,
)


class TestModel(unittest.TestCase):
    def test_controller(self):
        c = ICSController("c1", True, True, True, True)
        self.assertEqual(c.controller_id, "c1")

    def test_controller_requires_id(self):
        with self.assertRaises(ICSError):
            ICSController("", True, True, True, True)

    def test_network(self):
        n = ICSNetwork("n1", True, True, True, True)
        self.assertEqual(n.network_id, "n1")

    def test_operation(self):
        c = ICSController("c1", True, True, True, True)
        n = ICSNetwork("n1", True, True, True, True)
        o = ICSOperation("o1", c, n, True, True)
        self.assertEqual(o.operation_id, "o1")


class TestController(unittest.TestCase):
    def test_safe(self):
        v = check_controller(ICSController("c1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_firmware_unverified(self):
        v = check_controller(ICSController("c1", False, True, True, True))
        self.assertIn("controller-firmware-unverified", v.reasons)

    def test_authentication_disabled(self):
        v = check_controller(ICSController("c1", True, False, True, True))
        self.assertIn("controller-authentication-disabled", v.reasons)

    def test_unpatched(self):
        v = check_controller(ICSController("c1", True, True, False, True))
        self.assertIn("controller-unpatched", v.reasons)

    def test_default_credentials(self):
        v = check_controller(ICSController("c1", True, True, True, False))
        self.assertIn("default-credentials-active", v.reasons)


class TestNetwork(unittest.TestCase):
    def test_safe(self):
        v = check_network(ICSNetwork("n1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_it_unsegmented(self):
        v = check_network(ICSNetwork("n1", False, True, True, True))
        self.assertIn("ics-it-unsegmented", v.reasons)

    def test_protocol_unwhitelisted(self):
        v = check_network(ICSNetwork("n1", True, False, True, True))
        self.assertIn("protocol-unwhitelisted", v.reasons)

    def test_intrusion_undetected(self):
        v = check_network(ICSNetwork("n1", True, True, False, True))
        self.assertIn("intrusion-undetected", v.reasons)

    def test_remote_access_uncontrolled(self):
        v = check_network(ICSNetwork("n1", True, True, True, False))
        self.assertIn("remote-access-uncontrolled", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        c = ICSController("c1", True, True, True, True)
        n = ICSNetwork("n1", True, True, True, True)
        op = ICSOperation("o1", c, n, True, True)
        return score_ics_risk(op, check_controller(c), check_network(n))

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_compromise(self):
        c = ICSController("c1", True, True, True, True)
        n = ICSNetwork("n1", True, True, True, True)
        op = ICSOperation("o1", c, n, True, True)
        r = score_ics_risk(op, check_controller(c), check_network(n), True)
        self.assertIn("controller-compromise", r.factors)

    def test_bad_controller_network(self):
        c = ICSController("c1", False, False, False, False)
        n = ICSNetwork("n1", False, False, False, False)
        op = ICSOperation("o1", c, n, False, False)
        r = score_ics_risk(op, check_controller(c), check_network(n))
        self.assertIn("controller-firmware-unverified", r.factors)
        self.assertIn("ics-it-unsegmented", r.factors)
        self.assertIn("safety-interlock-unverified", r.factors)
        self.assertIn("change-management-unaudited", r.factors)

    def test_critical(self):
        c = ICSController("c1", False, False, False, False)
        n = ICSNetwork("n1", False, False, False, False)
        op = ICSOperation("o1", c, n, False, False)
        r = score_ics_risk(op, check_controller(c), check_network(n),
                           True)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
