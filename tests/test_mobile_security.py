"""Tests for S75 — mobile security."""

from __future__ import annotations

import unittest

from capri_runtime.mobile_security import (
    AppManifest,
    BYODPolicy,
    BYODProfile,
    DeviceSignal,
    MobileThreatDefense,
    PermissionPolicy,
    PermissionRisk,
    assess_device_risk,
    classify_permission,
    detect_malicious_app,
    review_app,
)


class TestPermissions(unittest.TestCase):
    def test_classify(self) -> None:
        self.assertIs(classify_permission("camera"), PermissionRisk.DANGEROUS)
        self.assertIs(classify_permission("internet"), PermissionRisk.BENIGN)
        self.assertIs(classify_permission("weird_permission"),
                      PermissionRisk.SENSITIVE)


class TestAppReview(unittest.TestCase):
    def test_benign_app(self) -> None:
        manifest = AppManifest("Notes", "com.notes", ["internet"])
        assessment = review_app(manifest)
        self.assertEqual(assessment.risk_level, "low")

    def test_dangerous_permissions_raise_risk(self) -> None:
        manifest = AppManifest(
            "Spy", "com.spy",
            ["camera", "microphone", "location", "read_contacts",
             "send_sms"],
            signed=False)
        assessment = review_app(manifest)
        self.assertIn(assessment.risk_level, ("high", "critical"))
        self.assertIn("unsigned", assessment.factors)

    def test_policy_violations(self) -> None:
        policy = PermissionPolicy(allowed=frozenset({"internet"}))
        manifest = AppManifest("App", "com.app",
                               ["internet", "camera", "location"])
        violations = policy.violations(manifest)
        self.assertEqual(sorted(violations), ["camera", "location"])


class TestDeviceRisk(unittest.TestCase):
    def test_clean_device(self) -> None:
        assessment = assess_device_risk(
            DeviceSignal("dev1", enterprise_managed=True, app_count=5))
        self.assertEqual(assessment.risk_level, "low")

    def test_jailbroken_device(self) -> None:
        assessment = assess_device_risk(DeviceSignal("dev2", jailbroken=True))
        self.assertEqual(assessment.risk_level, "critical")
        self.assertIn("jailbroken", assessment.factors)

    def test_unencrypted_outdated(self) -> None:
        assessment = assess_device_risk(
            DeviceSignal("dev3", encrypted=False, os_up_to_date=False))
        self.assertIn("unencrypted-storage", assessment.factors)
        self.assertIn("outdated-os", assessment.factors)


class TestThreatDefense(unittest.TestCase):
    def test_assess_and_flag(self) -> None:
        defense = MobileThreatDefense()
        defense.assess_device(DeviceSignal("dev1"))
        defense.assess_app(AppManifest(
            "Bad", "com.bad", ["camera", "location", "read_contacts",
                               "send_sms"], signed=False))
        flagged = defense.flagged_apps()
        self.assertEqual(len(flagged), 1)
        self.assertEqual(flagged[0].subject, "com.bad")


class TestMaliciousDetection(unittest.TestCase):
    def test_suspicious_combo(self) -> None:
        manifest = AppManifest("Scam", "com.scam", ["send_sms", "read_contacts"])
        verdict = detect_malicious_app(manifest)
        self.assertTrue(verdict.suspicious)
        self.assertIn("suspicious-combination", verdict.reasons[0])

    def test_benign_verdict(self) -> None:
        verdict = detect_malicious_app(
            AppManifest("Notes", "com.notes", ["internet"]))
        self.assertFalse(verdict.suspicious)
        self.assertEqual(verdict.confidence, 0.0)


class TestBYOD(unittest.TestCase):
    def test_compliant_profile(self) -> None:
        profile = BYODProfile("dev1", mdm_enrolled=True)
        self.assertTrue(profile.compliant)

    def test_policy_violations(self) -> None:
        policy = BYODPolicy()
        violations = policy.evaluate(
            BYODProfile("dev1"), DeviceSignal("dev1", jailbroken=True))
        self.assertIn("rooted-device-not-allowed", violations)

    def test_mdm_required(self) -> None:
        policy = BYODPolicy()
        violations = policy.evaluate(BYODProfile("dev1"), DeviceSignal("dev1"))
        self.assertIn("mdm-enrollment-required", violations)


if __name__ == "__main__":
    unittest.main()
