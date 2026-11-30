"""Tests for S155 service mesh security."""

import unittest

from capri_runtime.service_mesh_security import (
    ControlPlane,
    MeshSecurityError,
    MeshWorkload,
    TrafficPolicy,
    check_mtls,
    check_sidecar,
    check_traffic_policy,
    score_mesh_risk,
)


class TestControlPlane(unittest.TestCase):
    def test_create(self):
        c = ControlPlane("cp1", version="1.2")
        self.assertEqual(c.name, "cp1")


class TestWorkload(unittest.TestCase):
    def test_create(self):
        w = MeshWorkload("w1", service="svc-a", mtls_enabled=True,
                         identity="spiffe://w1")
        self.assertEqual(w.workload_id, "w1")

    def test_requires_id(self):
        with self.assertRaises(MeshSecurityError):
            MeshWorkload("")


class TestMTLS(unittest.TestCase):
    def test_secure(self):
        a = MeshWorkload("a", mtls_enabled=True, identity="i-a")
        b = MeshWorkload("b", mtls_enabled=True, identity="i-b")
        v = check_mtls(a, b)
        self.assertTrue(v.encrypted)
        self.assertTrue(v.authenticated)

    def test_not_enabled(self):
        a = MeshWorkload("a")
        b = MeshWorkload("b", identity="i-b")
        v = check_mtls(a, b)
        self.assertFalse(v.encrypted)
        self.assertIn("mtls-not-enabled", v.reasons)

    def test_no_identity(self):
        a = MeshWorkload("a", mtls_enabled=True)
        b = MeshWorkload("b", mtls_enabled=True)
        v = check_mtls(a, b)
        self.assertFalse(v.authenticated)
        self.assertIn("workload-identity-missing", v.reasons)


class TestSidecar(unittest.TestCase):
    def test_healthy(self):
        from capri_runtime.service_mesh_security import SidecarPosture
        v = check_sidecar(SidecarPosture(present=True,
                                         policy_enforced=True,
                                         telemetry_enabled=True))
        self.assertTrue(v.healthy)

    def test_absent(self):
        from capri_runtime.service_mesh_security import SidecarPosture
        v = check_sidecar(SidecarPosture())
        self.assertIn("sidecar-absent", v.reasons)

    def test_policy_not_enforced(self):
        from capri_runtime.service_mesh_security import SidecarPosture
        v = check_sidecar(SidecarPosture(present=True))
        self.assertIn("policy-not-enforced", v.reasons)


class TestTrafficPolicy(unittest.TestCase):
    def test_allowed(self):
        from capri_runtime.service_mesh_security import MTLSVerdict
        p = TrafficPolicy("svc-a", "svc-b", allowed=True)
        v = check_traffic_policy(p, MTLSVerdict(True, True, []))
        self.assertTrue(v.allowed)

    def test_denied(self):
        from capri_runtime.service_mesh_security import MTLSVerdict
        p = TrafficPolicy("svc-a", "svc-b", allowed=False)
        v = check_traffic_policy(p, MTLSVerdict(True, True, []))
        self.assertFalse(v.allowed)
        self.assertEqual(v.reason, "policy-denied")

    def test_mtls_required(self):
        from capri_runtime.service_mesh_security import MTLSVerdict
        p = TrafficPolicy("svc-a", "svc-b", allowed=True)
        v = check_traffic_policy(p, MTLSVerdict(False, True, []))
        self.assertFalse(v.allowed)
        self.assertEqual(v.reason, "mtls-required")


class TestRisk(unittest.TestCase):
    def test_clean(self):
        cp = ControlPlane("cp1", api_encrypted=True, rbac_enabled=True)
        a = MeshWorkload("a", mtls_enabled=True, identity="i-a")
        b = MeshWorkload("b", mtls_enabled=True, identity="i-b")
        mtls = check_mtls(a, b)
        from capri_runtime.service_mesh_security import SidecarPosture
        sidecar = check_sidecar(SidecarPosture(present=True,
                                               policy_enforced=True))
        traffic = check_traffic_policy(
            TrafficPolicy("svc-a", "svc-b", allowed=True), mtls)
        r = score_mesh_risk(cp, mtls, sidecar, traffic)
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_control_plane(self):
        cp = ControlPlane("cp1")
        a = MeshWorkload("a", mtls_enabled=True, identity="i-a")
        b = MeshWorkload("b", mtls_enabled=True, identity="i-b")
        mtls = check_mtls(a, b)
        from capri_runtime.service_mesh_security import SidecarPosture
        sidecar = check_sidecar(SidecarPosture(present=True,
                                               policy_enforced=True))
        traffic = check_traffic_policy(
            TrafficPolicy("svc-a", "svc-b", allowed=True), mtls)
        r = score_mesh_risk(cp, mtls, sidecar, traffic)
        self.assertIn("control-plane-api-unencrypted", r.factors)
        self.assertIn("control-plane-rbac-disabled", r.factors)

    def test_mtls_and_sidecar(self):
        cp = ControlPlane("cp1", api_encrypted=True, rbac_enabled=True)
        a = MeshWorkload("a")
        b = MeshWorkload("b")
        mtls = check_mtls(a, b)
        from capri_runtime.service_mesh_security import SidecarPosture
        sidecar = check_sidecar(SidecarPosture())
        traffic = check_traffic_policy(
            TrafficPolicy("svc-a", "svc-b", allowed=True), mtls)
        r = score_mesh_risk(cp, mtls, sidecar, traffic)
        self.assertIn("mtls-not-enabled", r.factors)
        self.assertIn("sidecar-absent", r.factors)

    def test_critical(self):
        cp = ControlPlane("cp1")
        a = MeshWorkload("a")
        b = MeshWorkload("b")
        mtls = check_mtls(a, b)
        from capri_runtime.service_mesh_security import SidecarPosture
        sidecar = check_sidecar(SidecarPosture())
        traffic = check_traffic_policy(
            TrafficPolicy("svc-a", "svc-b", allowed=False), mtls)
        r = score_mesh_risk(cp, mtls, sidecar, traffic)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
