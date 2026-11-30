"""Tests for S139 aviation security."""

import unittest

from capri_runtime.aviation_security import (
    AirspaceZone,
    AviationSecurityError,
    Flight,
    ZoneRegistry,
    check_flight_integrity,
    check_separation,
    detect_airspace_violation,
    score_aviation_risk,
)


class TestFlight(unittest.TestCase):
    def test_create(self):
        f = Flight("AA1", route=[(48.0, 9.0), (48.1, 9.1)])
        self.assertEqual(f.flight_id, "AA1")

    def test_requires_id(self):
        with self.assertRaises(AviationSecurityError):
            Flight("")


class TestZones(unittest.TestCase):
    def test_zone_for(self):
        reg = ZoneRegistry()
        reg.add(AirspaceZone("R1", (48.0, 9.0), radius_nm=50.0))
        zone = reg.zone_for(48.0, 9.0)
        self.assertIsNotNone(zone)
        self.assertEqual(zone.name, "R1")

    def test_no_zone(self):
        reg = ZoneRegistry()
        reg.add(AirspaceZone("R1", (0.0, 0.0), radius_nm=10.0))
        self.assertIsNone(reg.zone_for(48.0, 9.0))


class TestIntegrity(unittest.TestCase):
    def test_intact(self):
        f = Flight("AA1", route=[(48.0, 9.0)])
        v = check_flight_integrity(f)
        self.assertTrue(v.intact)

    def test_denied_clearance(self):
        f = Flight("AA1", route=[(48.0, 9.0)], clearance="denied")
        v = check_flight_integrity(f)
        self.assertFalse(v.intact)
        self.assertIn("clearance-denied", v.reasons)

    def test_no_route(self):
        f = Flight("AA1")
        v = check_flight_integrity(f)
        self.assertFalse(v.intact)
        self.assertIn("no-route", v.reasons)


class TestViolation(unittest.TestCase):
    def _registry(self):
        reg = ZoneRegistry()
        reg.add(AirspaceZone("R1", (48.0, 9.0), radius_nm=50.0))
        return reg

    def test_no_violation(self):
        f = Flight("AA1", position=(47.0, 8.0))
        v = detect_airspace_violation(f, self._registry())
        self.assertFalse(v.violating)

    def test_violation(self):
        f = Flight("AA1", position=(48.0, 9.0))
        v = detect_airspace_violation(f, self._registry())
        self.assertTrue(v.violating)
        self.assertEqual(v.zone_name, "R1")

    def test_military_not_violating(self):
        f = Flight("M1", position=(48.0, 9.0), flight_type="military")
        v = detect_airspace_violation(f, self._registry())
        self.assertFalse(v.violating)

    def test_unrestricted_zone(self):
        reg = ZoneRegistry()
        reg.add(AirspaceZone("C1", (48.0, 9.0), radius_nm=50.0,
                             restricted=False))
        f = Flight("AA1", position=(48.0, 9.0))
        v = detect_airspace_violation(f, reg)
        self.assertFalse(v.violating)


class TestSeparation(unittest.TestCase):
    def test_safe(self):
        a = Flight("AA1", position=(48.0, 9.0))
        b = Flight("AA2", position=(48.2, 9.0))
        v = check_separation(a, b)
        self.assertTrue(v.safe)

    def test_unsafe(self):
        a = Flight("AA1", position=(48.0, 9.0))
        b = Flight("AA2", position=(48.001, 9.0))
        v = check_separation(a, b)
        self.assertFalse(v.safe)
        self.assertLess(v.min_distance_nm, 5.0)


class TestRisk(unittest.TestCase):
    def test_clean(self):
        f = Flight("AA1", route=[(48.0, 9.0)], position=(48.0, 9.0))
        integrity = check_flight_integrity(f)
        violation = detect_airspace_violation(f, ZoneRegistry())
        separation = check_separation(f, Flight("AA2",
                                                position=(48.2, 9.0)))
        r = score_aviation_risk(f, integrity, violation, separation)
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_integrity_boost(self):
        f = Flight("AA1", clearance="denied", position=(48.0, 9.0))
        integrity = check_flight_integrity(f)
        violation = detect_airspace_violation(f, ZoneRegistry())
        separation = check_separation(f, Flight("AA2",
                                                position=(48.2, 9.0)))
        r = score_aviation_risk(f, integrity, violation, separation)
        self.assertIn("clearance-denied", r.factors)

    def test_violation_boost(self):
        f = Flight("AA1", route=[(48.0, 9.0)], position=(48.0, 9.0))
        integrity = check_flight_integrity(f)
        reg = ZoneRegistry()
        reg.add(AirspaceZone("R1", (48.0, 9.0), radius_nm=50.0))
        violation = detect_airspace_violation(f, reg)
        separation = check_separation(f, Flight("AA2",
                                                position=(48.2, 9.0)))
        r = score_aviation_risk(f, integrity, violation, separation)
        self.assertIn("airspace-violation:R1", r.factors)

    def test_separation_boost(self):
        f = Flight("AA1", route=[(48.0, 9.0)], position=(48.0, 9.0))
        other = Flight("AA2", position=(48.001, 9.0))
        integrity = check_flight_integrity(f)
        violation = detect_airspace_violation(f, ZoneRegistry())
        separation = check_separation(f, other)
        r = score_aviation_risk(f, integrity, violation, separation)
        self.assertIn("separation:", r.factors[0])

    def test_unscheduled_flight(self):
        f = Flight("U1", flight_type="unscheduled", route=[(48.0, 9.0)])
        integrity = check_flight_integrity(f)
        violation = detect_airspace_violation(f, ZoneRegistry())
        separation = check_separation(f, Flight("AA2",
                                                position=(48.2, 9.0)))
        r = score_aviation_risk(f, integrity, violation, separation)
        self.assertIn("unscheduled-flight", r.factors)

    def test_critical(self):
        f = Flight("AA1", clearance="denied", position=(48.0, 9.0))
        integrity = check_flight_integrity(f)
        reg = ZoneRegistry()
        reg.add(AirspaceZone("R1", (48.0, 9.0), radius_nm=50.0))
        violation = detect_airspace_violation(f, reg)
        other = Flight("AA2", position=(48.001, 9.0))
        separation = check_separation(f, other)
        r = score_aviation_risk(f, integrity, violation, separation)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
