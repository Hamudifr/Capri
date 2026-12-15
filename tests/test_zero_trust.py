"""Tests for S53 — zero trust architecture."""

from __future__ import annotations

import unittest

from capri_runtime.zero_trust import (
    AccessRequest,
    DevicePosture,
    PosturePolicy,
    Workload,
    WorkloadPolicy,
    ZeroTrustGate,
    VerificationState,
)


class TestWorkloadPolicy(unittest.TestCase):
    def test_explicit_allow(self) -> None:
        policy = WorkloadPolicy()
        policy.add_rule("api", "db", True)
        self.assertEqual(policy.evaluate("api", "db"), "allow")

    def test_deny_by_default(self) -> None:
        policy = WorkloadPolicy()
        policy.add_rule("api", "db", True)
        self.assertEqual(policy.evaluate("api", "cache"), "deny")

    def test_explicit_deny_rule(self) -> None:
        policy = WorkloadPolicy()
        policy.add_rule("api", "db", True)
        policy.add_rule("api", "admin", False)
        self.assertEqual(policy.evaluate("api", "admin"), "deny")


class TestDevicePosture(unittest.TestCase):
    def test_compliant(self) -> None:
        posture = DevicePosture("dev1", encrypted=True, updated_os=True,
                                antivirus_active=True, jailbroken=False)
        self.assertTrue(posture.compliant)

    def test_non_compliant(self) -> None:
        posture = DevicePosture("dev1", jailbroken=True)
        self.assertFalse(posture.compliant)

    def test_policy_check(self) -> None:
        policy = PosturePolicy(require_encryption=True, reject_jailbroken=True)
        good = DevicePosture("dev1", encrypted=True)
        self.assertTrue(policy.check(good))
        bad = DevicePosture("dev2", encrypted=False)
        self.assertFalse(policy.check(bad))


class TestContinuousVerification(unittest.TestCase):
    def test_stale_session(self) -> None:
        state = VerificationState("api", last_verified=1000.0, re_verify_interval=300.0)
        self.assertTrue(state.needs_verification(1301.0))
        self.assertFalse(state.needs_verification(1299.0))

    def test_verify_refreshes(self) -> None:
        state = VerificationState("api", last_verified=1000.0)
        posture = DevicePosture("dev1", encrypted=True)
        ok = state.verify(1300.0, posture, PosturePolicy())
        self.assertTrue(ok)
        self.assertEqual(state.last_verified, 1300.0)
        self.assertFalse(state.needs_verification(1300.0))

    def test_verify_revokes_on_bad_posture(self) -> None:
        state = VerificationState("api", last_verified=1000.0)
        bad = DevicePosture("dev1", jailbroken=True)
        ok = state.verify(1300.0, bad, PosturePolicy())
        self.assertFalse(ok)


class TestZeroTrustGate(unittest.TestCase):
    def _gate(self) -> ZeroTrustGate:
        gate = ZeroTrustGate()
        gate.register_workload(Workload("api", "ns1", "svc-api", posture_ok=True))
        gate.register_workload(Workload("db", "ns1", "svc-db", posture_ok=True))
        gate.policy.add_rule("api", "db", True)
        gate.set_posture("dev1", DevicePosture("dev1", encrypted=True))
        gate.register_verification("api", 1000.0, DevicePosture("dev1"), PosturePolicy())
        return gate

    def test_full_verification_allows(self) -> None:
        gate = self._gate()
        verdict = gate.evaluate(AccessRequest("api", "db", 1000.0), "dev1", 1000.0)
        self.assertTrue(verdict.allowed)

    def test_unknown_workload_denied(self) -> None:
        gate = self._gate()
        verdict = gate.evaluate(AccessRequest("api", "ghost", 1000.0), "dev1", 1000.0)
        self.assertFalse(verdict.allowed)
        self.assertIn("unknown workload", verdict.reason)

    def test_unverified_session_denied(self) -> None:
        gate = self._gate()
        gate.verification.clear()  # no session at all
        verdict = gate.evaluate(AccessRequest("api", "db", 1000.0), "dev1", 1000.0)
        self.assertFalse(verdict.allowed)
        self.assertIn("not verified", verdict.reason)

    def test_stale_session_denied(self) -> None:
        gate = self._gate()
        verdict = gate.evaluate(AccessRequest("api", "db", 1400.0), "dev1", 1400.0)
        self.assertFalse(verdict.allowed)
        self.assertIn("stale", verdict.reason)

    def test_bad_posture_denied(self) -> None:
        gate = self._gate()
        gate.set_posture("dev2", DevicePosture("dev2", jailbroken=True))
        verdict = gate.evaluate(AccessRequest("api", "db", 1000.0), "dev2", 1000.0)
        self.assertFalse(verdict.allowed)
        self.assertIn("posture", verdict.reason)

    def test_policy_denies(self) -> None:
        gate = self._gate()
        gate.policy.add_rule("api", "db", False)  # revoke the allow
        verdict = gate.evaluate(AccessRequest("api", "db", 1000.0), "dev1", 1000.0)
        self.assertFalse(verdict.allowed)
        self.assertIn("policy denies", verdict.reason)


if __name__ == "__main__":
    unittest.main()
