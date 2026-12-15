"""Tests for S193 corrections/detention-facility security."""

import unittest

from capri_runtime.corrections_security import (
    CorrectionsError,
    CorrectionsOperation,
    FacilityRecord,
    InmateRecord,
    check_facility,
    check_inmate,
    score_corrections_risk,
)


class TestModel(unittest.TestCase):
    def test_facility(self):
        f = FacilityRecord("f1", True, True, True, True)
        self.assertEqual(f.facility_id, "f1")

    def test_facility_requires_id(self):
        with self.assertRaises(CorrectionsError):
            FacilityRecord("", True, True, True, True)

    def test_inmate(self):
        i = InmateRecord("i1", True, True, True, True)
        self.assertEqual(i.inmate_id, "i1")

    def test_operation(self):
        f = FacilityRecord("f1", True, True, True, True)
        i = InmateRecord("i1", True, True, True, True)
        o = CorrectionsOperation("o1", f, i, True, True)
        self.assertEqual(o.operation_id, "o1")


class TestFacility(unittest.TestCase):
    def test_safe(self):
        v = check_facility(FacilityRecord("f1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_perimeter_unsecured(self):
        v = check_facility(FacilityRecord("f1", False, True, True, True))
        self.assertIn("perimeter-unsecured", v.reasons)

    def test_access_uncontrolled(self):
        v = check_facility(FacilityRecord("f1", True, False, True, True))
        self.assertIn("facility-access-uncontrolled", v.reasons)

    def test_surveillance_inactive(self):
        v = check_facility(FacilityRecord("f1", True, True, False, True))
        self.assertIn("surveillance-inactive", v.reasons)

    def test_systems_uncontrolled(self):
        v = check_facility(FacilityRecord("f1", True, True, True, False))
        self.assertIn("systems-access-uncontrolled", v.reasons)


class TestInmate(unittest.TestCase):
    def test_safe(self):
        v = check_inmate(InmateRecord("i1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_identity_unverified(self):
        v = check_inmate(InmateRecord("i1", False, True, True, True))
        self.assertIn("inmate-identity-unverified", v.reasons)

    def test_custody_class(self):
        v = check_inmate(InmateRecord("i1", True, False, True, True))
        self.assertIn("custody-class-incorrect", v.reasons)

    def test_movement(self):
        v = check_inmate(InmateRecord("i1", True, True, False, True))
        self.assertIn("movement-undocumented", v.reasons)

    def test_record_access(self):
        v = check_inmate(InmateRecord("i1", True, True, True, False))
        self.assertIn("record-access-unrestricted", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        f = FacilityRecord("f1", True, True, True, True)
        i = InmateRecord("i1", True, True, True, True)
        op = CorrectionsOperation("o1", f, i, True, True)
        return score_corrections_risk(op, check_facility(f),
                                      check_inmate(i))

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_escape(self):
        f = FacilityRecord("f1", True, True, True, True)
        i = InmateRecord("i1", True, True, True, True)
        op = CorrectionsOperation("o1", f, i, True, True)
        r = score_corrections_risk(op, check_facility(f), check_inmate(i),
                                   True)
        self.assertIn("escape-incident", r.factors)

    def test_bad_facility_inmate(self):
        f = FacilityRecord("f1", False, False, False, False)
        i = InmateRecord("i1", False, False, False, False)
        op = CorrectionsOperation("o1", f, i, False, False)
        r = score_corrections_risk(op, check_facility(f), check_inmate(i))
        self.assertIn("perimeter-unsecured", r.factors)
        self.assertIn("inmate-identity-unverified", r.factors)
        self.assertIn("staff-credentials-unverified", r.factors)
        self.assertIn("release-authorization-unchecked", r.factors)

    def test_critical(self):
        f = FacilityRecord("f1", False, False, False, False)
        i = InmateRecord("i1", False, False, False, False)
        op = CorrectionsOperation("o1", f, i, False, False)
        r = score_corrections_risk(op, check_facility(f), check_inmate(i),
                                   True)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
