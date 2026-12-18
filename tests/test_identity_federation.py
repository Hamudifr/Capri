"""Tests for S62 — identity federation & SSO."""

from __future__ import annotations

import unittest

from capri_runtime.identity_federation import (
    FederationError,
    SSOService,
    TrustRegistry,
    issue_assertion,
    validate_assertion,
)


def _setup() -> tuple[TrustRegistry, str]:
    trust = TrustRegistry()
    trust.add_trust("idp.example", "sp.example")
    return trust, "shared-secret"


class TestTrust(unittest.TestCase):
    def test_trust_lookup(self) -> None:
        trust, _ = _setup()
        self.assertTrue(trust.is_trusted("idp.example", "sp.example"))
        self.assertFalse(trust.is_trusted("idp.example", "other.example"))


class TestAssertions(unittest.TestCase):
    def test_issue_and_validate(self) -> None:
        trust, secret = _setup()
        assertion = issue_assertion("idp.example", "user-1", "sp.example",
                                    now=1000.0, valid_for=300.0, secret=secret)
        subject = validate_assertion(assertion, now=1000.0, secret=secret,
                                     expected_audience="sp.example", trust=trust)
        self.assertEqual(subject, "user-1")

    def test_expired_assertion(self) -> None:
        trust, secret = _setup()
        assertion = issue_assertion("idp.example", "user-1", "sp.example",
                                    now=1000.0, valid_for=100.0, secret=secret)
        with self.assertRaises(FederationError):
            validate_assertion(assertion, now=1200.0, secret=secret,
                               expected_audience="sp.example", trust=trust)

    def test_bad_signature(self) -> None:
        trust, secret = _setup()
        assertion = issue_assertion("idp.example", "user-1", "sp.example",
                                    now=1000.0, valid_for=300.0, secret="wrong")
        with self.assertRaises(FederationError):
            validate_assertion(assertion, now=1000.0, secret=secret,
                               expected_audience="sp.example", trust=trust)

    def test_untrusted_issuer(self) -> None:
        trust, secret = _setup()
        assertion = issue_assertion("rogue.example", "user-1", "sp.example",
                                    now=1000.0, valid_for=300.0, secret=secret)
        with self.assertRaises(FederationError):
            validate_assertion(assertion, now=1000.0, secret=secret,
                               expected_audience="sp.example", trust=trust)

    def test_audience_mismatch(self) -> None:
        trust, secret = _setup()
        assertion = issue_assertion("idp.example", "user-1", "other.example",
                                    now=1000.0, valid_for=300.0, secret=secret)
        with self.assertRaises(FederationError):
            validate_assertion(assertion, now=1000.0, secret=secret,
                               expected_audience="sp.example", trust=trust)


class TestSSOSession(unittest.TestCase):
    def test_full_sso_flow(self) -> None:
        svc = SSOService()
        svc.login("user-1", "idp.example", now=1000.0)
        session_id = svc.propagate("user-1", "sp.example")
        self.assertEqual(svc.sp_subject("sp.example", session_id), "user-1")

    def test_propagate_without_session(self) -> None:
        svc = SSOService()
        with self.assertRaises(FederationError):
            svc.propagate("ghost", "sp.example")

    def test_single_logout(self) -> None:
        svc = SSOService()
        svc.login("user-1", "idp.example", now=1000.0)
        session_id = svc.propagate("user-1", "sp.example")
        svc.single_logout("user-1")
        with self.assertRaises(FederationError):
            svc.sp_subject("sp.example", session_id)
        # Re-propagation fails after logout.
        with self.assertRaises(FederationError):
            svc.propagate("user-1", "sp.example")


if __name__ == "__main__":
    unittest.main()
