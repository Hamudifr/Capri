"""Tests for S51 — cloud security."""

from __future__ import annotations

import unittest

from capri_runtime.cloud_security import (
    CloudAudit,
    CloudSecurityError,
    EncryptionContext,
    IAMPolicy,
    IAMStatement,
    ResourcePolicy,
    audit_resource,
    find_wildcard_statements,
)


class TestIAMPolicy(unittest.TestCase):
    def test_explicit_allow(self) -> None:
        policy = IAMPolicy()
        policy.add(IAMStatement("allow", frozenset({"s3:GetObject"}), frozenset({"arn:s3:bucket"})))
        self.assertEqual(policy.evaluate("s3:GetObject", "arn:s3:bucket"), "allow")

    def test_default_deny(self) -> None:
        policy = IAMPolicy()
        policy.add(IAMStatement("allow", frozenset({"s3:GetObject"}), frozenset({"arn:s3:bucket"})))
        self.assertEqual(policy.evaluate("s3:DeleteObject", "arn:s3:bucket"), "deny")
        self.assertEqual(policy.evaluate("s3:GetObject", "arn:other"), "deny")

    def test_deny_overrides_allow(self) -> None:
        policy = IAMPolicy()
        policy.add(IAMStatement("allow", frozenset({"s3:*"}), frozenset({"*"})))
        policy.add(IAMStatement("deny", frozenset({"s3:DeleteObject"}), frozenset({"arn:s3:bucket"})))
        self.assertEqual(policy.evaluate("s3:DeleteObject", "arn:s3:bucket"), "deny")
        self.assertEqual(policy.evaluate("s3:GetObject", "arn:s3:bucket"), "allow")

    def test_wildcard_resource(self) -> None:
        policy = IAMPolicy()
        policy.add(IAMStatement("allow", frozenset({"s3:GetObject"}), frozenset({"*"})))
        self.assertEqual(policy.evaluate("s3:GetObject", "anything"), "allow")

    def test_conditions(self) -> None:
        policy = IAMPolicy()
        policy.add(IAMStatement(
            "allow", frozenset({"s3:GetObject"}), frozenset({"arn:s3:bucket"}),
            conditions={"tenant": "acme"},
        ))
        self.assertEqual(policy.evaluate("s3:GetObject", "arn:s3:bucket", {"tenant": "acme"}), "allow")
        self.assertEqual(policy.evaluate("s3:GetObject", "arn:s3:bucket", {"tenant": "other"}), "deny")

    def test_invalid_effect(self) -> None:
        with self.assertRaises(CloudSecurityError):
            IAMStatement("drop", frozenset({"x"}), frozenset({"y"}))


class TestResourcePolicy(unittest.TestCase):
    def test_secure_resource(self) -> None:
        resource = ResourcePolicy("bucket1", public=False, encryption_at_rest=True,
                                  encryption_in_transit=True)
        self.assertTrue(resource.is_secure)
        self.assertEqual(audit_resource(resource), [])

    def test_public_bucket_flagged(self) -> None:
        resource = ResourcePolicy("bucket1", public=True, encryption_at_rest=True,
                                  encryption_in_transit=True)
        self.assertFalse(resource.is_secure)
        self.assertIn("publicly accessible", audit_resource(resource))

    def test_missing_encryption_flagged(self) -> None:
        resource = ResourcePolicy("bucket1", encryption_at_rest=False)
        issues = audit_resource(resource)
        self.assertIn("missing encryption at rest", issues)
        self.assertIn("missing encryption in transit", issues)


class TestWildcardDetection(unittest.TestCase):
    def test_wildcard_found(self) -> None:
        policy = IAMPolicy()
        policy.add(IAMStatement("allow", frozenset({"*"}), frozenset({"*"})))
        self.assertEqual(len(find_wildcard_statements(policy)), 1)

    def test_no_wildcard(self) -> None:
        policy = IAMPolicy()
        policy.add(IAMStatement("allow", frozenset({"s3:GetObject"}), frozenset({"*"})))
        self.assertEqual(find_wildcard_statements(policy), [])


class TestCloudAudit(unittest.TestCase):
    def test_clean_environment(self) -> None:
        audit = CloudAudit()
        policy = IAMPolicy()
        policy.add(IAMStatement("allow", frozenset({"s3:GetObject"}), frozenset({"arn:bucket"})))
        audit.add_policy("user-policy", policy)
        audit.add_resource(ResourcePolicy("bucket", encryption_at_rest=True,
                                          encryption_in_transit=True))
        self.assertTrue(audit.is_clean())

    def test_findings(self) -> None:
        audit = CloudAudit()
        policy = IAMPolicy()
        policy.add(IAMStatement("allow", frozenset({"*"}), frozenset({"*"})))
        audit.add_policy("admin", policy)
        audit.add_resource(ResourcePolicy("bucket", public=True))
        findings = audit.findings()
        self.assertTrue(any("wildcard" in f for f in findings))
        self.assertTrue(any("publicly accessible" in f for f in findings))
        self.assertFalse(audit.is_clean())


class TestEncryptionContext(unittest.TestCase):
    def test_matches(self) -> None:
        ctx = EncryptionContext(purpose="payments", tenant="acme", key_scope="tenant")
        self.assertTrue(ctx.matches({"purpose": "payments", "tenant": "acme"}))
        self.assertFalse(ctx.matches({"tenant": "other"}))


if __name__ == "__main__":
    unittest.main()
