"""Tests for S151 VPN / tunnel-protocol security."""

import unittest

from capri_runtime.vpn_security import (
    EndpointPosture,
    VPNProtocol,
    VPNSecurityError,
    VPNTunnel,
    check_endpoint,
    check_key_exchange,
    check_split_tunnel,
    check_tunnel_auth,
    score_vpn_risk,
)


class TestProtocol(unittest.TestCase):
    def test_wireguard(self):
        p = VPNProtocol(protocol="wireguard")
        self.assertTrue(p.modern)

    def test_legacy(self):
        p = VPNProtocol(protocol="pptp")
        self.assertFalse(p.modern)

    def test_invalid_protocol(self):
        with self.assertRaises(VPNSecurityError):
            VPNProtocol(protocol="ppp")


class TestTunnelAuth(unittest.TestCase):
    def test_certificate_auth(self):
        t = VPNTunnel("t1", auth_method="certificate",
                      endpoint_a="a", endpoint_b="b")
        v = check_tunnel_auth(t)
        self.assertTrue(v.secure)

    def test_ipsec_psk(self):
        t = VPNTunnel("t1", protocol=VPNProtocol(protocol="ipsec"),
                      auth_method="psk", endpoint_a="a", endpoint_b="b")
        v = check_tunnel_auth(t)
        self.assertFalse(v.secure)
        self.assertIn("ipsec-psk-weak-auth", v.reasons)

    def test_missing_endpoint(self):
        t = VPNTunnel("t1", auth_method="certificate")
        v = check_tunnel_auth(t)
        self.assertIn("missing-endpoint", v.reasons)


class TestKeyExchange(unittest.TestCase):
    def test_secure(self):
        p = VPNProtocol(protocol="wireguard")
        v = check_key_exchange(p, rekey_hours=8.0, pfs_enabled=True)
        self.assertTrue(v.secure)

    def test_pfs_disabled(self):
        p = VPNProtocol(protocol="ipsec")
        v = check_key_exchange(p, rekey_hours=8.0, pfs_enabled=False)
        self.assertIn("pfs-disabled", v.reasons)

    def test_rekey_too_long(self):
        p = VPNProtocol(protocol="wireguard")
        v = check_key_exchange(p, rekey_hours=48.0, pfs_enabled=True)
        self.assertIn("rekey-interval-too-long", v.reasons)


class TestEndpoint(unittest.TestCase):
    def test_healthy(self):
        p = EndpointPosture(client_patched=True, gateway_patched=True,
                            mfa_enforced=True)
        v = check_endpoint(p)
        self.assertTrue(v.healthy)

    def test_unpatched(self):
        v = check_endpoint(EndpointPosture())
        self.assertIn("client-unpatched", v.reasons)
        self.assertIn("gateway-unpatched", v.reasons)
        self.assertIn("no-mfa", v.reasons)


class TestSplitTunnel(unittest.TestCase):
    def test_full_tunnel(self):
        v = check_split_tunnel(split_enabled=False)
        self.assertTrue(v.safe)

    def test_sensitive_local(self):
        v = check_split_tunnel(split_enabled=True,
                               sensitive_routes_remote=True)
        self.assertIn("sensitive-traffic-local", v.reasons)


class TestRisk(unittest.TestCase):
    def test_clean(self):
        t = VPNTunnel("t1", protocol=VPNProtocol(protocol="wireguard"),
                      auth_method="certificate", endpoint_a="a",
                      endpoint_b="b")
        auth = check_tunnel_auth(t)
        kx = check_key_exchange(t.protocol, rekey_hours=8.0,
                                pfs_enabled=True)
        ep = check_endpoint(
            EndpointPosture(client_patched=True, gateway_patched=True,
                            mfa_enforced=True))
        split = check_split_tunnel(split_enabled=False)
        r = score_vpn_risk(t, auth, kx, ep, split)
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_legacy_protocol(self):
        t = VPNTunnel("t1", protocol=VPNProtocol(protocol="pptp"),
                      auth_method="psk", endpoint_a="a", endpoint_b="b")
        auth = check_tunnel_auth(t)
        kx = check_key_exchange(t.protocol, rekey_hours=8.0,
                                pfs_enabled=True)
        ep = check_endpoint(
            EndpointPosture(client_patched=True, gateway_patched=True,
                            mfa_enforced=True))
        split = check_split_tunnel(split_enabled=False)
        r = score_vpn_risk(t, auth, kx, ep, split)
        self.assertIn("legacy-protocol", r.factors)

    def test_bad_key_exchange(self):
        t = VPNTunnel("t1", protocol=VPNProtocol(protocol="ipsec"),
                      auth_method="certificate", endpoint_a="a",
                      endpoint_b="b")
        auth = check_tunnel_auth(t)
        kx = check_key_exchange(t.protocol, rekey_hours=48.0,
                                pfs_enabled=False)
        ep = check_endpoint(
            EndpointPosture(client_patched=True, gateway_patched=True,
                            mfa_enforced=True))
        split = check_split_tunnel(split_enabled=False)
        r = score_vpn_risk(t, auth, kx, ep, split)
        self.assertIn("pfs-disabled", r.factors)

    def test_critical(self):
        t = VPNTunnel("t1", protocol=VPNProtocol(protocol="pptp"),
                      auth_method="psk")
        auth = check_tunnel_auth(t)
        kx = check_key_exchange(t.protocol, rekey_hours=48.0,
                                pfs_enabled=False)
        ep = check_endpoint(EndpointPosture())
        split = check_split_tunnel(split_enabled=True,
                                   sensitive_routes_remote=True)
        r = score_vpn_risk(t, auth, kx, ep, split)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
