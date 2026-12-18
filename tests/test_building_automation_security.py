"""Tests for S152 building automation / BAS security."""

import unittest

from capri_runtime.building_automation_security import (
    BASController,
    BASSecurityError,
    BuildingDevice,
    check_device_auth,
    check_protocol_posture,
    check_segmentation,
    score_bas_risk,
)


class TestDevice(unittest.TestCase):
    def test_create(self):
        d = BuildingDevice("d1", object_type="hvac")
        self.assertEqual(d.device_id, "d1")

    def test_requires_id(self):
        with self.assertRaises(BASSecurityError):
            BuildingDevice("")

    def test_invalid_type(self):
        with self.assertRaises(BASSecurityError):
            BuildingDevice("d1", object_type="elevator")

    def test_invalid_criticality(self):
        with self.assertRaises(BASSecurityError):
            BuildingDevice("d1", criticality="extreme")


class TestDeviceAuth(unittest.TestCase):
    def test_controller_no_auth(self):
        v = check_device_auth(BuildingDevice("d1"),
                              BASController("c1", requires_auth=False))
        self.assertTrue(v.authenticated)

    def test_missing_challenge(self):
        v = check_device_auth(BuildingDevice("d1"),
                              BASController("c1", requires_auth=True))
        self.assertFalse(v.authenticated)
        self.assertEqual(v.reason, "missing-challenge")

    def test_challenge(self):
        v = check_device_auth(BuildingDevice("d1"),
                              BASController("c1", requires_auth=True),
                              challenge="nonce")
        self.assertTrue(v.authenticated)
        self.assertEqual(v.reason, "challenge-response-verified")


class TestSegmentation(unittest.TestCase):
    def test_segmented(self):
        v = check_segmentation({"sensors": 10, "actuators": 10})
        self.assertTrue(v.segmented)

    def test_overloaded_vlan(self):
        v = check_segmentation({"sensors": 100})
        self.assertIn("vlan-sensors-overloaded", v.reasons)

    def test_mixed_device_vlan(self):
        v = check_segmentation({"sensor-actuator": 10})
        self.assertIn("mixed-device-vlan", v.reasons)

    def test_single_vlan(self):
        v = check_segmentation({"all-devices": 10})
        self.assertIn("single-vlan-no-segmentation", v.reasons)


class TestProtocol(unittest.TestCase):
    def test_safe(self):
        v = check_protocol_posture(bacnet_port=4780, broadcast_limit=10)
        self.assertTrue(v.safe)

    def test_nonstandard_port(self):
        v = check_protocol_posture(bacnet_port=8080)
        self.assertIn("nonstandard-bacnet-port", v.reasons)

    def test_broadcast_risk(self):
        v = check_protocol_posture(broadcast_limit=50)
        self.assertIn("broadcast-storm-risk", v.reasons)


class TestRisk(unittest.TestCase):
    def test_clean(self):
        d = BuildingDevice("d1", object_type="sensor", criticality="low")
        c = BASController("c1", requires_auth=True,
                          firmware_version="2.0", last_update_days=1.0)
        auth = check_device_auth(d, c, challenge="n")
        seg = check_segmentation({"sensors": 10, "actuators": 10})
        proto = check_protocol_posture()
        r = score_bas_risk(d, c, auth, seg, proto)
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_high_criticality_unauth(self):
        d = BuildingDevice("d1", object_type="hvac", criticality="high")
        c = BASController("c1", requires_auth=True)
        auth = check_device_auth(d, c)
        seg = check_segmentation({"sensors": 10})
        proto = check_protocol_posture()
        r = score_bas_risk(d, c, auth, seg, proto)
        self.assertIn("high-criticality-unauth", r.factors)

    def test_stale_controller(self):
        d = BuildingDevice("d1")
        c = BASController("c1", requires_auth=False,
                          last_update_days=300.0)
        auth = check_device_auth(d, c)
        seg = check_segmentation({"sensors": 10})
        proto = check_protocol_posture()
        r = score_bas_risk(d, c, auth, seg, proto)
        self.assertIn("controller-stale-firmware", r.factors)

    def test_segmentation_and_protocol(self):
        d = BuildingDevice("d1")
        c = BASController("c1", requires_auth=False)
        auth = check_device_auth(d, c)
        seg = check_segmentation({"sensors": 200})
        proto = check_protocol_posture(bacnet_port=8080)
        r = score_bas_risk(d, c, auth, seg, proto)
        self.assertIn("vlan-sensors-overloaded", r.factors)
        self.assertIn("nonstandard-bacnet-port", r.factors)

    def test_critical(self):
        d = BuildingDevice("d1", object_type="hvac", criticality="high")
        c = BASController("c1", requires_auth=True, last_update_days=300.0)
        auth = check_device_auth(d, c)
        seg = check_segmentation({"mixed": 10})
        proto = check_protocol_posture(bacnet_port=8080,
                                       broadcast_limit=50)
        r = score_bas_risk(d, c, auth, seg, proto)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
