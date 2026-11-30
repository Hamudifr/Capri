"""Tests for S202 chemical manufacturing/industrial-lab security."""

import unittest

from capri_runtime.chemical_security import (
    ChemicalError,
    ChemicalOperation,
    HazardousMaterial,
    ProductionFacility,
    check_facility,
    check_material,
    score_chemical_risk,
)


class TestModel(unittest.TestCase):
    def test_facility(self):
        f = ProductionFacility("f1", True, True, True, True)
        self.assertEqual(f.facility_id, "f1")

    def test_facility_requires_id(self):
        with self.assertRaises(ChemicalError):
            ProductionFacility("", True, True, True, True)

    def test_material(self):
        m = HazardousMaterial("m1", True, True, True, True)
        self.assertEqual(m.material_id, "m1")

    def test_operation(self):
        f = ProductionFacility("f1", True, True, True, True)
        m = HazardousMaterial("m1", True, True, True, True)
        o = ChemicalOperation("o1", f, m, True, True)
        self.assertEqual(o.operation_id, "o1")


class TestFacility(unittest.TestCase):
    def test_safe(self):
        v = check_facility(ProductionFacility("f1", True, True, True,
                                             True))
        self.assertTrue(v.safe)

    def test_access_uncontrolled(self):
        v = check_facility(ProductionFacility("f1", False, True, True,
                                             True))
        self.assertIn("facility-access-uncontrolled", v.reasons)

    def test_process_unsecured(self):
        v = check_facility(ProductionFacility("f1", True, False, True,
                                             True))
        self.assertIn("process-control-unsecured", v.reasons)

    def test_safety_unverified(self):
        v = check_facility(ProductionFacility("f1", True, True, False,
                                             True))
        self.assertIn("safety-systems-unverified", v.reasons)

    def test_environmental(self):
        v = check_facility(ProductionFacility("f1", True, True, True,
                                             False))
        self.assertIn("environmental-controls-unverified", v.reasons)


class TestMaterial(unittest.TestCase):
    def test_safe(self):
        v = check_material(HazardousMaterial("m1", True, True, True,
                                             True))
        self.assertTrue(v.safe)

    def test_inventory_unaccounted(self):
        v = check_material(HazardousMaterial("m1", False, True, True,
                                             True))
        self.assertIn("material-inventory-unaccounted", v.reasons)

    def test_storage_unsecured(self):
        v = check_material(HazardousMaterial("m1", True, False, True,
                                             True))
        self.assertIn("material-storage-unsecured", v.reasons)

    def test_handling_unverified(self):
        v = check_material(HazardousMaterial("m1", True, True, False,
                                             True))
        self.assertIn("handling-procedures-unverified", v.reasons)

    def test_transfer_undocumented(self):
        v = check_material(HazardousMaterial("m1", True, True, True,
                                             False))
        self.assertIn("material-transfer-undocumented", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        f = ProductionFacility("f1", True, True, True, True)
        m = HazardousMaterial("m1", True, True, True, True)
        op = ChemicalOperation("o1", f, m, True, True)
        return score_chemical_risk(op, check_facility(f),
                                   check_material(m))

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_diversion(self):
        f = ProductionFacility("f1", True, True, True, True)
        m = HazardousMaterial("m1", True, True, True, True)
        op = ChemicalOperation("o1", f, m, True, True)
        risk = score_chemical_risk(op, check_facility(f),
                                   check_material(m), True)
        self.assertIn("material-diversion", risk.factors)

    def test_bad_facility_material(self):
        f = ProductionFacility("f1", False, False, False, False)
        m = HazardousMaterial("m1", False, False, False, False)
        op = ChemicalOperation("o1", f, m, False, False)
        risk = score_chemical_risk(op, check_facility(f),
                                   check_material(m))
        self.assertIn("facility-access-uncontrolled", risk.factors)
        self.assertIn("material-inventory-unaccounted", risk.factors)
        self.assertIn("laboratory-access-uncontrolled", risk.factors)
        self.assertIn("compliance-unaudited", risk.factors)

    def test_critical(self):
        f = ProductionFacility("f1", False, False, False, False)
        m = HazardousMaterial("m1", False, False, False, False)
        op = ChemicalOperation("o1", f, m, False, False)
        risk = score_chemical_risk(op, check_facility(f),
                                   check_material(m), True)
        self.assertGreaterEqual(risk.score, 70.0)
        self.assertEqual(risk.level, "critical")


if __name__ == "__main__":
    unittest.main()
