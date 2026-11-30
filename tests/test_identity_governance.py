"""Tests for S101 — identity governance."""

from __future__ import annotations

import unittest

from capri_runtime.identity_governance import (
    AccessCertification,
    CertificationCampaign,
    CertificationItem,
    CertificationVerdict,
    Entitlement,
    IGAAnalyzer,
    IGAError,
    IGAFinding,
    Role,
    RoleMiner,
    SodChecker,
    SodRule,
)


def make_entitlements() -> list[Entitlement]:
    return [
        Entitlement("alice", "finance-db", "read"),
        Entitlement("bob", "finance-db", "read"),
        Entitlement("alice", "hr-db", "read"),
        Entitlement("bob", "hr-db", "read"),
        Entitlement("mallory", "payroll-db", "write"),
        Entitlement("mallory", "audit-log", "write"),
    ]


class TestRoleMiner(unittest.TestCase):
    def test_mine_roles(self) -> None:
        miner = RoleMiner(make_entitlements())
        roles = miner.mine()
        self.assertTrue(roles)
        # Shared finance+hr read pattern for alice and bob.
        pattern = miner.user_entitlements("alice")
        self.assertIn(("finance-db", "read"), pattern)
        self.assertIn(("hr-db", "read"), pattern)

    def test_shared_patterns(self) -> None:
        miner = RoleMiner(make_entitlements())
        patterns = miner.shared_patterns()
        users = set()
        for users_set in patterns.values():
            users.update(users_set)
        self.assertIn("alice", users)
        self.assertIn("bob", users)

    def test_empty_role_rejected(self) -> None:
        with self.assertRaises(IGAError):
            Role("empty")


class TestCertification(unittest.TestCase):
    def _campaign(self) -> CertificationCampaign:
        campaign = CertificationCampaign("q4-cert")
        cert = AccessCertification("alice")
        cert.add_item(CertificationItem("alice", "finance-db", "read"))
        cert.add_item(CertificationItem("alice", "hr-db", "read"))
        campaign.add_certification(cert)
        return campaign

    def test_outstanding(self) -> None:
        campaign = self._campaign()
        verdict: CertificationVerdict = campaign.evaluate("alice")
        self.assertFalse(verdict.complete)
        self.assertEqual(verdict.outstanding_count, 2)

    def test_approve_item(self) -> None:
        campaign = self._campaign()
        campaign.approve_item("alice", "finance-db", "read")
        campaign.approve_item("alice", "hr-db", "read")
        verdict = campaign.evaluate("alice")
        self.assertTrue(verdict.complete)
        self.assertTrue(verdict.approved)

    def test_revoke_item(self) -> None:
        campaign = self._campaign()
        campaign.revoke_item("alice", "hr-db", "read")
        campaign.approve_item("alice", "finance-db", "read")
        verdict = campaign.evaluate("alice")
        self.assertTrue(verdict.complete)
        self.assertFalse(verdict.approved)  # revoked counts as resolved

    def test_unknown_user(self) -> None:
        campaign = self._campaign()
        with self.assertRaises(IGAError):
            campaign.approve_item("mallory", "x", "read")


class TestSod(unittest.TestCase):
    def test_violation(self) -> None:
        checker = SodChecker()
        checker.add_rule(SodRule("pay-approve", "pay-request", "pay-approve"))
        for entitlement in make_entitlements():
            checker.add_entitlement(entitlement)
        checker.add_entitlement(Entitlement("mallory", "pay", "pay-request"))
        checker.add_entitlement(Entitlement("mallory", "pay", "pay-approve"))
        violations = checker.violations()
        self.assertTrue(violations)
        self.assertEqual(violations[0].user, "mallory")

    def test_no_violation(self) -> None:
        checker = SodChecker()
        checker.add_rule(SodRule("pay", "pay-request", "pay-approve"))
        checker.add_entitlement(Entitlement("alice", "pay", "pay-request"))
        self.assertEqual(checker.violations(), [])


class TestAnalyzer(unittest.TestCase):
    def test_orphan_detection(self) -> None:
        analyzer = IGAAnalyzer()
        for entitlement in make_entitlements():
            analyzer.add(entitlement)
        orphans = analyzer.orphan_accounts()
        # mallory has 2 perms; none orphan by count, but let's add excessive.
        for i in range(25):
            analyzer.add(Entitlement("svc-account", f"res-{i}", "read"))
        orphans = analyzer.orphan_accounts()
        kinds = {o.kind for o in orphans}
        self.assertIn("excessive-access", kinds)

    def test_findings(self) -> None:
        analyzer = IGAAnalyzer()
        for entitlement in make_entitlements():
            analyzer.add(entitlement)
        for i in range(25):
            analyzer.add(Entitlement("svc", f"res-{i}", "read"))
        checker = SodChecker()
        checker.add_rule(SodRule("pay", "pay-request", "pay-approve"))
        checker.add_entitlement(Entitlement("mallory", "pay", "pay-request"))
        checker.add_entitlement(Entitlement("mallory", "pay", "pay-approve"))
        findings: list[IGAFinding] = analyzer.findings(checker.violations())
        kinds = {f.kind for f in findings}
        self.assertIn("orphan-account", kinds)
        self.assertIn("sod-violation", kinds)


if __name__ == "__main__":
    unittest.main()
