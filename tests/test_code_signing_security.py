"""Tests for S143 code signing & artifact verification."""

import hashlib
import unittest

from capri_runtime.code_signing_security import (
    CertificateChain,
    CertificateNode,
    SignedArtifact,
    Signer,
    TimestampRecord,
    check_revocation,
    check_timestamp,
    score_artifact_risk,
    validate_chain,
    verify_signature,
)


def _sign(artifact: SignedArtifact, signer: Signer) -> None:
    artifact.signature = hashlib.sha256(
        f"{artifact.digest}:{signer.name}".encode()).hexdigest()


class TestArtifact(unittest.TestCase):
    def test_create(self):
        a = SignedArtifact("a1", digest="abc", signed_by="s1")
        self.assertEqual(a.artifact_id, "a1")


class TestSignature(unittest.TestCase):
    def test_verified(self):
        a = SignedArtifact("a1", digest="abc", signed_by="s1")
        s = Signer("s1")
        _sign(a, s)
        v = verify_signature(a, s)
        self.assertTrue(v.verified)
        self.assertEqual(v.reason, "signature-verified")

    def test_no_signature(self):
        a = SignedArtifact("a1", signed_by="s1")
        v = verify_signature(a, Signer("s1"))
        self.assertFalse(v.verified)
        self.assertEqual(v.reason, "no-signature")

    def test_signer_mismatch(self):
        a = SignedArtifact("a1", digest="abc", signed_by="s2")
        _sign(a, Signer("s1"))
        v = verify_signature(a, Signer("s1"))
        self.assertFalse(v.verified)
        self.assertEqual(v.reason, "signer-mismatch")

    def test_invalid_signature(self):
        a = SignedArtifact("a1", digest="abc", signed_by="s1",
                           signature="wrong")
        v = verify_signature(a, Signer("s1"))
        self.assertFalse(v.verified)
        self.assertEqual(v.reason, "signature-invalid")


class TestChain(unittest.TestCase):
    def test_valid_chain(self):
        chain = CertificateChain()
        chain.add(CertificateNode("leaf"))
        chain.add(CertificateNode("root", is_root=True))
        chain.register_root("root")
        v = validate_chain(chain)
        self.assertTrue(v.valid)

    def test_empty(self):
        v = validate_chain(CertificateChain())
        self.assertFalse(v.valid)
        self.assertIn("empty-chain", v.reasons)

    def test_expired(self):
        chain = CertificateChain()
        chain.add(CertificateNode("leaf", expired=True))
        chain.add(CertificateNode("root", is_root=True))
        chain.register_root("root")
        v = validate_chain(chain)
        self.assertIn("expired-certificate", v.reasons)

    def test_untrusted_root(self):
        chain = CertificateChain()
        chain.add(CertificateNode("leaf"))
        chain.add(CertificateNode("root", is_root=True))
        v = validate_chain(chain)
        self.assertIn("untrusted-root", v.reasons)

    def test_no_root(self):
        chain = CertificateChain()
        chain.add(CertificateNode("leaf"))
        v = validate_chain(chain)
        self.assertIn("no-root-certificate", v.reasons)


class TestTimestamp(unittest.TestCase):
    def test_present_trusted(self):
        rec = TimestampRecord("a1", signing_time="2026-01-01",
                              issuer="tsa1")
        v = check_timestamp(rec, frozenset({"tsa1"}))
        self.assertTrue(v.present)
        self.assertTrue(v.trusted)

    def test_missing(self):
        rec = TimestampRecord("a1")
        v = check_timestamp(rec, frozenset({"tsa1"}))
        self.assertFalse(v.present)

    def test_untrusted_issuer(self):
        rec = TimestampRecord("a1", signing_time="2026-01-01",
                              issuer="tsa2")
        v = check_timestamp(rec, frozenset({"tsa1"}))
        self.assertTrue(v.present)
        self.assertFalse(v.trusted)
        self.assertEqual(v.reason, "untrusted-timestamp-issuer")


