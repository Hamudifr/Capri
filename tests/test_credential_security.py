"""Tests for capri_runtime.credential_security (S119)."""

import unittest

from capri_runtime.credential_security import (
    CrackTimeEstimate,
    CredentialPolicy,
    CredentialSecurityError,
    CredentialStuffingVerdict,
    CredentialVerdict,
    HashPolicy,
    HashStrength,
    StrengthAssessment,
    detect_credential_stuffing,
    enforce_credential_policy,
    estimate_crack_time,
    estimate_strength,
    evaluate_hash_policy,
)


class TestStrength(unittest.TestCase):

    def test_empty(self):
        assessment: StrengthAssessment = estimate_strength("")
        self.assertEqual(assessment.level, "critical")

    def test_strong_password(self):
        assessment = estimate_strength("Tr0ub4dour&9Qu!x")
        self.assertGreaterEqual(assessment.score, 80.0)
        self.assertEqual(assessment.level, "strong")

    def test_weak_short(self):
        assessment = estimate_strength("abc")
        self.assertLess(assessment.score, 25.0)
        self.assertIn("too-short", assessment.factors)


class TestHashPolicy(unittest.TestCase):

    def test_unknown_algorithm(self):
        with self.assertRaises(CredentialSecurityError):
            HashPolicy(algorithm="md5")

    def test_low_iterations(self):
        with self.assertRaises(CredentialSecurityError):
            HashPolicy(iterations=10)

    def test_argon2_strong(self):
        strength: HashStrength = evaluate_hash_policy(HashPolicy())
        self.assertGreaterEqual(strength.score, 80.0)
        self.assertEqual(strength.level, "strong")

    def test_weak_policy(self):
        policy = HashPolicy(algorithm="pbkdf2", salt_length=4,
                            iterations=1000)
        strength = evaluate_hash_policy(policy)
        self.assertLess(strength.score, 50.0)
        self.assertEqual(strength.level, "weak")
        self.assertIn("short-salt", strength.notes)


class TestCrackTime(unittest.TestCase):

    def test_strong_long_takes_long(self):
        estimate: CrackTimeEstimate = estimate_crack_time(
            "correct-horse-battery-staple-X9", HashPolicy())
        self.assertGreater(estimate.seconds, 0.0)

    def test_weak_short_fast(self):
        weak = estimate_crack_time("abc123", HashPolicy())
        strong = estimate_crack_time(
            "correct-horse-battery-staple-X9", HashPolicy())
        self.assertLess(weak.seconds, strong.seconds)


class TestStuffing(unittest.TestCase):

    def test_breached_password(self):
        verdict: CredentialStuffingVerdict = detect_credential_stuffing(
            "password123", frozenset({"password123"}))
        self.assertTrue(verdict.stuffing_detected)
        self.assertEqual(verdict.reason, "password-in-breach-corpus")

    def test_burst_failures(self):
        verdict = detect_credential_stuffing(
            "some-unique-pass", frozenset(), failed_attempts=15)
        self.assertTrue(verdict.stuffing_detected)
        self.assertEqual(verdict.reason, "burst-failed-attempts")

    def test_clean(self):
        verdict = detect_credential_stuffing(
            "some-unique-pass", frozenset())
        self.assertFalse(verdict.stuffing_detected)


class TestPolicy(unittest.TestCase):

    def test_accepted(self):
        verdict: CredentialVerdict = enforce_credential_policy(
            "Str0ng!Pass99", CredentialPolicy())
        self.assertTrue(verdict.accepted)

    def test_breached_rejected(self):
        verdict = enforce_credential_policy(
            "Str0ng!Pass99", CredentialPolicy(block_breached=True),
            breach_corpus=frozenset({"Str0ng!Pass99"}))
        self.assertFalse(verdict.accepted)
        self.assertIn("password-in-breach", verdict.reasons)

    def test_weak_rejected(self):
        verdict = enforce_credential_policy("weak",
                                            CredentialPolicy(min_strength=60))
        self.assertFalse(verdict.accepted)
        self.assertIn("below-min-strength", verdict.reasons)


if __name__ == "__main__":
    unittest.main()
