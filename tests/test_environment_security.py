"""Tests for S190 environmental/wildlife-protection security."""

import unittest

from capri_runtime.environment_security import (
    EnvironmentError,
    EnvironmentOperation,
    MonitoringStation,
    ProtectionZone,
    check_station,
    check_zone,
    score_environment_risk,
)


class TestModel(unittest.TestCase):
    def test_station(self):
        s = MonitoringStation("s1", True, True, True, True)
        self.assertEqual(s.station_id, "s1")

    def test_station_requires_id(self):
        with self.assertRaises(EnvironmentError):
            MonitoringStation("", True, True, True, True)

    def test_zone(self):
        z = ProtectionZone("z1", True, True, True, True)
        self.assertEqual(z.zone_id, "z1")

    def test_operation(self):
        s = MonitoringStation("s1", True, True, True, True)
        z = ProtectionZone("z1", True, True, True, True)
        o = EnvironmentOperation("o1", s, z, True, True)
        self.assertEqual(o.operation_id, "o1")


class TestStation(unittest.TestCase):
    def test_safe(self):
        v = check_station(MonitoringStation("s1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_data_unauthenticated(self):
        v = check_station(MonitoringStation("s1", False, True, True, True))
        self.assertIn("sensor-data-unauthenticated", v.reasons)

    def test_data_unencrypted(self):
        v = check_station(MonitoringStation("s1", True, False, True, True))
        self.assertIn("data-unencrypted-in-transit", v.reasons)

    def test_tamper_undetected(self):
        v = check_station(MonitoringStation("s1", True, True, False, True))
        self.assertIn("sensor-tamper-undetected", v.reasons)

    def test_access_uncontrolled(self):
        v = check_station(MonitoringStation("s1", True, True, True, False))
        self.assertIn("station-access-uncontrolled", v.reasons)


class TestZone(unittest.TestCase):
    def test_safe(self):
        v = check_zone(ProtectionZone("z1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_boundary_unmonitored(self):
        v = check_zone(ProtectionZone("z1", False, True, True, True))
        self.assertIn("boundary-unmonitored", v.reasons)

    def test_access_uncontrolled(self):
        v = check_zone(ProtectionZone("z1", True, False, True, True))
        self.assertIn("zone-access-uncontrolled", v.reasons)

    def test_patrol_inactive(self):
        v = check_zone(ProtectionZone("z1", True, True, False, True))
        self.assertIn("patrol-inactive", v.reasons)

    def test_intrusion_undetected(self):
        v = check_zone(ProtectionZone("z1", True, True, True, False))
        self.assertIn("intrusion-undetected", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        s = MonitoringStation("s1", True, True, True, True)
        z = ProtectionZone("z1", True, True, True, True)
        op = EnvironmentOperation("o1", s, z, True, True)
        return score_environment_risk(op, check_station(s), check_zone(z))

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_poaching(self):
        s = MonitoringStation("s1", True, True, True, True)
        z = ProtectionZone("z1", True, True, True, True)
        op = EnvironmentOperation("o1", s, z, True, True)
        r = score_environment_risk(op, check_station(s), check_zone(z),
                                   True)
        self.assertIn("wildlife-poaching", r.factors)

    def test_bad_station_zone(self):
        s = MonitoringStation("s1", False, False, False, False)
        z = ProtectionZone("z1", False, False, False, False)
        op = EnvironmentOperation("o1", s, z, False, False)
        r = score_environment_risk(op, check_station(s), check_zone(z))
        self.assertIn("sensor-data-unauthenticated", r.factors)
        self.assertIn("boundary-unmonitored", r.factors)
        self.assertIn("compliance-unaudited", r.factors)
        self.assertIn("incident-response-unverified", r.factors)

    def test_critical(self):
        s = MonitoringStation("s1", False, False, False, False)
        z = ProtectionZone("z1", False, False, False, False)
        op = EnvironmentOperation("o1", s, z, False, False)
        r = score_environment_risk(op, check_station(s), check_zone(z),
                                   True)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
