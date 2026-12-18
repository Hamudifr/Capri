"""Tests for S64 — post-quantum cryptography."""

from __future__ import annotations

import unittest

from capri_runtime.post_quantum import (
    KEMCiphertext,
    HybridPeer,
    classical_keygen,
    derive_shared,
    hybrid_initiator,
    hybrid_responder,
    kem_decaps,
    kem_encaps,
    kem_keygen,
    sig_keygen,
    sig_sign,
    sig_verify,
)


class TestKEM(unittest.TestCase):
    def test_encaps_decaps_roundtrip(self) -> None:
        keypair = kem_keygen()
        ciphertext = kem_encaps(keypair.public)
        secret = kem_decaps(keypair, ciphertext)
        self.assertEqual(len(secret), 32)

    def test_keygen_distinct(self) -> None:
        kp1 = kem_keygen()
        kp2 = kem_keygen()
        self.assertNotEqual(kp1.public, kp2.public)
        self.assertNotEqual(kp1.private, kp2.private)

    def test_ciphertext_type(self) -> None:
        keypair = kem_keygen()
        ct = kem_encaps(keypair.public)
        self.assertIsInstance(ct, KEMCiphertext)
        self.assertEqual(len(ct.ciphertext), 16)


class TestSignatures(unittest.TestCase):
    def test_sign_and_verify(self) -> None:
        keypair = sig_keygen()
        signature = sig_sign(keypair, b"message")
        self.assertTrue(sig_verify(keypair, b"message", signature))

    def test_wrong_message_rejected(self) -> None:
        keypair = sig_keygen()
        signature = sig_sign(keypair, b"message")
        self.assertFalse(sig_verify(keypair, b"other", signature))


class TestHybridExchange(unittest.TestCase):
    def test_hybrid_shared_secret(self) -> None:
        initiator = HybridPeer(classical_keygen(), kem_keygen())
        responder = HybridPeer(classical_keygen(), kem_keygen())

        contribution = hybrid_initiator(initiator)
        derived = hybrid_responder(contribution, responder)

        # The responder's shared secret is the combined contribution.
        secret = derived.shared_secret
        self.assertEqual(len(secret), 32)

    def test_classical_shared_derivation(self) -> None:
        a = classical_keygen()
        b = classical_keygen()
        secret_a = derive_shared(a.private, b.public, b.private, a.public)
        secret_b = derive_shared(b.private, a.public, a.private, b.public)
        self.assertEqual(secret_a, secret_b)

    def test_derivation_deterministic(self) -> None:
        a = classical_keygen()
        b = classical_keygen()
        s1 = derive_shared(a.private, b.public, b.private, a.public)
        s2 = derive_shared(a.private, b.public, b.private, a.public)
        self.assertEqual(s1, s2)


if __name__ == "__main__":
    unittest.main()
