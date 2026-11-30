"""Tests for S186 water/wastewater security."""

import unittest

from capri_runtime.water_security import (
    TreatmentFacility,
    WaterDistribution,
    WaterError,
    WaterOperation,
    check_facility,
    check_network,
    score_water_risk,
)


class TestModel(unittest.TestCase):
    def test_facility(self):
        f = TreatmentFacility("f1", True, True, True, True)
        self.assertEqual(f.facility_id, "f1")

    def test_facility_requires_id(self):
        with self.assertRaises(WaterError):
            TreatmentFacility("", True, True, True, True)

    def test_network(self):
        n = WaterDistribution("n1", True, True, True, True)
        self.assertEqual(n.network_id, "n1")

    def test_operation(self):
        f = TreatmentFacility("f1", True, True, True, True)
        n = WaterDistribution("n1", True, True, True, True)
        o = WaterOperation("o1", f, n, True, True)
        self.assertEqual(o.operation_id, "o1")


class TestFacility(unittest.TestCase):
    def test_safe(self):
        v = check_facility(TreatmentFacility("f1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_access_uncontrolled(self):
        v = check_facility(TreatmentFacility("f1", False, True, True, True))
        self.assertIn("facility-access-uncontrolled", v.reasons)

    def test_treatment_unverified(self):
        v = check_facility(TreatmentFacility("f1", True, False, True,
                                             True))
        self.assertIn("treatment-unverified", v.reasons)

    def test_monitoring_inactive(self):
        v = check_facility(TreatmentFacility("f1", True, True, False,
                                             True))
        self.assertIn("monitoring-inactive", v.reasons)

    def test_chemical_inventory(self):
        v = check_facility(TreatmentFacility("f1", True, True, True,
                                             False))
        self.assertIn("chemical-inventory-uncontrolled", v.reasons)


class TestNetwork(unittest.TestCase):
    def test_safe(self):
        v = check_network(WaterDistribution("n1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_pressure_unmonitored(self):
        v = check_network(WaterDistribution("n1", False, True, True, True))
        self.assertIn("pressure-unmonitored", v.reasons)

    def test_integrity_unchecked(self):
        v = check_network(WaterDistribution("n1", True, False, True, True))
        self.assertIn("integrity-unchecked", v.reasons)

    def test_tamper_undetected(self):
        v = check_network(WaterDistribution("n1", True, True, False, True))
        self.assertIn("tamper-undetected", v.reasons)

    def test_sampling_unverified(self):
        v = check_network(WaterDistribution("n1", True, True, True,
                                            False))
        self.assertIn("sampling-unverified", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        f = TreatmentFacility("f1", True, True, True, True)
        n = WaterDistribution("n1", True, True, True, True)
        op = WaterOperation("o1", f, n, True, True)
        return score_water_risk(op, check_facility(f), check_network(n))

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_contamination(self):
        f = TreatmentFacility("f1", True, True, True, True)
        n = WaterDistribution("n1", True, True, True, True)
        op = WaterOperation("o1", f, n, True, True)
        r = score_water_risk(op, check_facility(f), check_network(n),
                             True)
        self.assertIn("water-contamination", r.factors)

    def test_bad_facility_network(self):
        f = TreatmentFacility("f1", False, False, False, False)
        n = WaterDistribution("n1", False, False, False, False)
        op = WaterOperation("o1", f, n, False, False)
        r = score_water_risk(op, check_facility(f), check_network(n))
        self.assertIn("facility-access-uncontrolled", r.factors)
        self.assertIn("pressure-unmonitored", r.factors)
        self.assertIn("source-unprotected", r.factors)
        self.assertIn("compliance-unaudited", r.factors)

    def test_critical(self):
        f = TreatmentFacility("f1", False, False, False, False)
        n = WaterDistribution("n1", False, False, False, False)
        op = WaterOperation("o1", f, n, False, False)
        r = score_water_risk(op, check_facility(f), check_network(n), True)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
