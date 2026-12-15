"""Tests for S67 — attack-technique modeling."""

from __future__ import annotations

import unittest

from capri_runtime.attack_techniques import (
    MITMDetector,
    Principal,
    PortProbe,
    ScanDetector,
    Session,
    classify_evasion,
    classify_input,
    find_escalation_paths,
    can_escalate,
)


class TestScanDetection(unittest.TestCase):
    def test_scan_detected(self) -> None:
        detector = ScanDetector(threshold=3)
        for port in (22, 80, 443, 8080, 3306):
            detector.observe(PortProbe("10.0.0.5", port, 1.0, "open"))
        self.assertEqual(detector.scan_sources(), ["10.0.0.5"])
        self.assertEqual(detector.scanned_ports("10.0.0.5"),
                         [22, 80, 443, 3306, 8080])

    def test_no_scan(self) -> None:
        detector = ScanDetector(threshold=5)
        detector.observe(PortProbe("10.0.0.5", 80, 1.0, "open"))
        self.assertEqual(detector.scan_sources(), [])


class TestInjection(unittest.TestCase):
    def test_sql_injection(self) -> None:
        verdict = classify_input("' OR 1=1 --")
        self.assertEqual(verdict.kind, "sql")
        self.assertTrue(verdict.matched)

    def test_command_injection(self) -> None:
        verdict = classify_input("foo; rm -rf /")
        self.assertEqual(verdict.kind, "command")

    def test_clean(self) -> None:
        verdict = classify_input("hello world")
        self.assertEqual(verdict.kind, "clean")
        self.assertEqual(verdict.matched, [])


class TestEscalation(unittest.TestCase):
    def test_escalation_paths(self) -> None:
        principals = [
            Principal("alice", frozenset({"read", "priv:admin"})),
            Principal("bob", frozenset({"read"})),
        ]
        paths = find_escalation_paths(principals)
        self.assertEqual([p.principal for p in paths], ["alice"])
        self.assertTrue(paths[0].vertical)

    def test_can_escalate(self) -> None:
        principal = Principal("bob", frozenset({"read"}))
        self.assertTrue(can_escalate(principal, frozenset({"read", "write"})))
        self.assertFalse(can_escalate(principal, frozenset({"read"})))


class TestMITM(unittest.TestCase):
    def test_session_tamper_detected(self) -> None:
        detector = MITMDetector()
        detector.register(Session("bank.example", "fingerprint-A", 100.0))
        self.assertEqual(detector.verify("bank.example", "fingerprint-A", 110.0), "ok")
        self.assertEqual(detector.verify("bank.example", "fingerprint-B", 120.0), "tampered")

    def test_unknown_peer(self) -> None:
        detector = MITMDetector()
        self.assertEqual(detector.verify("ghost", "fp", 1.0), "unknown")


class TestEvasion(unittest.TestCase):
    def test_classify_evasion(self) -> None:
        profile = classify_evasion(["packing", "encryption", "unknown_thing"])
        self.assertTrue(profile.evasive)
        self.assertEqual(len(profile.techniques), 2)

    def test_clean_profile(self) -> None:
        profile = classify_evasion([])
        self.assertFalse(profile.evasive)


if __name__ == "__main__":
    unittest.main()
