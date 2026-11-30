"""Tests for S134 SASE / SD-WAN security."""

import unittest

from capri_runtime.sase_security import (
    SASENetwork,
    SASESite,
    AccessPolicy,
    EdgePosture,
    TunnelProfile,
    check_access,
    check_tunnel,
    evaluate_edge_posture,
    score_sase_risk,
)


class TestSASESites(unittest.TestCase):
    def test_create_site(self):
        site = SASESite("branch-1", kind="branch")
        self.assertEqual(site.name, "branch-1")
        self.assertEqual(site.kind, "branch")

    def test_invalid_kind(self):
        from capri_runtime.sase_security import SASESecurityError
        with self.assertRaises(SASESecurityError):
            SASESite("bad", kind="unknown")

    def test_network_add(self):
        network = SASENetwork()
        network.add(SASESite("dc1"))
        self.assertIn("dc1", network.sites)


class TestAccessPolicy(unittest.TestCase):
    def test_allowed(self):
        site = SASESite("dc1", kind="datacenter")
        policy = AccessPolicy("app-tier", "dc1", required_posture=80)
        v = check_access(site, policy, posture_score=90)
        self.assertTrue(v.allowed)
        self.assertEqual(v.reason, "access-granted")

    def test_unauthorized_site(self):
        site = SASESite("dc1", authorized=False)
        policy = AccessPolicy("app-tier", "dc1", required_posture=50)
        v = check_access(site, policy, posture_score=100)
        self.assertFalse(v.allowed)
        self.assertEqual(v.reason, "site-unauthorized")

    def test_posture_below_required(self):
        site = SASESite("dc1")
        policy = AccessPolicy("app-tier", "dc1", required_posture=80)
        v = check_access(site, policy, posture_score=50)
        self.assertFalse(v.allowed)
        self.assertEqual(v.reason, "posture-below-required")

    def test_remote_not_allowed(self):
        site = SASESite("r1", kind="remote")
        policy = AccessPolicy("app-tier", "r1", allow_remote=False)
        v = check_access(site, policy, posture_score=90)
        self.assertFalse(v.allowed)
        self.assertEqual(v.reason, "remote-not-allowed")


class TestEdgePosture(unittest.TestCase):
    def test_strong_posture(self):
        p = EdgePosture("e1", posture_score=90,
                        encryption_enabled=True, patch_level=5)
        v = evaluate_edge_posture(p)
        self.assertTrue(v.healthy)

    def test_encryption_disabled(self):
        p = EdgePosture("e1", posture_score=90,
                        encryption_enabled=False, patch_level=5)
        v = evaluate_edge_posture(p)
        self.assertFalse(v.healthy)
        self.assertIn("encryption-disabled", v.reasons)

    def test_patch_level_low(self):
        p = EdgePosture("e1", posture_score=90,
                        encryption_enabled=True, patch_level=2)
        v = evaluate_edge_posture(p)
        self.assertFalse(v.healthy)
        self.assertIn("patch-below-minimum", v.reasons)

    def test_low_posture(self):
        p = EdgePosture("e1", posture_score=30,
                        encryption_enabled=True, patch_level=5)
        v = evaluate_edge_posture(p)
        self.assertFalse(v.healthy)
        self.assertIn("weak-posture-score", v.reasons)


class TestTunnel(unittest.TestCase):
    def test_safe_tunnel(self):
        t = TunnelProfile("t1", encrypted=True, mutual_auth=True,
                          lifetime_hours=100)
        v = check_tunnel(t)
        self.assertTrue(v.safe)

    def test_no_encryption(self):
        t = TunnelProfile("t1", encrypted=False, mutual_auth=True,
                          lifetime_hours=100)
        v = check_tunnel(t)
        self.assertFalse(v.safe)
        self.assertIn("no-encryption", v.reasons)

    def test_no_mutual_auth(self):
        t = TunnelProfile("t1", encrypted=True, mutual_auth=False,
                          lifetime_hours=100)
        v = check_tunnel(t)
        self.assertFalse(v.safe)
        self.assertIn("no-mutual-auth", v.reasons)

    def test_lifetime_exceeded(self):
        t = TunnelProfile("t1", encrypted=True, mutual_auth=True,
                          lifetime_hours=200)
        v = check_tunnel(t)
        self.assertFalse(v.safe)
        self.assertIn("lifetime-too-long", v.reasons)


class TestRisk(unittest.TestCase):
    def test_clean(self):
        network = SASENetwork()
        network.add(SASESite("dc1", authorized=True))
        r = score_sase_risk(network,
                            [EdgePosture("e1", posture_score=90,
                                          encryption_enabled=True,
                                          patch_level=5)],
                            [TunnelProfile("t", encrypted=True,
                                           mutual_auth=True,
                                           lifetime_hours=50)])
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_unauthorized_site(self):
        network = SASENetwork()
        network.add(SASESite("dc1", authorized=False))
        r = score_sase_risk(network, [], [])
        self.assertGreater(r.score, 0.0)
        self.assertIn("unauthorized-sites", r.factors)

    def test_weak_edge(self):
        network = SASENetwork()
        r = score_sase_risk(network,
                            [EdgePosture("e1", posture_score=20,
                                          encryption_enabled=False,
                                          patch_level=1)],
                            [])
        self.assertIn("weak-edge-posture", r.factors)

    def test_unsafe_tunnels(self):
        network = SASENetwork()
        r = score_sase_risk(network, [],
                            [TunnelProfile("t", encrypted=False,
                                           mutual_auth=False,
                                           lifetime_hours=300)])
        self.assertIn("unsafe-tunnels", r.factors)

    def test_critical(self):
        network = SASENetwork()
        network.add(SASESite("dc1", authorized=False))
        network.add(SASESite("dc2", authorized=False))
        r = score_sase_risk(network,
                            [EdgePosture("e1", posture_score=20,
                                          encryption_enabled=False,
                                          patch_level=1)],
                            [TunnelProfile("t", encrypted=False,
                                           mutual_auth=False,
                                           lifetime_hours=300)])
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
