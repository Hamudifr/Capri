"""Tests for S83 — biometric & modern authentication security."""

from __future__ import annotations

import unittest

from capri_runtime.biometric_security import (
    BiometricError,
    BiometricSystem,
    BiometricTemplate,
    MFASignal,
    detect_presentation_attack,
    match_biometric,
    score_mfa_risk,
)


class TestTemplates(unittest.TestCase):
    def test_match(self) -> None:
        template = BiometricTemplate("u1", "fingerprint", "features-abc")
        verdict = match_biometric(template, "features-abc")
        self.assertTrue(verdict.matched)

    def test_mismatch(self) -> None:
        template = BiometricTemplate("u1", "fingerprint", "features-abc")
        verdict = match_biometric(template, "totally-different")
        self.assertFalse(verdict.matched)


class TestSystem(unittest.TestCase):
    def test_enroll_authenticate(self) -> None:
        system = BiometricSystem()
        system.enroll(BiometricTemplate("u1", "face", "features-1"))
        verdict = system.authenticate("u1", "features-1")
        self.assertTrue(verdict.matched)

    def test_unknown_subject(self) -> None:
        system = BiometricSystem()
        verdict = system.authenticate("ghost", "features")
        self.assertFalse(verdict.matched)
        self.assertEqual(verdict.reason, "no-template")

    def test_revoke(self) -> None:
        system = BiometricSystem()
        original = BiometricTemplate("u1", "iris", "features-1")
        system.enroll(original)
        fresh = system.revoke("u1")
        self.assertIsNotNone(fresh)
        self.assertNotIn("u1", system.templates)
        # The revoked template and its replacement have distinct ids.
        self.assertNotEqual(fresh.template_id, original.template_id)
        self.assertNotEqual(fresh.salt, original.salt)


class TestPresentationAttacks(unittest.TestCase):
    def test_live(self) -> None:
        verdict = detect_presentation_attack({
            "texture": 0.9, "motion": 0.85, "depth": 0.95,
            "challenge": 0.9,
        })
        self.assertTrue(verdict.accepted)

    def test_replay(self) -> None:
        verdict = detect_presentation_attack({
            "texture": 0.3, "motion": 0.2, "depth": 0.4,
        })
        self.assertFalse(verdict.accepted)
        self.assertTrue(verdict.signals)

    def test_empty(self) -> None:
        with self.assertRaises(BiometricError):
            detect_presentation_attack({})


class TestMFARisk(unittest.TestCase):
    def test_webauthn_low_risk(self) -> None:
        risk = score_mfa_risk(MFASignal(channel="webauthn"))
        self.assertEqual(risk.risk_level, "low")
        self.assertEqual(risk.recommendations, [])

    def test_sms_with_new_device(self) -> None:
        risk = score_mfa_risk(
            MFASignal(channel="sms", new_device=True, unusual_location=True))
        self.assertEqual(risk.risk_level, "high")
        self.assertIn("prefer-app-or-webauthn", risk.recommendations)

    def test_app_with_new_ip(self) -> None:
        risk = score_mfa_risk(MFASignal(channel="app", new_ip=True))
        self.assertIn(risk.risk_level, ("low", "medium"))
        self.assertIn("step-up-challenge-ip", risk.recommendations)


if __name__ == "__main__":
    unittest.main()
