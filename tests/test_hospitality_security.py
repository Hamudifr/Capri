"""Tests for S198 hospitality/travel security."""

import unittest

from capri_runtime.hospitality_security import (
    GuestAccess,
    HospitalityError,
    HospitalityOperation,
    Reservation,
    check_access,
    check_reservation,
    score_hospitality_risk,
)


class TestModel(unittest.TestCase):
    def test_reservation(self):
        r = Reservation("r1", True, True, True, True)
        self.assertEqual(r.reservation_id, "r1")

    def test_reservation_requires_id(self):
        with self.assertRaises(HospitalityError):
            Reservation("", True, True, True, True)

    def test_access(self):
        a = GuestAccess("a1", True, True, True, True)
        self.assertEqual(a.access_id, "a1")

    def test_operation(self):
        r = Reservation("r1", True, True, True, True)
        a = GuestAccess("a1", True, True, True, True)
        o = HospitalityOperation("o1", r, a, True, True)
        self.assertEqual(o.operation_id, "o1")


class TestReservation(unittest.TestCase):
    def test_safe(self):
        v = check_reservation(Reservation("r1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_data_unencrypted(self):
        v = check_reservation(Reservation("r1", False, True, True, True))
        self.assertIn("guest-data-unencrypted", v.reasons)

    def test_integrity_unverified(self):
        v = check_reservation(Reservation("r1", True, False, True, True))
        self.assertIn("reservation-integrity-unverified", v.reasons)

    def test_access_unrestricted(self):
        v = check_reservation(Reservation("r1", True, True, False, True))
        self.assertIn("reservation-access-unrestricted", v.reasons)

    def test_not_audited(self):
        v = check_reservation(Reservation("r1", True, True, True, False))
        self.assertIn("reservation-not-audited", v.reasons)


class TestAccess(unittest.TestCase):
    def test_safe(self):
        v = check_access(GuestAccess("a1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_access_uncontrolled(self):
        v = check_access(GuestAccess("a1", False, True, True, True))
        self.assertIn("guest-access-uncontrolled", v.reasons)

    def test_credentials_unverified(self):
        v = check_access(GuestAccess("a1", True, False, True, True))
        self.assertIn("access-credentials-unverified", v.reasons)

    def test_not_audited(self):
        v = check_access(GuestAccess("a1", True, True, False, True))
        self.assertIn("access-not-audited", v.reasons)

    def test_physical_unverified(self):
        v = check_access(GuestAccess("a1", True, True, True, False))
        self.assertIn("physical-security-unverified", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        r = Reservation("r1", True, True, True, True)
        a = GuestAccess("a1", True, True, True, True)
        op = HospitalityOperation("o1", r, a, True, True)
        return score_hospitality_risk(op, check_reservation(r),
                                      check_access(a))

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_breach(self):
        r = Reservation("r1", True, True, True, True)
        a = GuestAccess("a1", True, True, True, True)
        op = HospitalityOperation("o1", r, a, True, True)
        risk = score_hospitality_risk(op, check_reservation(r),
                                      check_access(a), True)
        self.assertIn("guest-data-breach", risk.factors)

    def test_bad_reservation_access(self):
        r = Reservation("r1", False, False, False, False)
        a = GuestAccess("a1", False, False, False, False)
        op = HospitalityOperation("o1", r, a, False, False)
        risk = score_hospitality_risk(op, check_reservation(r),
                                      check_access(a))
        self.assertIn("guest-data-unencrypted", risk.factors)
        self.assertIn("guest-access-uncontrolled", risk.factors)
        self.assertIn("payment-processing-unsecured", risk.factors)
        self.assertIn("property-systems-unsecured", risk.factors)

    def test_critical(self):
        r = Reservation("r1", False, False, False, False)
        a = GuestAccess("a1", False, False, False, False)
        op = HospitalityOperation("o1", r, a, False, False)
        risk = score_hospitality_risk(op, check_reservation(r),
                                      check_access(a), True)
        self.assertGreaterEqual(risk.score, 70.0)
        self.assertEqual(risk.level, "critical")


if __name__ == "__main__":
    unittest.main()
