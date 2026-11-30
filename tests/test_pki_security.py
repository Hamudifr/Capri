"""Tests for S87 — PKI & certificate management."""

from __future__ import annotations

import unittest

from capri_runtime.pki_security import (
    Certificate,
    ChainVerdict,
    PKIError,
    PinVerdict,
    RevocationChecker,
    RevocationStatus,
    TrustAnchor,
    TrustStore,
    build_chain,
    check_pinning,
    validate_chain,
)


def make_cert(cert_id: str, subject: str, issuer: str,
              not_before: float = 0.0, not_after: float = 1000.0) -> Certificate:
    return Certificate(cert_id, subject, issuer, not_before, not_after)


class TestCertificates(unittest.TestCase):
    def test_validity(self) -> None:
        cert = make_cert("c1", "a", "b", 0.0, 100.0)
        self.assertTrue(cert.is_valid_at(50.0))
        self.assertFalse(cert.is_valid_at(150.0))
        self.assertTrue(cert.expired(150.0))


class TestChain(unittest.TestCase):
    def _store(self, anchor: Certificate) -> TrustStore:
        store = TrustStore()
        store.add(TrustAnchor(anchor.subject, anchor.public_key_hash))
        return store

    def test_build_and_validate(self) -> None:
        anchor = make_cert("root", "root.com", "root.com")
        intermediate = make_cert("int", "int.com", "root.com")
        leaf = make_cert("leaf", "leaf.com", "int.com")
        # Signatures: each cert signed by its issuer's id.
        intermediate.signature = leaf.signature = ""
        # Sign intermediate with root's subject, leaf with int's subject.
        import hashlib
        import hmac
        def sign(key: str, cert_id: str) -> str:
            return hmac.new(key.encode(), cert_id.encode(),
                            hashlib.sha256).hexdigest()
        intermediate.signature = sign("root.com", "int")
        leaf.signature = sign("int.com", "leaf")

        chain = build_chain(leaf, [intermediate], [anchor])
        self.assertEqual([c.cert_id for c in chain],
                         ["leaf", "int", "root"])
        verdict: ChainVerdict = validate_chain(chain, self._store(anchor),
                                               now=50.0)
        self.assertTrue(verdict.valid)

    def test_untrusted_anchor(self) -> None:
        anchor = make_cert("root", "root.com", "root.com")
        leaf = make_cert("leaf", "leaf.com", "root.com")
        store = TrustStore()  # no anchors
        chain = build_chain(leaf, [], [anchor])
        verdict = validate_chain(chain, store)
        self.assertFalse(verdict.valid)
        self.assertEqual(verdict.reason, "anchor-not-trusted")

    def test_revoked(self) -> None:
        anchor = make_cert("root", "root.com", "root.com")
        leaf = make_cert("leaf", "leaf.com", "root.com")
        leaf.revoked = True
        chain = build_chain(leaf, [], [anchor])
        verdict = validate_chain(chain, self._store(anchor))
        self.assertFalse(verdict.valid)
        self.assertIn("revoked", verdict.reason)

    def test_no_chain(self) -> None:
        leaf = make_cert("leaf", "leaf.com", "unknown.com")
        chain = build_chain(leaf, [], [])
        self.assertEqual(chain, [])
        verdict = validate_chain(chain, TrustStore())
        self.assertFalse(verdict.valid)
        self.assertEqual(verdict.reason, "empty-chain")


class TestRevocation(unittest.TestCase):
    def test_crl(self) -> None:
        checker = RevocationChecker(crl_serials=frozenset({"c1"}))
        cert = make_cert("c1", "a", "b")
        self.assertEqual(checker.check(cert), RevocationStatus.REVOKED)

    def test_good(self) -> None:
        checker = RevocationChecker()
        cert = make_cert("c1", "a", "b")
        self.assertEqual(checker.check(cert), RevocationStatus.GOOD)


class TestPinning(unittest.TestCase):
    def test_match(self) -> None:
        cert = make_cert("c1", "a", "b")
        verdict: PinVerdict = check_pinning(cert, frozenset({cert.public_key_hash}))
        self.assertTrue(verdict.matched)

    def test_mismatch(self) -> None:
        cert = make_cert("c1", "a", "b")
        verdict = check_pinning(cert, frozenset({"other-hash"}))
        self.assertFalse(verdict.matched)
        self.assertEqual(verdict.reason, "pin-mismatch")

    def test_no_pins(self) -> None:
        cert = make_cert("c1", "a", "b")
        verdict = check_pinning(cert, frozenset())
        self.assertFalse(verdict.matched)
        self.assertEqual(verdict.reason, "no-pins-configured")


if __name__ == "__main__":
    unittest.main()
