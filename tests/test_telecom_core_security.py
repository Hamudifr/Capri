"""Tests for S153 5G core / NFV security."""

import unittest

from capri_runtime.telecom_core_security import (
    CoreFunction,
    CoreSecurityError,
    NFVPlacement,
    NetworkSlice,
    SubscriptionManager,
    check_interface,
    check_nfv,
    check_slice,
    check_subscription,
    score_core_risk,
)


class TestCoreFunction(unittest.TestCase):
    def test_create(self):
        f = CoreFunction("amf1", function_type="amf", version="2.0")
        self.assertEqual(f.name, "amf1")

    def test_invalid_type(self):
        with self.assertRaises(CoreSecurityError):
            CoreFunction("x", function_type="mlf")


class TestSlice(unittest.TestCase):
    def test_create(self):
        s = NetworkSlice("slice-1", isolation="full")
        self.assertEqual(s.slice_id, "slice-1")

    def test_invalid_isolation(self):
        with self.assertRaises(CoreSecurityError):
            NetworkSlice("s1", isolation="total")

    def test_safe(self):
        v = check_slice(NetworkSlice("s1", isolation="full",
                                     dedicated_upf=True))
        self.assertTrue(v.safe)

    def test_no_isolation(self):
        v = check_slice(NetworkSlice("s1", isolation="none"))
        self.assertIn("no-slice-isolation", v.reasons)

    def test_full_without_upf(self):
        v = check_slice(NetworkSlice("s1", isolation="full"))
        self.assertIn("full-isolation-no-dedicated-upf", v.reasons)


class TestNFV(unittest.TestCase):
    def test_safe(self):
        v = check_nfv(NFVPlacement("smf1", managed=True,
                                   resource_isolated=True))
        self.assertTrue(v.safe)

    def test_unmanaged(self):
        v = check_nfv(NFVPlacement("smf1", managed=False))
        self.assertIn("function-unmanaged", v.reasons)

    def test_not_isolated(self):
        v = check_nfv(NFVPlacement("smf1", managed=True))
        self.assertIn("resources-not-isolated", v.reasons)


class TestSubscription(unittest.TestCase):
    def test_safe(self):
        m = SubscriptionManager("sm1", suppi_protected=True,
                                data_encrypted=True,
                                profiles_segmented=True)
        v = check_subscription(m)
        self.assertTrue(v.safe)

    def test_unprotected(self):
        v = check_subscription(SubscriptionManager("sm1"))
        self.assertIn("suppi-unprotected", v.reasons)
        self.assertIn("subscription-data-unencrypted", v.reasons)


class TestInterface(unittest.TestCase):
    def test_safe(self):
        v = check_interface("n2", encrypted=True, authenticated=True)
        self.assertTrue(v.protected)

    def test_unencrypted(self):
        v = check_interface("n2", authenticated=True)
        self.assertIn("n2-not-encrypted", v.reasons)

    def test_unauth(self):
        v = check_interface("n11", encrypted=True)
        self.assertIn("n11-not-authenticated", v.reasons)


class TestRisk(unittest.TestCase):
    def test_clean(self):
        f = CoreFunction("amf1", function_type="amf", auth_required=True)
        s = NetworkSlice("s1", isolation="full", dedicated_upf=True)
        nfv = check_nfv(NFVPlacement("smf1", managed=True,
                                     resource_isolated=True))
        sub = check_subscription(SubscriptionManager("sm1",
                                                     suppi_protected=True,
                                                     data_encrypted=True,
                                                     profiles_segmented=True))
        iface = check_interface("n2", encrypted=True, authenticated=True)
        r = score_core_risk(f, s, nfv, sub, iface)
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_function_no_auth(self):
        f = CoreFunction("amf1", auth_required=False)
        s = NetworkSlice("s1", isolation="full", dedicated_upf=True)
        nfv = check_nfv(NFVPlacement("smf1", managed=True,
                                     resource_isolated=True))
        sub = check_subscription(SubscriptionManager("sm1",
                                                     suppi_protected=True,
                                                     data_encrypted=True,
                                                     profiles_segmented=True))
        iface = check_interface("n2", encrypted=True, authenticated=True)
        r = score_core_risk(f, s, nfv, sub, iface)
        self.assertIn("function-no-auth", r.factors)

    def test_unisolated_slice(self):
        f = CoreFunction("amf1")
        s = NetworkSlice("s1", isolation="none")
        nfv = check_nfv(NFVPlacement("smf1", managed=True,
                                     resource_isolated=True))
        sub = check_subscription(SubscriptionManager("sm1",
                                                     suppi_protected=True,
                                                     data_encrypted=True,
                                                     profiles_segmented=True))
        iface = check_interface("n2", encrypted=True, authenticated=True)
        r = score_core_risk(f, s, nfv, sub, iface)
        self.assertIn("slice-unisolated", r.factors)

    def test_subscription_and_interface(self):
        f = CoreFunction("amf1")
        s = NetworkSlice("s1", isolation="full", dedicated_upf=True)
        nfv = check_nfv(NFVPlacement("smf1", managed=True,
                                     resource_isolated=True))
        sub = check_subscription(SubscriptionManager("sm1"))
        iface = check_interface("n2")
        r = score_core_risk(f, s, nfv, sub, iface)
        self.assertIn("suppi-unprotected", r.factors)
        self.assertIn("n2-not-encrypted", r.factors)

    def test_critical(self):
        f = CoreFunction("amf1", auth_required=False)
        s = NetworkSlice("s1", isolation="none")
        nfv = check_nfv(NFVPlacement("smf1", managed=False,
                                     resource_isolated=False))
        sub = check_subscription(SubscriptionManager("sm1"))
        iface = check_interface("n2")
        r = score_core_risk(f, s, nfv, sub, iface)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
