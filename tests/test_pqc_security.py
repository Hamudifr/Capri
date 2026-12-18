"""Tests for S161 post-quantum cryptography security."""

import unittest

from capri_runtime.pqc_security import (
    HybridKeyExchange,
    HybridSignature,
    PQCAlgorithm,
    PQCError,
    check_algorithm,
    check_crypto_agility,
    check_hybrid_key_exchange,
    check_hybrid_signature,
    score_pqc_risk,
)


class TestModel(unittest.TestCase):
    def test_algorithm(self):
        a = PQCAlgorithm("kyber", "lattice", "kem", "kyber1024")
        self.assertEqual(a.name, "kyber")

    def test_algorithm_requires_name(self):
        with self.assertRaises(PQCError):
            PQCAlgorithm("", "lattice", "kem", "p")

    def test_algorithm_invalid_kind(self):
        with self.assertRaises(PQCError):
            PQCAlgorithm("kyber", "lattice", "hash", "p")

    def test_hybrid_kex(self):
        h = HybridKeyExchange("k1", "x25519", "kyber", True, True)
        self.assertEqual(h.exchange_id, "k1")

    def test_hybrid_sig(self):
        h = HybridSignature("s1", "ed25519", "dilithium", True)
        self.assertEqual(h.signature_id, "s1")


class TestAlgorithm(unittest.TestCase):
    def test_kyber(self):
        v = check_algorithm(PQCAlgorithm("kyber", "lattice", "kem",
                                         "kyber1024"))
        self.assertTrue(v.safe)

    def test_dilithium(self):
        v = check_algorithm(PQCAlgorithm("dilithium", "lattice",
                                         "signature", "dilithium3"))
        self.assertTrue(v.safe)

    def test_unknown(self):
        v = check_algorithm(PQCAlgorithm("bike", "lattice", "kem", "p"))
        self.assertIn("unknown-pqc-algorithm", v.reasons)

    def test_family_mismatch(self):
        v = check_algorithm(PQCAlgorithm("kyber", "hash", "kem", "p"))
        self.assertIn("family-mismatch", v.reasons)

    def test_kind_mismatch(self):
        v = check_algorithm(PQCAlgorithm("kyber", "lattice",
                                         "signature", "p"))
        self.assertIn("kind-mismatch", v.reasons)

    def test_not_standardized(self):
        v = check_algorithm(PQCAlgorithm("kyber", "lattice", "kem", "p",
                                         standardized=False))
        self.assertIn("algorithm-not-standardized", v.reasons)

    def test_no_param_set(self):
        v = check_algorithm(PQCAlgorithm("kyber", "lattice", "kem", ""))
        self.assertIn("parameter-set-missing", v.reasons)


class TestHybrid(unittest.TestCase):
    def test_kex_secure(self):
        h = HybridKeyExchange("k1", "x25519", "kyber", True, True)
        v = check_hybrid_key_exchange(h)
        self.assertTrue(v.secure)

    def test_kex_not_negotiated(self):
        h = HybridKeyExchange("k1", "x25519", "kyber", False, True)
        v = check_hybrid_key_exchange(h)
        self.assertIn("hybrid-not-negotiated", v.reasons)

    def test_kex_downgrade(self):
        h = HybridKeyExchange("k1", "x25519", "kyber", True, False)
        v = check_hybrid_key_exchange(h)
        self.assertIn("hybrid-downgrade-vulnerable", v.reasons)

    def test_kex_no_pqc(self):
        h = HybridKeyExchange("k1", "x25519", "", True, True)
        v = check_hybrid_key_exchange(h)
        self.assertIn("pqc-component-missing", v.reasons)

    def test_kex_no_classical(self):
        h = HybridKeyExchange("k1", "", "kyber", True, True)
        v = check_hybrid_key_exchange(h)
        self.assertIn("classical-fallback-missing", v.reasons)

    def test_sig_secure(self):
        h = HybridSignature("s1", "ed25519", "dilithium", True)
        v = check_hybrid_signature(h)
        self.assertTrue(v.secure)

    def test_sig_not_verified(self):
        h = HybridSignature("s1", "ed25519", "dilithium", False)
        v = check_hybrid_signature(h)
        self.assertIn("hybrid-signature-not-verified", v.reasons)

    def test_sig_missing_parts(self):
        h = HybridSignature("s1", "", "", False)
        v = check_hybrid_signature(h)
        self.assertIn("classical-signature-missing", v.reasons)
        self.assertIn("pqc-signature-missing", v.reasons)


class TestAgility(unittest.TestCase):
    def test_agile(self):
        v = check_crypto_agility(True, True, True)
        self.assertTrue(v.agile)

    def test_no_switching(self):
        v = check_crypto_agility(False, True, True)
        self.assertIn("no-algorithm-switching", v.reasons)

    def test_not_tested(self):
        v = check_crypto_agility(True, False, True)
        self.assertIn("migration-not-tested", v.reasons)

    def test_legacy_fallback(self):
        v = check_crypto_agility(True, True, False)
        self.assertIn("legacy-fallback-enabled", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        algo = check_algorithm(PQCAlgorithm("kyber", "lattice", "kem",
                                            "kyber1024"))
        kex = check_hybrid_key_exchange(
            HybridKeyExchange("k1", "x25519", "kyber", True, True))
        sig = check_hybrid_signature(
            HybridSignature("s1", "ed25519", "dilithium", True))
        ag = check_crypto_agility(True, True, True)
        return score_pqc_risk(algo, kex, sig, ag)

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_agility_factor(self):
        algo = check_algorithm(PQCAlgorithm("kyber", "lattice", "kem",
                                            "kyber1024"))
        kex = check_hybrid_key_exchange(
            HybridKeyExchange("k1", "x25519", "kyber", True, True))
        sig = check_hybrid_signature(
            HybridSignature("s1", "ed25519", "dilithium", True))
        ag = check_crypto_agility(False, False, False)
        r = score_pqc_risk(algo, kex, sig, ag)
        self.assertIn("no-algorithm-switching", r.factors)
        self.assertIn("migration-not-tested", r.factors)
        self.assertIn("legacy-fallback-enabled", r.factors)

    def test_hybrid_factors(self):
        algo = check_algorithm(PQCAlgorithm("kyber", "lattice", "kem",
                                            "kyber1024"))
        kex = check_hybrid_key_exchange(
            HybridKeyExchange("k1", "x25519", "kyber", False, False))
        sig = check_hybrid_signature(
            HybridSignature("s1", "ed25519", "dilithium", False))
        ag = check_crypto_agility(True, True, True)
        r = score_pqc_risk(algo, kex, sig, ag)
        self.assertIn("hybrid-not-negotiated", r.factors)
        self.assertIn("hybrid-signature-not-verified", r.factors)

    def test_critical(self):
        algo = check_algorithm(PQCAlgorithm("unknown", "lattice", "kem",
                                            "p"))
        kex = check_hybrid_key_exchange(
            HybridKeyExchange("k1", "", "", False, False))
        sig = check_hybrid_signature(
            HybridSignature("s1", "", "", False))
        ag = check_crypto_agility(False, False, False)
        r = score_pqc_risk(algo, kex, sig, ag)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
