"""Tests for S58 — API security."""

from __future__ import annotations

import unittest

from capri_runtime.api_security import (
    APIKey,
    APIKeyStore,
    APISecurityError,
    RequestVerifier,
    TokenAuthority,
    sanitize_body,
    canonical_request,
    sign_request,
)


class TestAPIKeys(unittest.TestCase):
    def _store(self) -> APIKeyStore:
        store = APIKeyStore()
        store.register(APIKey("key-1", "billing", frozenset({"read", "write"})))
        return store

    def test_authenticate(self) -> None:
        store = self._store()
        self.assertEqual(store.authenticate("key-1", "read"), "billing")

    def test_scope_denied(self) -> None:
        store = self._store()
        with self.assertRaises(APISecurityError):
            store.authenticate("key-1", "delete")

    def test_unknown_key(self) -> None:
        store = self._store()
        with self.assertRaises(APISecurityError):
            store.authenticate("ghost", "read")

    def test_revocation(self) -> None:
        store = self._store()
        store.revoke("key-1")
        with self.assertRaises(APISecurityError):
            store.authenticate("key-1", "read")


class TestTokens(unittest.TestCase):
    def _authority(self) -> TokenAuthority:
        auth = TokenAuthority()
        auth.register_client("svc", frozenset({"read", "write"}))
        return auth

    def test_issue_and_validate(self) -> None:
        auth = self._authority()
        token = auth.issue("svc", now=1000.0)
        self.assertTrue(auth.validate(token.token, now=1000.0, scope="read"))

    def test_expired_token(self) -> None:
        auth = self._authority()
        token = auth.issue("svc", now=1000.0, expires_in=100.0)
        self.assertFalse(auth.validate(token.token, now=1101.0, scope="read"))

    def test_unknown_client(self) -> None:
        auth = self._authority()
        with self.assertRaises(APISecurityError):
            auth.issue("ghost", now=1000.0)


class TestRequestSigning(unittest.TestCase):
    def test_sign_and_verify(self) -> None:
        request = sign_request("POST", "/v1/data", "body", "secret", now=1000.0, nonce="n1")
        verifier = RequestVerifier("secret", window=300.0)
        self.assertTrue(verifier.verify(request, now=1000.0))

    def test_replay_rejected(self) -> None:
        request = sign_request("POST", "/v1/data", "body", "secret", now=1000.0, nonce="n1")
        verifier = RequestVerifier("secret", window=300.0)
        self.assertTrue(verifier.verify(request, now=1000.0))
        self.assertFalse(verifier.verify(request, now=1005.0))  # same nonce

    def test_stale_request_rejected(self) -> None:
        request = sign_request("POST", "/v1/data", "body", "secret", now=1000.0, nonce="n1")
        verifier = RequestVerifier("secret", window=300.0)
        self.assertFalse(verifier.verify(request, now=1400.0))

    def test_tampered_body_rejected(self) -> None:
        request = sign_request("POST", "/v1/data", "body", "secret", now=1000.0, nonce="n1")
        tampered = type(request)(request.method, request.path, "tampered",
                                 request.timestamp, request.nonce, request.signature)
        verifier = RequestVerifier("secret")
        self.assertFalse(verifier.verify(tampered, now=1000.0))

    def test_canonical_form(self) -> None:
        canon = canonical_request("post", "/x", "b")
        self.assertTrue(canon.startswith("POST\n/x\n"))


class TestMassAssignment(unittest.TestCase):
    def test_allowed_only(self) -> None:
        body = {"name": "alice", "is_admin": True, "role": "root"}
        clean = sanitize_body(frozenset({"name"}), body)
        self.assertEqual(clean, {"name": "alice"})

    def test_all_kept_when_allowed(self) -> None:
        body = {"name": "alice", "email": "a@b.c"}
        clean = sanitize_body(frozenset({"name", "email"}), body)
        self.assertEqual(clean, body)


if __name__ == "__main__":
    unittest.main()
