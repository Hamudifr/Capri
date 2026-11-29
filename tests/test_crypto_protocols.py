"""Tests for S43 — cryptographic protocols (TLS, DH, PKI, signatures)."""

from __future__ import annotations

import unittest

from capri_runtime.crypto_protocols import (
    CIPHER_SUITES,
    Certificate,
    CertificateChain,
    ProtocolError,
    TLS_HANDSHAKE_PHASES,
    handshake_complete,
    dh_shared_secret,
    make_diffie_hellman,
    negotiate_cipher_suite,
    sign_certificate,
    sign_message,
    tls_phase_transition,
    verify_certificate,
    verify_signature,
)


class TestTLSHandshake(unittest.TestCase):
    def test_valid_handshake(self) -> None:
        phases = ["CLIENT_HELLO", "SERVER_HELLO", "CERTIFICATE",
                  "SERVER_KEY_EXCHANGE", "CLIENT_KEY_EXCHANGE",
                  "CHANGE_CIPHER_SPEC", "FINISHED"]
        self.assertTrue(handshake_complete(phases))

    def test_incomplete_handshake(self) -> None:
        self.assertFalse(handshake_complete(["CLIENT_HELLO", "SERVER_HELLO"]))

    def test_illegal_jump(self) -> None:
        phases = ["CLIENT_HELLO", "FINISHED"]
        self.assertFalse(handshake_complete(phases))

    def test_transition_errors(self) -> None:
        with self.assertRaises(ProtocolError):
            tls_phase_transition("BOGUS", "SERVER_HELLO")

    def test_all_phases_known(self) -> None:
        self.assertIn("FINISHED", TLS_HANDSHAKE_PHASES)


class TestDiffieHellman(unittest.TestCase):
    # Small safe prime for fast offline tests (real deployments use 2048+ bits).
    P = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
    G = 2

    def test_shared_secret_matches(self) -> None:
        alice = make_diffie_hellman(self.P, self.G)
        bob = make_diffie_hellman(self.P, self.G)
        secret = dh_shared_secret(alice, bob)
        # both sides compute the same secret independently
        self.assertEqual(secret, alice.shared_secret(bob.public))
        self.assertEqual(secret, bob.shared_secret(alice.public))

    def test_public_keys_differ(self) -> None:
        a = make_diffie_hellman(self.P, self.G)
        b = make_diffie_hellman(self.P, self.G)
        self.assertNotEqual(a.public, b.public)

    def test_invalid_modulus(self) -> None:
        with self.assertRaises(ProtocolError):
            make_diffie_hellman(1, 2)
        with self.assertRaises(ProtocolError):
            make_diffie_hellman(10, 11)


class TestCertificates(unittest.TestCase):
    ROOT_KEY = bytes.fromhex("aa" * 32)

    def _leaf(self, subject: str = "shop.example") -> Certificate:
        return Certificate(
            subject=subject,
            issuer="root.example",
            not_before=1000.0,
            not_after=2000.0,
            public_key_digest="deadbeef",
        )

    def test_sign_and_verify(self) -> None:
        cert = self._leaf()
        signed = sign_certificate(cert, self.ROOT_KEY)
        self.assertTrue(verify_certificate(signed, self.ROOT_KEY))
        self.assertFalse(verify_certificate(signed, bytes.fromhex("bb" * 32)))

    def test_self_signed_detection(self) -> None:
        cert = Certificate("root.example", "root.example", 1000.0, 2000.0, "digest")
        self.assertTrue(cert.is_self_signed)

    def test_validity_window(self) -> None:
        cert = self._leaf()
        self.assertTrue(cert.is_valid_at(1500.0))
        self.assertFalse(cert.is_valid_at(500.0))
        self.assertFalse(cert.is_valid_at(2500.0))

    def test_chain_validation(self) -> None:
        root = Certificate("root.example", "root.example", 0.0, 3000.0, "rootdigest")
        signed_root = sign_certificate(root, self.ROOT_KEY)
        leaf = self._leaf()
        issuer_key = __import__("hashlib").sha256(
            f"root.example:{self.ROOT_KEY.hex()}".encode()
        ).digest()
        signed_leaf = sign_certificate(leaf, issuer_key)
        chain = CertificateChain(root_key=self.ROOT_KEY)
        chain.add_chain("shop.example", [signed_leaf, signed_root])
        self.assertTrue(chain.validate("shop.example", now=1500.0))

    def test_chain_rejects_unknown_subject(self) -> None:
        chain = CertificateChain(root_key=self.ROOT_KEY)
        self.assertFalse(chain.validate("ghost.example", now=1500.0))

    def test_chain_rejects_wrong_root(self) -> None:
        leaf = self._leaf()
        chain = CertificateChain(root_key=bytes.fromhex("bb" * 32))
        # leaf signed by a different root — signature check fails
        issuer_key = __import__("hashlib").sha256(
            f"root.example:{self.ROOT_KEY.hex()}".encode()
        ).digest()
        signed_leaf = sign_certificate(leaf, issuer_key)
        root = Certificate("root.example", "root.example", 0.0, 3000.0, "rootdigest")
        signed_root = sign_certificate(root, self.ROOT_KEY)
        chain.add_chain("shop.example", [signed_leaf, signed_root])
        # validates signatures internally, but the root key differs from the
        # trusted root, so validation must fail
        self.assertFalse(chain.validate("shop.example", now=1500.0))


class TestSignatures(unittest.TestCase):
    KEY = bytes.fromhex("cc" * 32)

    def test_sign_and_verify(self) -> None:
        sig = sign_message(b"payload", self.KEY)
        self.assertTrue(verify_signature(b"payload", sig, self.KEY))
        self.assertFalse(verify_signature(b"tampered", sig, self.KEY))


class TestCipherSuites(unittest.TestCase):
    def test_security_classification(self) -> None:
        self.assertEqual(CIPHER_SUITES["TLS_AES_128_GCM_SHA256"], "secure")
        self.assertEqual(CIPHER_SUITES["RC4-SHA"], "insecure")

    def test_negotiation_prefers_secure(self) -> None:
        client = ["TLS_AES_128_GCM_SHA256", "RC4-SHA"]
        server = ["RC4-SHA", "TLS_AES_128_GCM_SHA256"]
        self.assertEqual(negotiate_cipher_suite(client, server), "TLS_AES_128_GCM_SHA256")

    def test_negotiation_no_common(self) -> None:
        self.assertEqual(negotiate_cipher_suite(["RC4-SHA"], ["TLS_AES_128_GCM_SHA256"]), "")

    def test_negotiation_skips_unknown(self) -> None:
        self.assertEqual(
            negotiate_cipher_suite(["RC4-SHA", "WEIRD-SUITE"], ["RC4-SHA"]),
            "RC4-SHA",
        )


if __name__ == "__main__":
    unittest.main()
