"""Tests for S188 aerospace/launch-operations security."""

import unittest

from capri_runtime.aerospace_security import (
    AerospaceError,
    AerospaceOperation,
    LaunchVehicle,
    SpaceLink,
    check_space_link,
    check_vehicle,
    score_aerospace_risk,
)


class TestModel(unittest.TestCase):
    def test_vehicle(self):
        v = LaunchVehicle("v1", True, True, True, True)
        self.assertEqual(v.vehicle_id, "v1")

    def test_vehicle_requires_id(self):
        with self.assertRaises(AerospaceError):
            LaunchVehicle("", True, True, True, True)

    def test_link(self):
        l = SpaceLink("l1", True, True, True, True)
        self.assertEqual(l.link_id, "l1")

    def test_operation(self):
        v = LaunchVehicle("v1", True, True, True, True)
        l = SpaceLink("l1", True, True, True, True)
        o = AerospaceOperation("o1", v, l, True, True)
        self.assertEqual(o.operation_id, "o1")


class TestVehicle(unittest.TestCase):
    def test_safe(self):
        v = check_vehicle(LaunchVehicle("v1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_command_unauthenticated(self):
        v = check_vehicle(LaunchVehicle("v1", False, True, True, True))
        self.assertIn("vehicle-command-unauthenticated", v.reasons)

    def test_software_unverified(self):
        v = check_vehicle(LaunchVehicle("v1", True, False, True, True))
        self.assertIn("flight-software-unverified", v.reasons)

    def test_payload_unchecked(self):
        v = check_vehicle(LaunchVehicle("v1", True, True, False, True))
        self.assertIn("payload-integrity-unchecked", v.reasons)

    def test_range_safety(self):
        v = check_vehicle(LaunchVehicle("v1", True, True, True, False))
        self.assertIn("range-safety-unverified", v.reasons)


class TestLink(unittest.TestCase):
    def test_safe(self):
        v = check_space_link(SpaceLink("l1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_unencrypted(self):
        v = check_space_link(SpaceLink("l1", False, True, True, True))
        self.assertIn("space-link-unencrypted", v.reasons)

    def test_unauthenticated(self):
        v = check_space_link(SpaceLink("l1", True, False, True, True))
        self.assertIn("space-link-unauthenticated", v.reasons)

    def test_ground_station(self):
        v = check_space_link(SpaceLink("l1", True, True, False, True))
        self.assertIn("ground-station-unverified", v.reasons)

    def test_command_integrity(self):
        v = check_space_link(SpaceLink("l1", True, True, True, False))
        self.assertIn("command-integrity-unchecked", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        v = LaunchVehicle("v1", True, True, True, True)
        l = SpaceLink("l1", True, True, True, True)
        op = AerospaceOperation("o1", v, l, True, True)
        return score_aerospace_risk(op, check_vehicle(v),
                                    check_space_link(l))

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_command_injection(self):
        v = LaunchVehicle("v1", True, True, True, True)
        l = SpaceLink("l1", True, True, True, True)
        op = AerospaceOperation("o1", v, l, True, True)
        r = score_aerospace_risk(op, check_vehicle(v),
                                 check_space_link(l), True)
        self.assertIn("command-injection", r.factors)

    def test_bad_vehicle_link(self):
        v = LaunchVehicle("v1", False, False, False, False)
        l = SpaceLink("l1", False, False, False, False)
        op = AerospaceOperation("o1", v, l, False, False)
        r = score_aerospace_risk(op, check_vehicle(v),
                                 check_space_link(l))
        self.assertIn("vehicle-command-unauthenticated", r.factors)
        self.assertIn("space-link-unencrypted", r.factors)
        self.assertIn("mission-authorization-unverified", r.factors)
        self.assertIn("telemetry-unvalidated", r.factors)

    def test_critical(self):
        v = LaunchVehicle("v1", False, False, False, False)
        l = SpaceLink("l1", False, False, False, False)
        op = AerospaceOperation("o1", v, l, False, False)
        r = score_aerospace_risk(op, check_vehicle(v), check_space_link(l),
                                 True)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
