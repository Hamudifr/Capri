"""Tests for S37 — cryptography fundamentals (capri_runtime.crypto_core)."""

from __future__ import annotations

import unittest

from capri_runtime.crypto_core import (
    CryptoError,
    CIPHER_MODES,
    derive_key_pbkdf2,
    derive_key_scrypt,
    digest_bits,
    hash_hex,
    hash_password,
    hmac_bytes,
    hmac_hex,
    is_secure_mode,
    cipher_mode_requirements,
    secure_bytes,
    secure_token,
    verify_digest,
    verify_hmac,
    verify_password,
    xor_bytes,
)


class TestHashing(unittest.TestCase):
    def test_digest_bits(self) -> None:
        self.assertEqual(digest_bits("sha256"), 256)
        self.assertEqual(digest_bits("sha512"), 512)
        with self.assertRaises(CryptoError):
            digest_bits("md4")

    def test_hash_deterministic(self) -> None:
        data = b"capri-security"
        self.assertEqual(hash_hex(data, "sha256"), hash_hex(data, "sha256"))
        self.assertNotEqual(hash_hex(data, "sha256"), hash_hex(data, "sha512"))

    def test_verify_digest(self) -> None:
        digest = hash_hex(b"hello", "sha256")
        self.assertTrue(verify_digest(b"hello", digest, "sha256"))
        self.assertFalse(verify_digest(b"world", digest, "sha256"))


class TestHMAC(unittest.TestCase):
    def test_hmac_deterministic(self) -> None:
        key, msg = b"secret-key", b"message"
        self.assertEqual(hmac_hex(key, msg), hmac_hex(key, msg))
        self.assertNotEqual(hmac_hex(key, msg), hmac_hex(b"other", msg))

    def test_verify_hmac(self) -> None:
        tag = hmac_hex(b"key", b"msg")
        self.assertTrue(verify_hmac(b"key", b"msg", tag))
        self.assertFalse(verify_hmac(b"key", b"msg2", tag))

    def test_empty_key_rejected(self) -> None:
        with self.assertRaises(CryptoError):
            hmac_bytes(b"", b"msg")


class TestKeyDerivation(unittest.TestCase):
    def test_pbkdf2_deterministic(self) -> None:
        salt = b"0123456789abcdef"
        a = derive_key_pbkdf2(b"password", salt, length=16, iterations=1000)
        b = derive_key_pbkdf2(b"password", salt, length=16, iterations=1000)
        self.assertEqual(a, b)
        self.assertNotEqual(a, derive_key_pbkdf2(b"wrong", salt, length=16, iterations=1000))

    def test_scrypt_deterministic(self) -> None:
        salt = b"0123456789abcdef"
        self.assertEqual(
            derive_key_scrypt(b"password", salt, length=16),
            derive_key_scrypt(b"password", salt, length=16),
        )

    def test_empty_inputs_rejected(self) -> None:
        with self.assertRaises(CryptoError):
            derive_key_pbkdf2(b"", b"salt")
        with self.assertRaises(CryptoError):
            derive_key_pbkdf2(b"pass", b"")


class TestPasswordHashing(unittest.TestCase):
    def test_hash_and_verify_roundtrip(self) -> None:
        salt_hex, digest_hex = hash_password("correct horse battery staple")
        self.assertTrue(verify_password("correct horse battery staple", salt_hex, digest_hex))
        self.assertFalse(verify_password("wrong", salt_hex, digest_hex))

    def test_salted_hashes_differ(self) -> None:
        _, d1 = hash_password("same-password")
        _, d2 = hash_password("same-password")
        self.assertNotEqual(d1, d2)  # random salt defeats rainbow tables


class TestCipherModes(unittest.TestCase):
    def test_mode_registry(self) -> None:
        self.assertIn("GCM", CIPHER_MODES)
        self.assertIn("CBC", CIPHER_MODES)

    def test_mode_requirements(self) -> None:
        gcm = cipher_mode_requirements("GCM")
        self.assertTrue(gcm["requires_nonce"])
        self.assertTrue(gcm["authenticated"])
        cbc = cipher_mode_requirements("CBC")
        self.assertTrue(cbc["requires_iv"])
        self.assertFalse(cbc["authenticated"])

    def test_secure_modes(self) -> None:
        self.assertTrue(is_secure_mode("GCM"))
        self.assertFalse(is_secure_mode("ECB"))  # ECB is a training-only mode


class TestRandomness(unittest.TestCase):
    def test_secure_token(self) -> None:
        t1, t2 = secure_token(32), secure_token(32)
        self.assertEqual(len(t1), 32)
        self.assertNotEqual(t1, t2)
        with self.assertRaises(CryptoError):
            secure_token(4)  # too short

    def test_secure_bytes(self) -> None:
        data = secure_bytes(16)
        self.assertEqual(len(data), 16)
        self.assertNotEqual(data, secure_bytes(16))


class TestXOR(unittest.TestCase):
    def test_roundtrip(self) -> None:
        msg = b"top secret"
        key = bytes(range(10))
        self.assertEqual(xor_bytes(xor_bytes(msg, key), key), msg)

    def test_length_mismatch_rejected(self) -> None:
        with self.assertRaises(CryptoError):
            xor_bytes(b"ab", b"abc")


if __name__ == "__main__":
    unittest.main()
