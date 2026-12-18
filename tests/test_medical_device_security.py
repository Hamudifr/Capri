"""Tests for S154 medical device security."""

import unittest

from capri_runtime.medical_device_security import (
    DICOMExchange,
    HL7Exchange,
    MedicalDevice,
    MedicalDeviceError,
    PatchPosture,
    NetworkPlacement,
    check_dicom_exchange,
    check_hl7_exchange,
    check_patch_posture,
    check_placement,
    score_device_risk,
)


class TestDevice(unittest.TestCase):
    def test_create(self):
        d = MedicalDevice("m1", device_class="class-c",
                          criticality="high")
        self.assertEqual(d.device_id, "m1")

    def test_requires_id(self):
        with self.assertRaises(MedicalDeviceError):
            MedicalDevice("")

    def test_invalid_class(self):
        with self.assertRaises(MedicalDeviceError):
            MedicalDevice("m1", device_class="class-z")


class TestDICOM(unittest.TestCase):
    def test_safe(self):
        e = DICOMExchange(peer_ae="AE1", encrypted=True,
                          authenticated=True)
        v = check_dicom_exchange(e)
        self.assertTrue(v.safe)

    def test_missing_ae(self):
        v = check_dicom_exchange(DICOMExchange())
        self.assertIn("missing-peer-ae", v.reasons)

    def test_unencrypted(self):
        e = DICOMExchange(peer_ae="AE1", authenticated=True)
        v = check_dicom_exchange(e)
        self.assertIn("dicom-not-encrypted", v.reasons)

    def test_unauth(self):
        e = DICOMExchange(peer_ae="AE1", encrypted=True)
        v = check_dicom_exchange(e)
        self.assertIn("dicom-not-authenticated", v.reasons)


class TestHL7(unittest.TestCase):
    def test_safe(self):
        e = HL7Exchange(authenticated=True, integrity_checked=True)
        v = check_hl7_exchange(e)
        self.assertTrue(v.safe)

    def test_unauth(self):
        v = check_hl7_exchange(HL7Exchange(integrity_checked=True))
        self.assertIn("hl7-not-authenticated", v.reasons)

    def test_no_integrity(self):
        v = check_hl7_exchange(HL7Exchange(authenticated=True))
        self.assertIn("hl7-integrity-not-checked", v.reasons)


class TestPatch(unittest.TestCase):
    def test_current(self):
        p = PatchPosture(patch_level=5, min_patch_level=3,
                         update_channel_secure=True)
        v = check_patch_posture(p)
        self.assertTrue(v.current)

    def test_below_minimum(self):
        v = check_patch_posture(PatchPosture(patch_level=1,
                                             min_patch_level=3,
                                             update_channel_secure=True))
        self.assertIn("patch-below-minimum", v.reasons)

    def test_insecure_channel(self):
        v = check_patch_posture(PatchPosture(patch_level=5,
                                             min_patch_level=3))
        self.assertIn("update-channel-insecure", v.reasons)


class TestPlacement(unittest.TestCase):
    def test_safe(self):
        p = NetworkPlacement(vlan_id="clinical", isolated=True)
        v = check_placement(p)
        self.assertTrue(v.safe)

    def test_internet_exposed(self):
        p = NetworkPlacement(vlan_id="clinical", internet_exposed=True)
        v = check_placement(p)
        self.assertIn("device-internet-exposed", v.reasons)

    def test_outside_clinical_vlan(self):
        p = NetworkPlacement(vlan_id="guest", isolated=False)
        v = check_placement(p)
        self.assertIn("device-outside-clinical-vlan", v.reasons)


class TestRisk(unittest.TestCase):
    def test_clean(self):
        d = MedicalDevice("m1", device_class="class-b",
                          criticality="medium", firmware_version="2.0")
        dicom = check_dicom_exchange(DICOMExchange(peer_ae="AE1",
                                                   encrypted=True,
                                                   authenticated=True))
        hl7 = check_hl7_exchange(HL7Exchange(authenticated=True,
                                             integrity_checked=True))
        patch = check_patch_posture(PatchPosture(patch_level=5,
                                                 min_patch_level=3,
                                                 update_channel_secure=True))
        placement = check_placement(NetworkPlacement(vlan_id="clinical",
                                                     isolated=True))
        r = score_device_risk(d, dicom, hl7, patch, placement)
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_bad_exchanges(self):
        d = MedicalDevice("m1")
        dicom = check_dicom_exchange(DICOMExchange())
        hl7 = check_hl7_exchange(HL7Exchange())
        patch = check_patch_posture(PatchPosture(patch_level=5,
                                                 min_patch_level=3,
                                                 update_channel_secure=True))
        placement = check_placement(NetworkPlacement(vlan_id="clinical",
                                                     isolated=True))
        r = score_device_risk(d, dicom, hl7, patch, placement)
        self.assertIn("missing-peer-ae", r.factors)
        self.assertIn("hl7-not-authenticated", r.factors)

    def test_high_criticality_unpatched(self):
        d = MedicalDevice("m1", criticality="high")
        dicom = check_dicom_exchange(DICOMExchange(peer_ae="AE1",
                                                   encrypted=True,
                                                   authenticated=True))
        hl7 = check_hl7_exchange(HL7Exchange(authenticated=True,
                                             integrity_checked=True))
        patch = check_patch_posture(PatchPosture(patch_level=1,
                                                 min_patch_level=3,
                                                 update_channel_secure=True))
        placement = check_placement(NetworkPlacement(vlan_id="clinical",
                                                     isolated=True))
        r = score_device_risk(d, dicom, hl7, patch, placement)
        self.assertIn("high-criticality-unpatched", r.factors)

    def test_critical(self):
        d = MedicalDevice("m1", criticality="high")
        dicom = check_dicom_exchange(DICOMExchange())
        hl7 = check_hl7_exchange(HL7Exchange())
        patch = check_patch_posture(PatchPosture(patch_level=0,
                                                 min_patch_level=3))
        placement = check_placement(NetworkPlacement(internet_exposed=True,
                                                     isolated=False))
        r = score_device_risk(d, dicom, hl7, patch, placement)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
