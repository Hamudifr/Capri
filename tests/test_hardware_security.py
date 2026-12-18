"""Tests for S74 — hardware & firmware security."""

from __future__ import annotations

import hashlib
import hmac
import unittest

from capri_runtime.hardware_security import (
    FirmwareImage,
    FirmwareStore,
    HardwareSecurityError,
    SecureBootChain,
    TPMState,
    make_quote,
    verify_quote,
)


def sign(name: str, digest: str, key: str) -> str:
    return hmac.new(key.encode(), f"{name}:{digest}".encode(),
                    hashlib.sha256).hexdigest()


class TestSecureBoot(unittest.TestCase):
    def test_verified_chain(self) -> None:
        chain = SecureBootChain()
        keys = {"root": "root-key", "stage-1": "stage-1-key", "stage-2": "stage-2-key"}
        chain.add_stage("stage-1", hashlib.sha256(b"1").hexdigest(),
                        sign("stage-1", hashlib.sha256(b"1").hexdigest(), "root-key"))
        chain.add_stage("stage-2", hashlib.sha256(b"2").hexdigest(),
                        sign("stage-2", hashlib.sha256(b"2").hexdigest(), "stage-1-key"))
        chain.add_stage("stage-3", hashlib.sha256(b"3").hexdigest(),
                        sign("stage-3", hashlib.sha256(b"3").hexdigest(), "stage-2-key"))
        self.assertEqual(chain.verify(keys), [])

    def test_tampered_stage_breaks_chain(self) -> None:
        chain = SecureBootChain()
        keys = {"root": "root-key"}
        chain.add_stage("stage-1", hashlib.sha256(b"1").hexdigest(),
                        "wrong-signature")
        self.assertEqual(chain.verify(keys), ["stage-1"])


class TestTPM(unittest.TestCase):
    def test_pcr_extend(self) -> None:
        tpm = TPMState()
        tpm.extend_pcr("0", b"measure1")
        tpm.extend_pcr("0", b"measure2")
        # PCR = hash(hash("" || m1) || m2)
        expected = hashlib.sha256(
            hashlib.sha256(b"measure1").digest() + b"measure2"
        ).hexdigest()
        self.assertEqual(tpm.pcr["0"], expected)

    def test_quote_roundtrip(self) -> None:
        tpm = TPMState()
        tpm.add_key("attestation_key", b"secret-material")
        tpm.extend_pcr("0", b"boot-measure")
        quote = make_quote(tpm, "nonce-1")
        self.assertTrue(verify_quote(tpm, quote, "nonce-1"))

    def test_quote_tamper_detected(self) -> None:
        tpm = TPMState()
        tpm.add_key("attestation_key", b"secret-material")
        tpm.extend_pcr("0", b"boot-measure")
        quote = make_quote(tpm, "nonce-1")
        # Wrong nonce or altered PCRs.
        self.assertFalse(verify_quote(tpm, quote, "nonce-2"))
        tpm.extend_pcr("0", b"changed")
        self.assertFalse(verify_quote(tpm, quote, "nonce-1"))

    def test_unknown_key(self) -> None:
        tpm = TPMState()
        with self.assertRaises(HardwareSecurityError):
            tpm.sign_with_key("ghost", b"x")


class TestFirmware(unittest.TestCase):
    def _image(self, version: str, secret: str = "root") -> FirmwareImage:
        digest = hashlib.sha256(version.encode()).hexdigest()
        signature = hmac.new(
            secret.encode(), f"fw:{version}:{digest}".encode(),
            hashlib.sha256,
        ).hexdigest()
        return FirmwareImage("fw", version, digest, signature)

    def test_accept_update(self) -> None:
        store = FirmwareStore()
        accepted = store.add_image(self._image("1.0.0"), "root")
        self.assertTrue(accepted)
        self.assertTrue(store.accepts_update("1.1.0"))
        self.assertFalse(store.accepts_update("0.9.0"))  # rollback

    def test_reject_rollback(self) -> None:
        store = FirmwareStore(minimum_version="2.0.0")
        self.assertFalse(store.add_image(self._image("1.0.0"), "root"))

    def test_reject_bad_signature(self) -> None:
        store = FirmwareStore()
        self.assertFalse(store.add_image(self._image("1.0.0", "wrong"), "root"))


if __name__ == "__main__":
    unittest.main()
