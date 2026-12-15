"""Tests for S157 HSM / FIPS key-management security."""

import unittest

from capri_runtime.hsm_security import (
    FIPSPosture,
    HSMPartition,
    HSMSecurityError,
    HSMModule,
    KeyCeremony,
    KeyRecord,
    check_fips_posture,
    check_key_lifecycle,
    check_partition,
    authorize_command,
    run_ceremony,
    score_hsm_risk,
)


class TestModule(unittest.TestCase):
    def test_create(self):
        m = HSMModule("hsm1", fips_level=3)
        self.assertEqual(m.module_id, "hsm1")

    def test_requires_id(self):
        with self.assertRaises(HSMSecurityError):
            HSMModule("")

    def test_invalid_level(self):
        with self.assertRaises(HSMSecurityError):
            HSMModule("hsm1", fips_level=9)


class TestCeremony(unittest.TestCase):
    def test_completed(self):
        c = KeyCeremony("c1", "k1", kind="generate", participants=2,
                        dual_control=True)
        v = run_ceremony(c)
        self.assertTrue(v.completed)
        self.assertIn("ceremony-completed", v.reasons)

    def test_no_dual_control(self):
        c = KeyCeremony("c1", "k1", kind="generate", participants=2)
        v = run_ceremony(c)
        self.assertFalse(v.completed)
        self.assertIn("no-dual-control", v.reasons)

    def test_insufficient_participants(self):
        c = KeyCeremony("c1", "k1", kind="import", participants=1,
                        dual_control=True)
        v = run_ceremony(c)
        self.assertIn("insufficient-participants", v.reasons)

    def test_destroy_ceremony(self):
        c = KeyCeremony("c1", "k1", kind="destroy")
        v = run_ceremony(c)
        self.assertTrue(v.completed)


class TestKeyLifecycle(unittest.TestCase):
    def test_healthy(self):
        k = KeyRecord("k1", state="active", age_days=10.0)
        v = check_key_lifecycle(k)
        self.assertTrue(v.healthy)

    def test_rotation_overdue(self):
        k = KeyRecord("k1", state="active", age_days=200.0)
        v = check_key_lifecycle(k)
        self.assertIn("key-rotation-overdue", v.reasons)

    def test_retired_in_use(self):
        k = KeyRecord("k1", state="retired")
        v = check_key_lifecycle(k)
        self.assertIn("key-retired-in-use", v.reasons)

    def test_destroyed(self):
        k = KeyRecord("k1", state="destroyed")
        v = check_key_lifecycle(k)
        self.assertIn("destroyed-key-referenced", v.reasons)


class TestFIPS(unittest.TestCase):
    def test_compliant(self):
        m = HSMModule("hsm1", fips_level=3, self_test_passed=True)
        v = check_fips_posture(FIPSPosture(m, approved_mode=True,
                                           approved_key_sizes=True))
        self.assertTrue(v.compliant)

    def test_low_level(self):
        m = HSMModule("hsm1", fips_level=1, self_test_passed=True)
        v = check_fips_posture(FIPSPosture(m, approved_mode=True,
                                           approved_key_sizes=True))
        self.assertIn("fips-level-below-2", v.reasons)

    def test_self_test_failed(self):
        m = HSMModule("hsm1", fips_level=3)
        v = check_fips_posture(FIPSPosture(m, approved_mode=True,
                                           approved_key_sizes=True))
        self.assertIn("self-test-failed", v.reasons)


class TestPartition(unittest.TestCase):
    def test_safe(self):
        p = HSMPartition("p1", admin_users=frozenset({"admin1"}),
                         require_mfa=True)
        v = check_partition(p)
        self.assertTrue(v.safe)

    def test_no_admin(self):
        v = check_partition(HSMPartition("p1"))
        self.assertIn("no-admin-users", v.reasons)

    def test_admin_not_authorized(self):
        p = HSMPartition("p1", admin_users=frozenset({"admin1"}),
                         require_mfa=True)
        v = check_partition(p, admin_name="attacker")
        self.assertIn("admin-not-authorized", v.reasons)


class TestCommand(unittest.TestCase):
    def test_authorized(self):
        from capri_runtime.hsm_security import HSMCommand
        p = HSMPartition("p1", admin_users=frozenset({"admin1"}))
        c = HSMCommand("c1", "p1", caller="admin1")
        v = authorize_command(c, p)
        self.assertTrue(v.authorized)

    def test_partition_mismatch(self):
        from capri_runtime.hsm_security import HSMCommand
        p = HSMPartition("p1", admin_users=frozenset({"admin1"}))
        c = HSMCommand("c1", "p2", caller="admin1")
        v = authorize_command(c, p)
        self.assertFalse(v.authorized)
        self.assertEqual(v.reason, "partition-mismatch")

    def test_caller_unauthorized(self):
        from capri_runtime.hsm_security import HSMCommand
        p = HSMPartition("p1", admin_users=frozenset({"admin1"}))
        c = HSMCommand("c1", "p1", caller="attacker")
        v = authorize_command(c, p)
        self.assertFalse(v.authorized)
        self.assertEqual(v.reason, "caller-not-authorized")


class TestRisk(unittest.TestCase):
    def test_clean(self):
        m = HSMModule("hsm1", fips_level=3, self_test_passed=True)
        ceremony = run_ceremony(KeyCeremony("c1", "k1", participants=2,
                                            dual_control=True))
        lifecycle = check_key_lifecycle(KeyRecord("k1", age_days=10.0))
        fips = check_fips_posture(FIPSPosture(m, approved_mode=True,
                                              approved_key_sizes=True))
        partition = check_partition(
            HSMPartition("p1", admin_users=frozenset({"a"}),
                         require_mfa=True))
        r = score_hsm_risk(m, ceremony, lifecycle, fips, partition)
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_low_fips_level(self):
        m = HSMModule("hsm1", fips_level=1, self_test_passed=True)
        ceremony = run_ceremony(KeyCeremony("c1", "k1", participants=2,
                                            dual_control=True))
        lifecycle = check_key_lifecycle(KeyRecord("k1", age_days=10.0))
        fips = check_fips_posture(FIPSPosture(m, approved_mode=True,
                                              approved_key_sizes=True))
        partition = check_partition(
            HSMPartition("p1", admin_users=frozenset({"a"}),
                         require_mfa=True))
        r = score_hsm_risk(m, ceremony, lifecycle, fips, partition)
        self.assertIn("fips-level-low", r.factors)

    def test_bad_ceremony(self):
        m = HSMModule("hsm1", fips_level=3, self_test_passed=True)
        ceremony = run_ceremony(KeyCeremony("c1", "k1", participants=1))
        lifecycle = check_key_lifecycle(KeyRecord("k1", age_days=10.0))
        fips = check_fips_posture(FIPSPosture(m, approved_mode=True,
                                              approved_key_sizes=True))
        partition = check_partition(
            HSMPartition("p1", admin_users=frozenset({"a"}),
                         require_mfa=True))
        r = score_hsm_risk(m, ceremony, lifecycle, fips, partition)
        self.assertIn("no-dual-control", r.factors)

    def test_critical(self):
        m = HSMModule("hsm1", fips_level=1)
        ceremony = run_ceremony(KeyCeremony("c1", "k1", participants=1))
        lifecycle = check_key_lifecycle(KeyRecord("k1", state="retired"))
        fips = check_fips_posture(FIPSPosture(m))
        partition = check_partition(HSMPartition("p1"))
        r = score_hsm_risk(m, ceremony, lifecycle, fips, partition)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
