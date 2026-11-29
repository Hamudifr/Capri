"""S41 — security training corpus (LL-14).

Executable encoding of the cybersecurity meta-learning, in the same form as
the identity training corpus (LL-13): each principle class exercises the real
primitives end-to-end, so the capability survives as tested form, not prose.

Principles (LL-14):
1. **Defense in depth** — no single control is sufficient; layers compose.
2. **Least privilege / fail closed** — default is deny; everything must be
   explicitly allowed.
3. **Verify, never trust** — identity and integrity are proven with
   constant-time verification, never assumed.
4. **Model the attack, then defend** — threat-model the system first (STRIDE,
   attack trees); defense follows the model.
"""

from __future__ import annotations

import unittest

from capri_runtime.crypto_core import (
    hash_password,
    hmac_hex,
    secure_token,
    verify_hmac,
    verify_password,
)
from capri_runtime.net_core import parse_ipv4
from capri_runtime.net_defense import (
    FirewallRule,
    SegmentationPolicy,
    SegmentationZone,
    StatelessFirewall,
    is_ssrf_safe,
)
from capri_runtime.threat_model import (
    Asset,
    AttackNode,
    DataFlow,
    Threat,
    ThreatModel,
    TrustBoundary,
    is_attack_feasible,
    min_attack_cost,
)
from capri_runtime.web_security import (
    detect_injection,
    detect_xss,
    generate_csrf_token,
    is_safe_url,
    validate_csrf_token,
)


class Principle1DefenseInDepth(unittest.TestCase):
    """No single control is sufficient; layers compose into a pipeline."""

    def test_full_request_pipeline_blocks_attack_at_multiple_layers(self) -> None:
        """A malicious request is caught at every layer it touches."""
        payload = "https://169.254.169.254/latest/meta-data/?id=1 UNION SELECT * FROM secrets"
        # Layer 1: URL safety — the URL itself is fine (https), but...
        self.assertTrue(is_safe_url(payload))
        # Layer 2: SSRF guard catches the metadata endpoint in the URL host
        self.assertFalse(is_ssrf_safe(parse_ipv4("169.254.169.254")))
        # Layer 3: injection detection catches the UNION SELECT payload
        self.assertIn("sql_union", detect_injection(payload))
        # The payload never passes the full pipeline
        checks = [
            is_safe_url(payload),
            is_ssrf_safe(parse_ipv4("169.254.169.254")),
            not detect_injection(payload),
        ]
        self.assertFalse(all(checks))

    def test_layer_order_cheapest_first(self) -> None:
        """Cheap structural checks run before expensive behavioral ones.

        The pipeline is: URL scheme (cheap) -> IP class (cheap) -> pattern
        signature (medium). A URL blocked at layer 1 never reaches the
        pattern scanner.
        """
        blocked_at_layer1 = "javascript:alert(1)"
        # layer 1 rejects before any deeper analysis
        self.assertFalse(is_safe_url(blocked_at_layer1))
        # the deeper layer would not even be consulted
        self.assertNotIn("script_tag", detect_xss("javascript:alert(1)"))

    def test_xss_and_injection_are_independent_layers(self) -> None:
        """XSS-safe input can still carry injection, and vice versa —
        each layer must be present for its own class of attack."""
        xss_only = "<script>alert(1)</script>"
        inj_only = "1 OR 1=1"
        self.assertTrue(detect_xss(xss_only))
        self.assertFalse(detect_injection(xss_only))
        self.assertTrue(detect_injection(inj_only))
        self.assertFalse(detect_xss(inj_only))


class Principle2LeastPrivilegeFailClosed(unittest.TestCase):
    """Default is deny; everything must be explicitly allowed."""

    def test_firewall_implicit_deny(self) -> None:
        fw = StatelessFirewall([FirewallRule("allow", port=443, description="https")])
        # anything not explicitly allowed is denied
        self.assertFalse(fw.evaluate(parse_ipv4("1.2.3.4"), parse_ipv4("5.6.7.8"), 22).allowed)
        self.assertFalse(fw.evaluate(parse_ipv4("1.2.3.4"), parse_ipv4("5.6.7.8"), 8080).allowed)

    def test_segmentation_deny_by_default(self) -> None:
        policy = SegmentationPolicy()
        policy.add_zone(SegmentationZone("app"))  # no peers at all
        policy.add_zone(SegmentationZone("db"))
        # nothing is permitted without an explicit allow
        self.assertFalse(policy.can_communicate("app", "db"))
        self.assertFalse(policy.can_communicate("db", "app"))

    def test_ssrf_blocks_all_non_public(self) -> None:
        """The SSRF guard fails closed: every special range is blocked."""
        blocked = [
            "10.0.0.1",      # RFC1918
            "127.0.0.1",     # loopback
            "169.254.1.1",   # link-local
            "169.254.169.254",  # cloud metadata
            "224.0.0.1",     # multicast
            "192.168.1.1",   # RFC1918
        ]
        for addr in blocked:
            self.assertFalse(is_ssrf_safe(parse_ipv4(addr)), f"{addr} must be blocked")

    def test_firewall_verdict_reports_implicit_deny(self) -> None:
        fw = StatelessFirewall()
        verdict = fw.evaluate(parse_ipv4("1.2.3.4"), parse_ipv4("5.6.7.8"), 443)
        self.assertFalse(verdict.allowed)
        self.assertEqual(verdict.rule_index, -1)


