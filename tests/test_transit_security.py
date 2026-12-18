"""Tests for S189 mass-transit security."""

import unittest

from capri_runtime.transit_security import (
    TransitError,
    TransitOperation,
    TransitStation,
    TransitVehicle,
    check_station,
    check_vehicle,
    score_transit_risk,
)


class TestModel(unittest.TestCase):
    def test_vehicle(self):
        v = TransitVehicle("v1", True, True, True, True)
        self.assertEqual(v.vehicle_id, "v1")

    def test_vehicle_requires_id(self):
        with self.assertRaises(TransitError):
            TransitVehicle("", True, True, True, True)

    def test_station(self):
        s = TransitStation("s1", True, True, True, True)
        self.assertEqual(s.station_id, "s1")

    def test_operation(self):
        v = TransitVehicle("v1", True, True, True, True)
        s = TransitStation("s1", True, True, True, True)
        o = TransitOperation("o1", v, s, True, True)
        self.assertEqual(o.operation_id, "o1")


class TestVehicle(unittest.TestCase):
    def test_safe(self):
        v = check_vehicle(TransitVehicle("v1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_access_uncontrolled(self):
        v = check_vehicle(TransitVehicle("v1", False, True, True, True))
        self.assertIn("vehicle-access-uncontrolled", v.reasons)

    def test_control_unsecured(self):
        v = check_vehicle(TransitVehicle("v1", True, False, True, True))
        self.assertIn("vehicle-control-unsecured", v.reasons)

    def test_passenger_unmonitored(self):
        v = check_vehicle(TransitVehicle("v1", True, True, False, True))
        self.assertIn("passenger-area-unmonitored", v.reasons)

    def test_maintenance(self):
        v = check_vehicle(TransitVehicle("v1", True, True, True, False))
        self.assertIn("vehicle-maintenance-unverified", v.reasons)


class TestStation(unittest.TestCase):
    def test_safe(self):
        v = check_station(TransitStation("s1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_access_uncontrolled(self):
        v = check_station(TransitStation("s1", False, True, True, True))
        self.assertIn("station-access-uncontrolled", v.reasons)

    def test_surveillance_inactive(self):
        v = check_station(TransitStation("s1", True, False, True, True))
        self.assertIn("station-surveillance-inactive", v.reasons)

    def test_emergency_unverified(self):
        v = check_station(TransitStation("s1", True, True, False, True))
        self.assertIn("emergency-systems-unverified", v.reasons)

    def test_screening_inactive(self):
        v = check_station(TransitStation("s1", True, True, True, False))
        self.assertIn("baggage-screening-inactive", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        v = TransitVehicle("v1", True, True, True, True)
        s = TransitStation("s1", True, True, True, True)
        op = TransitOperation("o1", v, s, True, True)
        return score_transit_risk(op, check_vehicle(v), check_station(s))

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_intrusion(self):
        v = TransitVehicle("v1", True, True, True, True)
        s = TransitStation("s1", True, True, True, True)
        op = TransitOperation("o1", v, s, True, True)
        r = score_transit_risk(op, check_vehicle(v), check_station(s),
                               True)
        self.assertIn("facility-intrusion", r.factors)

    def test_bad_vehicle_station(self):
        v = TransitVehicle("v1", False, False, False, False)
        s = TransitStation("s1", False, False, False, False)
        op = TransitOperation("o1", v, s, False, False)
        r = score_transit_risk(op, check_vehicle(v), check_station(s))
        self.assertIn("vehicle-access-uncontrolled", r.factors)
        self.assertIn("station-access-uncontrolled", r.factors)
        self.assertIn("schedule-integrity-unchecked", r.factors)
        self.assertIn("operator-credentials-unverified", r.factors)

    def test_critical(self):
        v = TransitVehicle("v1", False, False, False, False)
        s = TransitStation("s1", False, False, False, False)
        op = TransitOperation("o1", v, s, False, False)
        r = score_transit_risk(op, check_vehicle(v), check_station(s),
                               True)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
