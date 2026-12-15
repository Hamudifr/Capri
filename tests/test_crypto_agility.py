"""Tests for S105 — crypto agility & algorithm lifecycle."""

from __future__ import annotations

import unittest

from capri_runtime.crypto_agility import (
    Algorithm,
    AlgorithmRegistry,
    AlgorithmStatus,
    AlgorithmUsage,
    CryptoAgilityError,
    MigrationAssessor,
    MigrationScore,
    PolicyVerdict,
    UsageScan,
    default_registry,
    evaluate_policy,
)


class TestRegistry(unittest.TestCase):
    def test_default_registry(self) -> None:
        registry = default_registry()
        self.assertIsNotNone(registry.get("AES-256-GCM"))
        self.assertEqual(registry.get("AES-256-GCM").status,
                         AlgorithmStatus.APPROVED)
        self.assertEqual(registry.get("RC4").status,
                         AlgorithmStatus.FORBIDDEN)

    def test_by_status(self) -> None:
        registry = default_registry()
        forbidden = registry.by_status(AlgorithmStatus.FORBIDDEN)
        names = {a.name for a in forbidden}
        self.assertIn("RC4", names)

    def test_by_kind(self) -> None:
        registry = default_registry()
        ciphers = registry.by_kind("cipher")
        self.assertTrue(ciphers)

    def test_invalid_status(self) -> None:
        with self.assertRaises(CryptoAgilityError):
            Algorithm("x", "cipher", status="bogus")


class TestUsageScan(unittest.TestCase):
    def _scan(self) -> UsageScan:
        scan = UsageScan()
        scan.add(AlgorithmUsage("conf.yaml", "AES-256-GCM"))
        scan.add(AlgorithmUsage("legacy.conf", "RC4"))
        scan.add(AlgorithmUsage("old.conf", "SHA-1"))
        scan.add(AlgorithmUsage("unknown.conf", "MYSTERY"))
        return scan

    def test_classification(self) -> None:
        registry = default_registry()
        scan = self._scan()
        self.assertEqual([u.location for u in scan.forbidden_usages(registry)],
                         ["legacy.conf"])
        self.assertEqual([u.location for u in scan.deprecated_usages(registry)],
                         ["old.conf"])
        self.assertEqual([u.location for u in scan.unknown_usages(registry)],
                         ["unknown.conf"])


class TestMigration(unittest.TestCase):
    def test_assessment(self) -> None:
        registry = default_registry()
        scan = UsageScan()
        scan.add(AlgorithmUsage("conf", "AES-256-GCM"))
        score: MigrationScore = MigrationAssessor(registry).assess(scan)
        self.assertEqual(score.score, 100.0)
        self.assertEqual(score.level, "ready")

    def test_penalties(self) -> None:
        registry = default_registry()
        scan = UsageScan()
        scan.add(AlgorithmUsage("a", "RC4"))     # -30
        scan.add(AlgorithmUsage("b", "SHA-1"))   # -10
        score = MigrationAssessor(registry).assess(scan)
        self.assertEqual(score.score, 60.0)
        self.assertEqual(score.level, "progressing")
        self.assertEqual(len(score.issues), 2)


class TestPolicy(unittest.TestCase):
    def test_approved(self) -> None:
        verdict: PolicyVerdict = evaluate_policy(
            Algorithm("AES-256-GCM", "aead",
                      AlgorithmStatus.APPROVED))
        self.assertTrue(verdict.accepted)

    def test_forbidden(self) -> None:
        verdict = evaluate_policy(
            Algorithm("RC4", "cipher", AlgorithmStatus.FORBIDDEN))
        self.assertFalse(verdict.accepted)
        self.assertEqual(verdict.reason, "forbidden-rejected")

    def test_transitional(self) -> None:
        verdict = evaluate_policy(
            Algorithm("X25519MLKEM768", "kex",
                      AlgorithmStatus.TRANSITIONAL))
        self.assertTrue(verdict.accepted)
        self.assertEqual(verdict.reason, "transitional-accepted")


if __name__ == "__main__":
    unittest.main()