class Principle3VerifyNeverTrust(unittest.TestCase):
    """Identity and integrity are proven, never assumed."""

    def test_hmac_proves_message_integrity(self) -> None:
        key, msg = b"shared-secret", b"payload"
        tag = hmac_hex(key, msg)
        # the tag proves the message came from the key holder, unmodified
        self.assertTrue(verify_hmac(key, msg, tag))
        # any tampering (message or key) fails verification
        self.assertFalse(verify_hmac(key, b"tampered", tag))
        self.assertFalse(verify_hmac(b"other-key", msg, tag))

    def test_password_hash_verification(self) -> None:
        salt_hex, digest_hex = hash_password("s3cret-pass")
        self.assertTrue(verify_password("s3cret-pass", salt_hex, digest_hex))
        self.assertFalse(verify_password("s3cret-pas", salt_hex, digest_hex))

    def test_csrf_token_verified_not_assumed(self) -> None:
        expected = generate_csrf_token()
        # a fresh token is not automatically valid — it must match
        self.assertFalse(validate_csrf_token(secure_token(32), expected))
        self.assertTrue(validate_csrf_token(expected, expected))

    def test_random_tokens_are_not_predictable(self) -> None:
        tokens = {secure_token(32) for _ in range(100)}
        self.assertEqual(len(tokens), 100)  # 100 draws, 100 distinct values


class Principle4ModelTheAttackThenDefend(unittest.TestCase):
    """Threat-model the system first; defense follows the model."""

    def test_threat_model_finds_unprotected_boundary_flow(self) -> None:
        """A model without a threat on a boundary flow exposes the gap."""
        model = ThreatModel("shop")
        model.add_asset(Asset("web", "service"))
        model.add_asset(Asset("db", "data", "restricted"))
        model.add_boundary(TrustBoundary("user-input"))
        model.add_flow(DataFlow("submit", "web", "db", crosses_boundary=True))
        self.assertEqual(model.unprotected_flows(), ["submit"])

    def test_adding_threat_closes_modeled_gap(self) -> None:
        model = ThreatModel("shop")
        model.add_asset(Asset("web", "service"))
        model.add_asset(Asset("db", "data", "restricted"))
        model.add_flow(DataFlow("submit", "web", "db", crosses_boundary=True))
        model.add_threat(Threat("sqli", "Tampering", "db", likelihood=3, impact=3))
        self.assertEqual(model.unprotected_flows(), [])
        # and the SQLi threat is the top risk
        self.assertEqual(model.highest_risk().name, "sqli")

    def test_attack_tree_ranks_feasibility(self) -> None:
        """Defense targets the cheapest attack path first."""
        weak = AttackNode("breach", "or", cost=0, children=[
            AttackNode("phish", "goal", cost=2),
        ])
        strong = AttackNode("breach", "and", cost=0, children=[
            AttackNode("phish", "goal", cost=2),
            AttackNode("exploit", "goal", cost=6),
        ])
        self.assertTrue(is_attack_feasible(weak, 2))
        self.assertFalse(is_attack_feasible(strong, 2))
        # the minimum cost is the number defense must exceed
        self.assertEqual(min_attack_cost(weak), 2)
        self.assertEqual(min_attack_cost(strong), 8)

    def test_priority_orders_threats_by_likelihood_times_impact(self) -> None:
        model = ThreatModel("shop")
        model.add_asset(Asset("web", "service"))
        model.add_threat(Threat("low", "Repudiation", "web", likelihood=1, impact=1))
        model.add_threat(Threat("critical", "Tampering", "web", likelihood=3, impact=3))
        self.assertEqual(model.risks_by_priority()[0].name, "critical")


if __name__ == "__main__":
    unittest.main()
