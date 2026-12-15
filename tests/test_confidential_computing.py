"""Tests for S138 confidential computing / TEE security."""

import unittest

from capri_runtime.confidential_computing import (
    AttestationFlow,
    AttestationQuote,
    AttestationVerdict,
    ConfidentialComputingError,
    Enclave,
    EnclaveRegistry,
    run_attestation_flow,
    seal_key,
    score_confidential_risk,
    unseal_key,
    verify_attestation,
)


class TestEnclave(unittest.TestCase):
    def test_create(self):
        e = Enclave("e1", measurement="abc")
        self.assertEqual(e.name, "e1")

    def test_requires_name(self):
        with self.assertRaises(ConfidentialComputingError):
            Enclave("")


class TestRegistry(unittest.TestCase):
    def test_add_and_register(self):
        reg = EnclaveRegistry()
        e = Enclave("e1", measurement="abc")
        reg.add(e)
        reg.register_measurement("abc")
        self.assertIn("e1", reg.enclaves)
        self.assertIn("abc", reg.trusted_measurements)


class TestAttestation(unittest.TestCase):
    def _registry(self):
        reg = EnclaveRegistry()
        reg.add(Enclave("e1", measurement="abc"))
        reg.register_measurement("abc")
        return reg

    def test_verified(self):
        reg = self._registry()
        quote = AttestationQuote("e1", "abc", "n1")
        v = verify_attestation(quote, reg)
        self.assertTrue(v.verified)
        self.assertEqual(v.reason, "attestation-verified")

    def test_unknown_enclave(self):
        reg = self._registry()
        quote = AttestationQuote("e2", "abc", "n1")
        v = verify_attestation(quote, reg)
        self.assertFalse(v.verified)
        self.assertEqual(v.reason, "unknown-enclave")

    def test_measurement_mismatch(self):
        reg = self._registry()
        quote = AttestationQuote("e1", "zzz", "n1")
        v = verify_attestation(quote, reg)
        self.assertFalse(v.verified)
        self.assertEqual(v.reason, "measurement-mismatch")

    def test_untrusted_measurement(self):
        reg = EnclaveRegistry()
        reg.add(Enclave("e1", measurement="zzz"))
        quote = AttestationQuote("e1", "zzz", "n1")
        v = verify_attestation(quote, reg)
        self.assertFalse(v.verified)
        self.assertEqual(v.reason, "untrusted-measurement")


class TestSealKey(unittest.TestCase):
    def test_seal_unseal(self):
        sealed = seal_key("k1", "secret", "abc")
        v = unseal_key(sealed, "secret", "abc")
        self.assertTrue(v.ok)
        self.assertEqual(v.reason, "unsealed")

    def test_wrong_measurement(self):
        sealed = seal_key("k1", "secret", "abc")
        v = unseal_key(sealed, "secret", "zzz")
        self.assertFalse(v.ok)
        self.assertEqual(v.reason, "measurement-mismatch")

    def test_wrong_value(self):
        sealed = seal_key("k1", "secret", "abc")
        v = unseal_key(sealed, "wrong", "abc")
        self.assertFalse(v.ok)
        self.assertEqual(v.reason, "seal-invalid")

    def test_different_values_seal_differently(self):
        a = seal_key("k1", "secret", "abc")
        b = seal_key("k1", "other", "abc")
        self.assertNotEqual(a.sealed_value, b.sealed_value)


class TestAttestationFlow(unittest.TestCase):
    def _registry(self):
        reg = EnclaveRegistry()
        reg.add(Enclave("e1", measurement="abc"))
        reg.register_measurement("abc")
        return reg

    def test_connected(self):
        reg = self._registry()
        flow = AttestationFlow("e1", AttestationQuote("e1", "abc", "n"),
                               secret="s3cr3t")
        v = run_attestation_flow(flow, reg)
        self.assertTrue(v.connected)
        self.assertEqual(v.reason, "attested-and-connected")

    def test_bad_quote(self):
        reg = self._registry()
        flow = AttestationFlow("e1", AttestationQuote("e2", "abc", "n"),
                               secret="s3cr3t")
        v = run_attestation_flow(flow, reg)
        self.assertFalse(v.connected)
        self.assertEqual(v.reason, "unknown-enclave")

    def test_no_secret(self):
        reg = self._registry()
        flow = AttestationFlow("e1", AttestationQuote("e1", "abc", "n"))
        v = run_attestation_flow(flow, reg)
        self.assertFalse(v.connected)
        self.assertEqual(v.reason, "no-shared-secret")


class TestRisk(unittest.TestCase):
    def test_clean(self):
        e = Enclave("e1", measurement="abc")
        r = score_confidential_risk(
            e, AttestationVerdict(True, "attestation-verified"))
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_secure_debug(self):
        e = Enclave("e1", secure_debug=True)
        r = score_confidential_risk(e,
                                    AttestationVerdict(True, "ok"))
        self.assertIn("secure-debug-enabled", r.factors)

    def test_unencrypted_memory(self):
        e = Enclave("e1", memory_encrypted=False)
        r = score_confidential_risk(e, AttestationVerdict(True, "ok"))
        self.assertIn("memory-unencrypted", r.factors)

    def test_attestation_failure(self):
        e = Enclave("e1")
        r = score_confidential_risk(
            e, AttestationVerdict(False, "measurement-mismatch"))
        self.assertIn("attestation:measurement-mismatch", r.factors)

    def test_side_channel_signals(self):
        e = Enclave("e1")
        r = score_confidential_risk(e, AttestationVerdict(True, "ok"),
                                    side_channel_signals=3)
        self.assertIn("side-channel-signals", r.factors)

    def test_critical(self):
        e = Enclave("e1", secure_debug=True, memory_encrypted=False)
        r = score_confidential_risk(
            e, AttestationVerdict(False, "unknown-enclave"),
            side_channel_signals=2)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
