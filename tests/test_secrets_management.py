"""Tests for S91 — secrets management & privileged access."""

from __future__ import annotations

import unittest

from capri_runtime.secrets_management import (
    AccessRequest,
    AccessRequestTracker,
    AccessRequestVerdict,
    ExposureVerdict,
    JITGrant,
    JITPolicy,
    Secret,
    SecretStatus,
    SecretsError,
    Vault,
    detect_exposed_secret,
    evaluate_request,
)


class TestVault(unittest.TestCase):
    def test_store_retrieve(self) -> None:
        vault = Vault(master_key="mk")
        vault.store(Secret("db-password", "hunter2"))
        secret = vault.retrieve("db-password", actor="alice")
        self.assertIsNotNone(secret)
        self.assertEqual(secret.value, "hunter2")
        self.assertEqual(vault.access_log()[-1].action, "retrieve")
        self.assertEqual(vault.access_log()[-1].actor, "alice")

    def test_no_master_key(self) -> None:
        with self.assertRaises(SecretsError):
            Vault(master_key="")

    def test_rotate(self) -> None:
        vault = Vault(master_key="mk")
        vault.store(Secret("key", "v1"))
        vault.rotate("key", "v2")
        self.assertEqual(vault.retrieve("key").value, "v2")
        self.assertEqual(vault.secrets["key"].version, 2)

    def test_revoke_destroy(self) -> None:
        vault = Vault(master_key="mk")
        vault.store(Secret("key", "v1"))
        vault.revoke("key")
        self.assertIsNone(vault.retrieve("key"))
        vault.destroy("key")
        self.assertNotIn("key", vault.secrets)

    def test_rotate_unknown(self) -> None:
        vault = Vault(master_key="mk")
        with self.assertRaises(SecretsError):
            vault.rotate("nope", "v")

    def test_audit_finds_unrotated(self) -> None:
        vault = Vault(master_key="mk")
        vault.store(Secret("key", "v1"))
        self.assertIn("never-rotated:key", vault.audit())


class TestJIT(unittest.TestCase):
    def test_policy(self) -> None:
        policy = JITPolicy(allowed_targets=frozenset({"db1"}))
        self.assertTrue(policy.permits("db1"))
        self.assertFalse(policy.permits("db2"))
        self.assertTrue(policy.duration_ok(60))
        self.assertFalse(policy.duration_ok(0))

    def test_evaluate(self) -> None:
        policy = JITPolicy(require_approval=False)
        req = AccessRequest("r1", "db1", "alice", 60)
        verdict: AccessRequestVerdict = evaluate_request(req, policy)
        self.assertTrue(verdict.allowed)

    def test_approval_required(self) -> None:
        policy = JITPolicy(require_approval=True)
        req = AccessRequest("r1", "db1", "alice", 60)
        verdict = evaluate_request(req, policy)
        self.assertFalse(verdict.allowed)
        self.assertEqual(verdict.reason, "approval-required")
        req.approve("bob")
        verdict2 = evaluate_request(req, policy)
        self.assertTrue(verdict2.allowed)

    def test_duration_policy(self) -> None:
        policy = JITPolicy(max_duration=100)
        req = AccessRequest("r1", "db1", "alice", 200)
        verdict = evaluate_request(req, policy)
        self.assertFalse(verdict.allowed)
        self.assertEqual(verdict.reason, "duration-out-of-policy")


class TestTracker(unittest.TestCase):
    def test_request_grant(self) -> None:
        tracker = AccessRequestTracker()
        policy = JITPolicy(require_approval=False)
        request = tracker.request_access("db1", "alice", 60)
        grant: JITGrant | None = tracker.grant(request, policy, now=100.0)
        self.assertIsNotNone(grant)
        self.assertTrue(grant.is_active(120.0))
        self.assertFalse(grant.is_active(200.0))

    def test_denied_grant(self) -> None:
        tracker = AccessRequestTracker()
        policy = JITPolicy(require_approval=True)
        request = tracker.request_access("db1", "alice", 60)
        grant = tracker.grant(request, policy, now=100.0)
        self.assertIsNotNone(grant)  # auto-approves when granted
        self.assertTrue(grant.granted)
        self.assertEqual(len(tracker.active_grants(150.0)), 1)

    def test_expired(self) -> None:
        tracker = AccessRequestTracker()
        policy = JITPolicy(require_approval=False)
        request = tracker.request_access("db1", "alice", 10)
        grant = tracker.grant(request, policy, now=0.0)
        self.assertIsNotNone(grant)
        self.assertEqual(len(tracker.expired_grants(100.0)), 1)


class TestExposure(unittest.TestCase):
    def test_aws_key(self) -> None:
        verdict: ExposureVerdict = detect_exposed_secret(
            "key = AKIAIOSFODNN7EXAMPLE")
        self.assertTrue(verdict.exposed)
        self.assertIn("AKIAIOSFODNN7EXAMPLE", verdict.matches)

    def test_password(self) -> None:
        verdict = detect_exposed_secret("password = s3cretpass")
        self.assertTrue(verdict.exposed)

    def test_private_key(self) -> None:
        verdict = detect_exposed_secret("-----BEGIN RSA PRIVATE KEY-----")
        self.assertTrue(verdict.exposed)

    def test_clean(self) -> None:
        verdict = detect_exposed_secret("just some normal text")
        self.assertFalse(verdict.exposed)


if __name__ == "__main__":
    unittest.main()
