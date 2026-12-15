"""Tests for capri_runtime.uav_security (S133)."""

import unittest

from capri_runtime.uav_security import (
    CommandLink,
    FlightTelemetry,
    FlightVerdict,
    Geofence,
    GeofenceVerdict,
    LinkVerdict,
    RogueVerdict,
    UAV,
    UAVRisk,
    UAVFleet,
    UAVSecurityError,
    check_geofence,
    check_link,
    detect_flight_anomalies,
    detect_rogue,
    score_uav_risk,
)


class TestUAV(unittest.TestCase):

    def test_bad_kind(self):
        with self.assertRaises(UAVSecurityError):
            UAV("d1", kind="rocket")

    def test_fleet(self):
        fleet = UAVFleet()
        fleet.add(UAV("d1"))
        self.assertEqual(len(fleet.drones), 1)


class TestGeofence(unittest.TestCase):

    def test_inside(self):
        fence = Geofence("zone1", (0.0, 0.0), 100.0)
        verdict: GeofenceVerdict = check_geofence((5.0, 5.0), fence)
        self.assertTrue(verdict.inside)
        self.assertEqual(verdict.reason, "inside-fence")

    def test_outside(self):
        fence = Geofence("zone1", (0.0, 0.0), 100.0)
        verdict = check_geofence((500.0, 500.0), fence)
        self.assertFalse(verdict.inside)
        self.assertEqual(verdict.reason, "outside-fence")

    def test_bad_radius(self):
        with self.assertRaises(UAVSecurityError):
            Geofence("zone1", (0.0, 0.0), -5.0)


class TestLink(unittest.TestCase):

    def test_safe(self):
        link = CommandLink("d1", encrypted=True, authenticated=True)
        verdict: LinkVerdict = check_link(link)
        self.assertTrue(verdict.safe)

    def test_weak(self):
        link = CommandLink("d1")
        verdict = check_link(link)
        self.assertFalse(verdict.safe)
        self.assertIn("no-encryption", verdict.reasons)
        self.assertIn("no-authentication", verdict.reasons)


class TestFlight(unittest.TestCase):

    def test_altitude_violation(self):
        telemetry = [FlightTelemetry("d1", 1.0, altitude_m=200.0)]
        verdict: FlightVerdict = detect_flight_anomalies(telemetry)
        self.assertTrue(verdict.anomalies)
        self.assertIn("altitude-violation", verdict.reasons)

    def test_speed_violation(self):
        telemetry = [FlightTelemetry("d1", 1.0, speed_ms=50.0)]
        verdict = detect_flight_anomalies(telemetry)
        self.assertIn("speed-violation", verdict.reasons)

    def test_clean(self):
        telemetry = [FlightTelemetry("d1", 1.0, altitude_m=50.0,
                                     speed_ms=10.0)]
        verdict = detect_flight_anomalies(telemetry)
        self.assertFalse(verdict.anomalies)


class TestRogue(unittest.TestCase):

    def test_unauthorized(self):
        fleet = UAVFleet()
        fleet.add(UAV("d1", authorized=False))
        verdict: RogueVerdict = detect_rogue(fleet)
        self.assertTrue(verdict.rogue)
        self.assertIn("unauthorized:d1", verdict.reasons)

    def test_unauthenticated(self):
        fleet = UAVFleet()
        fleet.add(UAV("d1", authorized=True, link_authenticated=False))
        verdict = detect_rogue(fleet)
        self.assertIn("unauthenticated:d1", verdict.reasons)

    def test_clean(self):
        fleet = UAVFleet()
        fleet.add(UAV("d1", authorized=True, link_authenticated=True))
        verdict = detect_rogue(fleet)
        self.assertFalse(verdict.rogue)


class TestRisk(unittest.TestCase):

    def test_low_risk(self):
        drone = UAV("d1", link_encrypted=True, link_authenticated=True,
                    authorized=True)
        risk: UAVRisk = score_uav_risk(drone)
        self.assertEqual(risk.level, "low")

    def test_high_risk(self):
        drone = UAV("d1")
        risk = score_uav_risk(drone)
        self.assertGreaterEqual(risk.score, 70.0)
        self.assertEqual(risk.level, "critical")

    def test_capped(self):
        drone = UAV("d1")
        link = CommandLink("d1")
        flight = detect_flight_anomalies(
            [FlightTelemetry("d1", 1.0, altitude_m=300.0)])
        risk = score_uav_risk(drone, link, flight)
        self.assertEqual(risk.score, 100.0)
        self.assertEqual(risk.level, "critical")


if __name__ == "__main__":
    unittest.main()
