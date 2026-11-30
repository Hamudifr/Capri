"""Tests for S89 — endpoint security / EDR."""

from __future__ import annotations

import unittest

from capri_runtime.endpoint_security import (
    BEHAVIOR_CREDENTIAL_ACCESS,
    BEHAVIOR_INJECTION,
    BehaviorEvent,
    BehaviorVerdict,
    EndpointAssessment,
    EndpointError,
    HookingSignal,
    HookingVerdict,
    PersistenceDetector,
    PersistenceItem,
    PersistenceMechanism,
    Process,
    ProcessTree,
    analyze_behavior,
    detect_hooking,
    score_endpoint,
)


class TestProcessTree(unittest.TestCase):
    def test_path_and_children(self) -> None:
        tree = ProcessTree()
        tree.add(Process(1, "init", 0))
        tree.add(Process(2, "bash", 1))
        tree.add(Process(3, "curl", 2, command_line="curl evil.com"))
        self.assertEqual([p.name for p in tree.path(3)],
                         ["init", "bash", "curl"])
        self.assertEqual([p.name for p in tree.children(2)], ["curl"])

    def test_bad_integrity(self) -> None:
        with self.assertRaises(EndpointError):
            Process(1, "x", integrity="bogus")


class TestPersistence(unittest.TestCase):
    def test_detection(self) -> None:
        det = PersistenceDetector()
        det.add(PersistenceItem(PersistenceMechanism.SCHEDULED_TASK,
                                "schtasks.xml", suspicious=True))
        det.add(PersistenceItem(PersistenceMechanism.REGISTRY,
                                "HKLM\\...\\Run", suspicious=False))
        self.assertTrue(det.has_persistence)
        self.assertEqual(len(det.suspicious_items()), 1)
        self.assertEqual(det.mechanisms(), {PersistenceMechanism.SCHEDULED_TASK})


class TestBehavior(unittest.TestCase):
    def test_injection(self) -> None:
        verdict: BehaviorVerdict = analyze_behavior([
            BehaviorEvent(BEHAVIOR_INJECTION, "evil.exe", severity="high"),
            BehaviorEvent(BEHAVIOR_CREDENTIAL_ACCESS, "evil.exe",
                          severity="critical"),
        ])
        self.assertTrue(verdict.malicious)
        self.assertGreaterEqual(verdict.score, 50.0)

    def test_clean_process(self) -> None:
        verdict = analyze_behavior([
            BehaviorEvent("network", "chrome.exe", severity="low"),
        ])
        self.assertFalse(verdict.malicious)

    def test_suspicious_parent(self) -> None:
        tree = ProcessTree()
        tree.add(Process(1, "cmd.exe", 0))
        tree.add(Process(2, "powershell.exe", 1))
        verdict = analyze_behavior(
            [BehaviorEvent("spawn", "powershell.exe", severity="low")],
            tree=tree)
        self.assertTrue(any("suspicious-parent" in r for r in verdict.reasons))


class TestHooking(unittest.TestCase):
    def test_dll_injection(self) -> None:
        verdict: HookingVerdict = detect_hooking([
            HookingSignal("dll-injection", "chrome.exe"),
        ])
        self.assertTrue(verdict.hooked)

    def test_sensitive_api_hook(self) -> None:
        verdict = detect_hooking([
            HookingSignal("api-hook", "NtOpenProcess"),
        ])
        self.assertTrue(verdict.hooked)
        self.assertIn("api-hook:NtOpenProcess", verdict.signals)

    def test_benign_signal(self) -> None:
        verdict = detect_hooking([
            HookingSignal("api-hook", "SomeBenignApi"),
        ])
        self.assertFalse(verdict.hooked)


class TestEndpointAssessment(unittest.TestCase):
    def test_score(self) -> None:
        behavior = analyze_behavior([
            BehaviorEvent(BEHAVIOR_INJECTION, "x", severity="high"),
        ])
        persistence = PersistenceDetector()
        persistence.add(PersistenceItem(PersistenceMechanism.SERVICE,
                                        "svc.xml", suspicious=True))
        hooking = detect_hooking([HookingSignal("dll-injection", "x")])
        assessment: EndpointAssessment = score_endpoint(
            "host-1", behavior, persistence, hooking)
        self.assertEqual(assessment.hostname, "host-1")
        self.assertGreaterEqual(assessment.risk_score, 50.0)
        self.assertIn("persistence", assessment.factors)
        self.assertIn("hooking", assessment.factors)


if __name__ == "__main__":
    unittest.main()
