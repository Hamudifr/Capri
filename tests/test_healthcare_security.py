"""Tests for capri_runtime.healthcare_security (S124)."""

import unittest

from capri_runtime.healthcare_security import (
    AccessVerdict,
    BreachImpact,
    DeviceRisk,
    DeviceRegistry,
    HealthcareRisk,
    HealthcareSecurityError,
    MedicalDevice,
    PHIAccessPolicy,
    PHIRecord,
    check_phi_access,
    estimate_breach_impact,
    score_device_risk,
    score_healthcare_risk,
)


class TestDevices(unittest.TestCase):

    def test_bad_kind(self):
        with self.assertRaises(HealthcareSecurityError):
            MedicalDevice("d1", kind="ventilator-x")

    def test_registry(self):
        registry = DeviceRegistry()
        registry.add(MedicalDevice("mri1", "imaging"))
        self.assertEqual(registry.devices["mri1"].kind, "imaging")


class TestPHIAccess(unittest.TestCase):

    def test_allowed(self):
        record = PHIRecord("r1", "p1")
        policy = PHIAccessPolicy("nurse", frozenset({"r1"}))
        verdict: AccessVerdict = check_phi_access(record, policy)
        self.assertTrue(verdict.allowed)
        self.assertEqual(verdict.reason, "allowed")

    def test_denied(self):
        record = PHIRecord("r1", "p1")
        policy = PHIAccessPolicy("nurse", frozenset({"r2"}))
        verdict = check_phi_access(record, policy)
        self.assertFalse(verdict.allowed)
        self.assertEqual(verdict.reason, "record-not-allowed")

    def test_break_glass(self):
        record = PHIRecord("r1", "p1")
        policy = PHIAccessPolicy("nurse", frozenset(),
                                 require_break_glass=True)
        verdict = check_phi_access(record, policy, break_glass=True)
        self.assertTrue(verdict.allowed)
        self.assertEqual(verdict.reason, "break-glass-approved")

    def test_break_glass_not_used(self):
        record = PHIRecord("r1", "p1")
        policy = PHIAccessPolicy("nurse", frozenset(),
                                 require_break_glass=True)
        verdict = check_phi_access(record, policy, break_glass=False)
        self.assertFalse(verdict.allowed)

    def test_bad_classification(self):
        with self.assertRaises(HealthcareSecurityError):
            PHIRecord("r1", "p1", classification="public")


class TestBreachImpact(unittest.TestCase):

    def test_small_incident(self):
        impact: BreachImpact = estimate_breach_impact(
            [PHIRecord("r1", "p1"), PHIRecord("r2", "p2")])
        self.assertEqual(impact.record_count, 2)
        self.assertEqual(impact.severity, "low")

    def test_large_sensitive(self):
        records = [PHIRecord(f"r{i}", f"p{i}", "sensitive")
                   for i in range(600)]
        impact = estimate_breach_impact(records)
        self.assertIn("sensitive-records", impact.factors)
        self.assertEqual(impact.severity, "critical")


class TestDeviceRisk(unittest.TestCase):

    def test_networked_critical(self):
        device = MedicalDevice("mri1", "imaging", networked=True,
                               criticality="critical")
        risk: DeviceRisk = score_device_risk(device)
        self.assertIn("networked-critical-device", risk.factors)
        self.assertGreaterEqual(risk.score, 40.0)

    def test_stale_firmware(self):
        device = MedicalDevice("monitor1", "monitor", firmware_updated=False)
        risk = score_device_risk(device)
        self.assertIn("stale-firmware", risk.factors)

    def test_low_risk(self):
        device = MedicalDevice("monitor1", "monitor")
        risk = score_device_risk(device)
        self.assertEqual(risk.level, "low")


class TestHealthcareRisk(unittest.TestCase):

    def test_clean(self):
        risks = [score_device_risk(MedicalDevice("m1", "monitor"))]
        healthcare: HealthcareRisk = score_healthcare_risk(risks)
        self.assertEqual(healthcare.level, "low")

    def test_critical_with_breach(self):
        risks = [score_device_risk(
            MedicalDevice("m1", "imaging", networked=True,
                          criticality="critical"))]
        breach = estimate_breach_impact(
            [PHIRecord(f"r{i}", f"p{i}", "sensitive") for i in range(600)])
        healthcare = score_healthcare_risk(risks, breach)
        self.assertGreaterEqual(healthcare.score, 70.0)
        self.assertEqual(healthcare.level, "critical")


if __name__ == "__main__":
    unittest.main()
