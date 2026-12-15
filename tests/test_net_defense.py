"""Tests for S40 — network defense (capri_runtime.net_defense)."""

from __future__ import annotations

import unittest

from capri_runtime.net_defense import (
    DefenseError,
    FirewallRule,
    PortScanAlert,
    PortScanDetector,
    SegmentationPolicy,
    SegmentationZone,
    StatelessFirewall,
    check_ssrf_target,
    is_ssrf_safe,
)
from capri_runtime.net_core import parse_ipv4


class TestFirewall(unittest.TestCase):
    def _firewall(self) -> StatelessFirewall:
        fw = StatelessFirewall()
        fw.add_rule(FirewallRule("allow", source_cidr="10.0.0.0/8", description="trusted LAN"))
        fw.add_rule(FirewallRule("deny", dest_cidr="192.168.0.0/16", description="block LAN dest"))
        return fw

    def test_allow_rule_matches(self) -> None:
        fw = self._firewall()
        v = fw.evaluate(parse_ipv4("10.1.2.3"), parse_ipv4("8.8.8.8"), 443)
        self.assertTrue(v.allowed)
        self.assertEqual(v.rule_description, "trusted LAN")

    def test_deny_rule_matches(self) -> None:
        fw = self._firewall()
        # Untrusted source (outside 10/8) so the allow rule does not match
        # first — first-match-wins means the deny rule then applies.
        v = fw.evaluate(parse_ipv4("203.0.113.5"), parse_ipv4("192.168.1.1"), 22)
        self.assertFalse(v.allowed)
        self.assertEqual(v.rule_description, "block LAN dest")

    def test_implicit_deny(self) -> None:
        fw = self._firewall()
        v = fw.evaluate(parse_ipv4("203.0.113.5"), parse_ipv4("8.8.8.8"), 443)
        self.assertFalse(v.allowed)
        self.assertEqual(v.rule_index, -1)
        self.assertIn("deny-all", v.rule_description)

    def test_port_condition(self) -> None:
        fw = StatelessFirewall([FirewallRule("allow", port=443, description="https")])
        self.assertTrue(fw.evaluate(parse_ipv4("1.2.3.4"), parse_ipv4("5.6.7.8"), 443).allowed)
        self.assertFalse(fw.evaluate(parse_ipv4("1.2.3.4"), parse_ipv4("5.6.7.8"), 8080).allowed)

    def test_invalid_rule_rejected(self) -> None:
        with self.assertRaises(DefenseError):
            FirewallRule("drop")
        with self.assertRaises(DefenseError):
            FirewallRule("allow", port=70000)


class TestSSRFGuard(unittest.TestCase):
    def test_public_ip_safe(self) -> None:
        self.assertTrue(is_ssrf_safe(parse_ipv4("93.184.216.34")))

    def test_private_blocked(self) -> None:
        report = check_ssrf_target(parse_ipv4("10.0.0.1"))
        self.assertFalse(report.safe)
        self.assertIn("private/RFC1918 range", report.reasons)

    def test_loopback_blocked(self) -> None:
        self.assertFalse(is_ssrf_safe(parse_ipv4("127.0.0.1")))

    def test_metadata_blocked(self) -> None:
        # AWS/Azure/GCP metadata endpoint
        self.assertFalse(is_ssrf_safe(parse_ipv4("169.254.169.254")))
        report = check_ssrf_target(parse_ipv4("169.254.169.254"))
        self.assertIn("cloud metadata endpoint", report.reasons)

    def test_link_local_blocked(self) -> None:
        self.assertFalse(is_ssrf_safe(parse_ipv4("169.254.10.20")))

    def test_multicast_blocked(self) -> None:
        self.assertFalse(is_ssrf_safe(parse_ipv4("224.0.0.1")))


class TestPortScanDetection(unittest.TestCase):
    def test_below_threshold_no_alert(self) -> None:
        detector = PortScanDetector(threshold=5)
        for port in range(5):
            detector.record_attempt("10.0.0.1", port)
        self.assertFalse(detector.is_scanning("10.0.0.1"))
        self.assertEqual(detector.alerts(), [])

    def test_above_threshold_alerts(self) -> None:
        detector = PortScanDetector(threshold=5)
        for port in range(6):
            detector.record_attempt("10.0.0.1", port)
        self.assertTrue(detector.is_scanning("10.0.0.1"))
        alerts = detector.alerts()
        self.assertEqual(len(alerts), 1)
        self.assertIsInstance(alerts[0], PortScanAlert)
        self.assertEqual(alerts[0].attempts, 6)

    def test_distinct_ports_counted(self) -> None:
        detector = PortScanDetector(threshold=2)
        detector.record_attempt("h", 1)
        detector.record_attempt("h", 1)  # duplicate — not a new port
        detector.record_attempt("h", 2)
        detector.record_attempt("h", 3)
        self.assertTrue(detector.is_scanning("h"))

    def test_reset_clears(self) -> None:
        detector = PortScanDetector(threshold=1)
        detector.record_attempt("h", 1)
        detector.record_attempt("h", 2)
        detector.reset()
        self.assertFalse(detector.is_scanning("h"))

    def test_invalid_port_rejected(self) -> None:
        detector = PortScanDetector()
        with self.assertRaises(DefenseError):
            detector.record_attempt("h", 99999)


class TestSegmentation(unittest.TestCase):
    def _policy(self) -> SegmentationPolicy:
        policy = SegmentationPolicy()
        policy.add_zone(SegmentationZone("public", frozenset({"app"})))
        policy.add_zone(SegmentationZone("app", frozenset({"db"})))
        policy.add_zone(SegmentationZone("db", frozenset()))  # no peers
        return policy

    def test_allowed_communication(self) -> None:
        policy = self._policy()
        self.assertTrue(policy.can_communicate("public", "app"))
        self.assertTrue(policy.can_communicate("app", "db"))

    def test_deny_by_default(self) -> None:
        policy = self._policy()
        self.assertFalse(policy.can_communicate("db", "app"))
        self.assertFalse(policy.can_communicate("public", "db"))

    def test_unknown_zone_rejected(self) -> None:
        policy = self._policy()
        with self.assertRaises(DefenseError):
            policy.can_communicate("ghost", "app")

    def test_duplicate_zone_rejected(self) -> None:
        policy = SegmentationPolicy()
        policy.add_zone(SegmentationZone("a"))
        with self.assertRaises(DefenseError):
            policy.add_zone(SegmentationZone("a"))

    def test_violations_lists_denied_pairs(self) -> None:
        policy = self._policy()
        violations = policy.violations()
        self.assertIn(("db", "app"), violations)
        self.assertIn(("public", "db"), violations)
        self.assertNotIn(("public", "app"), violations)  # allowed


if __name__ == "__main__":
    unittest.main()
