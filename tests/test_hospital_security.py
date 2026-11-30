"""Tests for S196 hospital/healthcare-organization security."""

import unittest

from capri_runtime.hospital_security import (
    HospitalError,
    HospitalOperation,
    MedicalDevice,
    PatientRecord,
    check_device,
    check_record,
    score_hospital_risk,
)


class TestModel(unittest.TestCase):
    def test_record(self):
        r = PatientRecord("r1", True, True, True, True)
        self.assertEqual(r.record_id, "r1")

    def test_record_requires_id(self):
        with self.assertRaises(HospitalError):
            PatientRecord("", True, True, True, True)

    def test_device(self):
        d = MedicalDevice("d1", True, True, True, True)
        self.assertEqual(d.device_id, "d1")

    def test_operation(self):
        r = PatientRecord("r1", True, True, True, True)
        d = MedicalDevice("d1", True, True, True, True)
        o = HospitalOperation("o1", r, d, True, True)
        self.assertEqual(o.operation_id, "o1")


class TestRecord(unittest.TestCase):
    def test_safe(self):
        v = check_record(PatientRecord("r1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_unencrypted(self):
        v = check_record(PatientRecord("r1", False, True, True, True))
        self.assertIn("patient-record-unencrypted", v.reasons)

    def test_access_unrestricted(self):
        v = check_record(PatientRecord("r1", True, False, True, True))
        self.assertIn("patient-record-access-unrestricted", v.reasons)

    def test_not_audited(self):
        v = check_record(PatientRecord("r1", True, True, False, True))
        self.assertIn("patient-record-not-audited", v.reasons)

    def test_integrity_unverified(self):
        v = check_record(PatientRecord("r1", True, True, True, False))
        self.assertIn("patient-record-integrity-unverified", v.reasons)


class TestDevice(unittest.TestCase):
    def test_safe(self):
        v = check_device(MedicalDevice("d1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_firmware_unverified(self):
        v = check_device(MedicalDevice("d1", False, True, True, True))
        self.assertIn("device-firmware-unverified", v.reasons)

    def test_access_uncontrolled(self):
        v = check_device(MedicalDevice("d1", True, False, True, True))
        self.assertIn("device-access-uncontrolled", v.reasons)

    def test_network_unisolated(self):
        v = check_device(MedicalDevice("d1", True, True, False, True))
        self.assertIn("device-network-unisolated", v.reasons)

    def test_data_unencrypted(self):
        v = check_device(MedicalDevice("d1", True, True, True, False))
        self.assertIn("device-data-unencrypted", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        r = PatientRecord("r1", True, True, True, True)
        d = MedicalDevice("d1", True, True, True, True)
        op = HospitalOperation("o1", r, d, True, True)
        return score_hospital_risk(op, check_record(r), check_device(d))

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_breach(self):
        r = PatientRecord("r1", True, True, True, True)
        d = MedicalDevice("d1", True, True, True, True)
        op = HospitalOperation("o1", r, d, True, True)
        risk = score_hospital_risk(op, check_record(r), check_device(d),
                                   True)
        self.assertIn("patient-data-breach", risk.factors)

    def test_bad_record_device(self):
        r = PatientRecord("r1", False, False, False, False)
        d = MedicalDevice("d1", False, False, False, False)
        op = HospitalOperation("o1", r, d, False, False)
        risk = score_hospital_risk(op, check_record(r), check_device(d))
        self.assertIn("patient-record-unencrypted", risk.factors)
        self.assertIn("device-firmware-unverified", risk.factors)
        self.assertIn("clinical-workflow-unverified", risk.factors)
        self.assertIn("staff-credentials-unverified", risk.factors)

    def test_critical(self):
        r = PatientRecord("r1", False, False, False, False)
        d = MedicalDevice("d1", False, False, False, False)
        op = HospitalOperation("o1", r, d, False, False)
        risk = score_hospital_risk(op, check_record(r), check_device(d),
                                   True)
        self.assertGreaterEqual(risk.score, 70.0)
        self.assertEqual(risk.level, "critical")


if __name__ == "__main__":
    unittest.main()