class TestRevocation(unittest.TestCase):
    def test_clean(self):
        v = check_revocation(Signer("s1"), revoked=False)
        self.assertTrue(v.clean)

    def test_revoked(self):
        v = check_revocation(Signer("s1"), revoked=True)
        self.assertFalse(v.clean)
        self.assertEqual(v.reason, "signer-revoked")


class TestRisk(unittest.TestCase):
    def test_clean(self):
        a = SignedArtifact("a1", digest="abc", signed_by="s1")
        s = Signer("s1")
        _sign(a, s)
        sig = verify_signature(a, s)
        chain = CertificateChain()
        chain.add(CertificateNode("leaf"))
        chain.add(CertificateNode("root", is_root=True))
        chain.register_root("root")
        ch = validate_chain(chain)
        ts = check_timestamp(
            TimestampRecord("a1", "2026-01-01", "tsa1"),
            frozenset({"tsa1"}))
        rev = check_revocation(s, revoked=False)
        r = score_artifact_risk(sig, ch, ts, rev)
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_bad_signature(self):
        a = SignedArtifact("a1", signed_by="s1", signature="bad")
        sig = verify_signature(a, Signer("s1"))
        chain = CertificateChain()
        chain.add(CertificateNode("leaf"))
        chain.add(CertificateNode("root", is_root=True))
        chain.register_root("root")
        ch = validate_chain(chain)
        ts = check_timestamp(
            TimestampRecord("a1", "2026-01-01", "tsa1"),
            frozenset({"tsa1"}))
        rev = check_revocation(Signer("s1"), revoked=False)
        r = score_artifact_risk(sig, ch, ts, rev)
        self.assertIn("signature:signature-invalid", r.factors)

    def test_bad_chain(self):
        a = SignedArtifact("a1", digest="abc", signed_by="s1")
        s = Signer("s1")
        _sign(a, s)
        sig = verify_signature(a, s)
        chain = CertificateChain()
        chain.add(CertificateNode("leaf", expired=True))
        ch = validate_chain(chain)
        ts = check_timestamp(
            TimestampRecord("a1", "2026-01-01", "tsa1"),
            frozenset({"tsa1"}))
        rev = check_revocation(s, revoked=False)
        r = score_artifact_risk(sig, ch, ts, rev)
        self.assertIn("expired-certificate", r.factors)

    def test_bad_timestamp(self):
        a = SignedArtifact("a1", digest="abc", signed_by="s1")
        s = Signer("s1")
        _sign(a, s)
        sig = verify_signature(a, s)
        chain = CertificateChain()
        chain.add(CertificateNode("leaf"))
        chain.add(CertificateNode("root", is_root=True))
        chain.register_root("root")
        ch = validate_chain(chain)
        ts = check_timestamp(
            TimestampRecord("a1", "2026-01-01", "tsa2"),
            frozenset({"tsa1"}))
        rev = check_revocation(s, revoked=False)
        r = score_artifact_risk(sig, ch, ts, rev)
        self.assertIn("timestamp:untrusted-timestamp-issuer", r.factors)

    def test_revoked_signer(self):
        a = SignedArtifact("a1", digest="abc", signed_by="s1")
        s = Signer("s1")
        _sign(a, s)
        sig = verify_signature(a, s)
        chain = CertificateChain()
        chain.add(CertificateNode("leaf"))
        chain.add(CertificateNode("root", is_root=True))
        chain.register_root("root")
        ch = validate_chain(chain)
        ts = check_timestamp(
            TimestampRecord("a1", "2026-01-01", "tsa1"),
            frozenset({"tsa1"}))
        rev = check_revocation(s, revoked=True)
        r = score_artifact_risk(sig, ch, ts, rev)
        self.assertIn("revocation:signer-revoked", r.factors)

    def test_critical(self):
        a = SignedArtifact("a1", signed_by="s1", signature="bad")
        sig = verify_signature(a, Signer("s1"))
        ch = validate_chain(CertificateChain())
        ts = check_timestamp(
            TimestampRecord("a1", "2026-01-01", "tsa2"),
            frozenset({"tsa1"}))
        rev = check_revocation(Signer("s1"), revoked=True)
        r = score_artifact_risk(sig, ch, ts, rev)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
