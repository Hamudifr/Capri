"""Tests for S144 maritime / AIS security."""

import unittest

from capri_runtime.maritime_security import (
    AISMessage,
    MaritimeSecurityError,
    Vessel,
    detect_route_anomaly,
    detect_spoofing,
    score_maritime_risk,
    validate_ais_message,
)


class TestVessel(unittest.TestCase):
    def test_create(self):
        v = Vessel("v1", mmsi="123456789", kind="cargo")
        self.assertEqual(v.vessel_id, "v1")

    def test_requires_id(self):
        with self.assertRaises(MaritimeSecurityError):
            Vessel("")

    def test_invalid_kind(self):
        with self.assertRaises(MaritimeSecurityError):
            Vessel("v1", kind="submarine")


class TestAISMessage(unittest.TestCase):
    def test_valid(self):
        m = AISMessage(mmsi="123456789", lat=48.0, lon=9.0,
                       course=90.0, speed=10.0)
        v = validate_ais_message(m)
        self.assertTrue(v.valid)

    def test_invalid_mmsi(self):
        m = AISMessage(mmsi="123", lat=48.0, lon=9.0)
        v = validate_ais_message(m)
        self.assertIn("invalid-mmsi", v.reasons)

    def test_invalid_lat(self):
        m = AISMessage(mmsi="123456789", lat=95.0, lon=9.0)
        v = validate_ais_message(m)
        self.assertIn("invalid-latitude", v.reasons)

    def test_invalid_lon(self):
        m = AISMessage(mmsi="123456789", lat=48.0, lon=185.0)
        v = validate_ais_message(m)
        self.assertIn("invalid-longitude", v.reasons)

    def test_invalid_course(self):
        m = AISMessage(mmsi="123456789", course=400.0)
        v = validate_ais_message(m)
        self.assertIn("invalid-course", v.reasons)

    def test_invalid_speed(self):
        m = AISMessage(mmsi="123456789", speed=70.0)
        v = validate_ais_message(m)
        self.assertIn("invalid-speed", v.reasons)


class TestSpoofing(unittest.TestCase):
    def test_no_spoof(self):
        v = Vessel("v1", mmsi="123456789", position=(48.0, 9.0))
        spoof = detect_spoofing(v, previous_position=(48.0, 9.0))
        self.assertFalse(spoof.spoofed)

    def test_position_jump(self):
        v = Vessel("v1", mmsi="123456789", position=(49.0, 9.0))
        spoof = detect_spoofing(v, previous_position=(48.0, 9.0))
        self.assertTrue(spoof.spoofed)
        self.assertIn("position-jump", spoof.reasons)

    def test_missing_mmsi(self):
        v = Vessel("v1")
        spoof = detect_spoofing(v)
        self.assertIn("missing-mmsi", spoof.reasons)


class TestRoute(unittest.TestCase):
    def test_normal(self):
        v = Vessel("v1", course=90.0, speed=12.0)
        v = detect_route_anomaly(v, planned_course=90.0)
        self.assertFalse(v.anomalous)

    def test_course_deviation(self):
        v = Vessel("v1", course=150.0, speed=12.0)
        v = detect_route_anomaly(v, planned_course=90.0)
        self.assertIn("course-deviation", v.reasons)

    def test_speed_anomaly(self):
        v = Vessel("v1", course=90.0, speed=40.0)
        v = detect_route_anomaly(v, planned_course=90.0)
        self.assertIn("speed-anomaly", v.reasons)


class TestRisk(unittest.TestCase):
    def test_clean(self):
        v = Vessel("v1", mmsi="123456789", kind="cargo", position=(48.0, 9.0),
                   course=90.0, speed=12.0)
        msg = validate_ais_message(AISMessage("123456789", 48.0, 9.0, 90.0,
                                              12.0))
        spoof = detect_spoofing(v, previous_position=(48.0, 9.0))
        route = detect_route_anomaly(v, planned_course=90.0)
        r = score_maritime_risk(v, msg, spoof, route)
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_ais_disabled(self):
        v = Vessel("v1", mmsi="123456789", ais_enabled=False)
        msg = validate_ais_message(AISMessage("123456789"))
        spoof = detect_spoofing(v)
        route = detect_route_anomaly(v, planned_course=0.0)
        r = score_maritime_risk(v, msg, spoof, route)
        self.assertIn("ais-disabled", r.factors)

    def test_invalid_message(self):
        v = Vessel("v1", mmsi="123456789", position=(48.0, 9.0))
        msg = validate_ais_message(AISMessage("bad", 95.0, 9.0))
        spoof = detect_spoofing(v)
        route = detect_route_anomaly(v, planned_course=0.0)
        r = score_maritime_risk(v, msg, spoof, route)
        self.assertIn("invalid-mmsi", r.factors)

    def test_spoofed_boost(self):
        v = Vessel("v1", mmsi="123456789", position=(49.5, 9.0))
        msg = validate_ais_message(AISMessage("123456789", 49.5, 9.0))
        spoof = detect_spoofing(v, previous_position=(48.0, 9.0))
        route = detect_route_anomaly(v, planned_course=0.0)
        r = score_maritime_risk(v, msg, spoof, route)
        self.assertIn("position-jump", r.factors)

    def test_route_boost(self):
        v = Vessel("v1", mmsi="123456789", position=(48.0, 9.0),
                   course=180.0, speed=40.0)
        msg = validate_ais_message(AISMessage("123456789", 48.0, 9.0,
                                              180.0, 40.0))
        spoof = detect_spoofing(v)
        route = detect_route_anomaly(v, planned_course=90.0)
        r = score_maritime_risk(v, msg, spoof, route)
        self.assertIn("course-deviation", r.factors)
        self.assertIn("speed-anomaly", r.factors)

    def test_critical(self):
        v = Vessel("v1", kind="cargo", ais_enabled=False,
                   position=(49.5, 9.0), course=180.0, speed=40.0)
        msg = validate_ais_message(AISMessage("bad", 95.0, 9.0, 400.0, 70.0))
        spoof = detect_spoofing(v, previous_position=(48.0, 9.0))
        route = detect_route_anomaly(v, planned_course=90.0)
        r = score_maritime_risk(v, msg, spoof, route)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
