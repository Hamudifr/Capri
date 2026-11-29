"""Tests for S49 — attack methodology (kill chain, coverage)."""

from __future__ import annotations

import unittest

from capri_runtime.attack_methodology import (
    KILL_CHAIN_PHASES,
    TECHNIQUES,
    AttackMethodologyError,
    AttackScenario,
    Detection,
    phase_order,
    technique_phase,
    coverage_for_scenario,
    best_detection_for_phase,
)


class TestKillChain(unittest.TestCase):
    def test_phase_order(self) -> None:
        self.assertEqual(phase_order("RECON"), 0)
        self.assertEqual(phase_order("IMPACT"), len(KILL_CHAIN_PHASES) - 1)

    def test_unknown_phase(self) -> None:
        with self.assertRaises(AttackMethodologyError):
            phase_order("ALIENS")

    def test_technique_phase(self) -> None:
        self.assertEqual(technique_phase("phishing"), "INITIAL_ACCESS")
        self.assertEqual(technique_phase("ransomware"), "IMPACT")

    def test_unknown_technique(self) -> None:
        with self.assertRaises(AttackMethodologyError):
            technique_phase("quantum_attack")

    def test_registry_covers_phases(self) -> None:
        self.assertEqual(set(TECHNIQUES.keys()), set(KILL_CHAIN_PHASES))


class TestAttackScenario(unittest.TestCase):
    def test_coherent_chain(self) -> None:
        scenario = AttackScenario("full chain")
        scenario.add_step("active_scanning", 1.0)      # RECON
        scenario.add_step("phishing", 2.0)             # INITIAL_ACCESS
        scenario.add_step("powershell", 3.0)           # EXECUTION
        scenario.add_step("scheduled_task", 4.0)       # PERSISTENCE
        scenario.add_step("ransomware", 5.0)           # IMPACT
        self.assertTrue(scenario.is_coherent())

    def test_incoherent_chain(self) -> None:
        scenario = AttackScenario("broken chain")
        scenario.add_step("exfil_over_c2", 1.0)   # EXFILTRATION (late phase)
        scenario.add_step("active_scanning", 2.0)  # RECON (early phase) — out of order
        self.assertFalse(scenario.is_coherent())

    def test_phases_covered_in_order(self) -> None:
        scenario = AttackScenario("s")
        scenario.add_step("ransomware", 1.0)     # IMPACT
        scenario.add_step("active_scanning", 0.0)  # RECON
        phases = scenario.phases_covered()
        self.assertEqual(phases, ["RECON", "IMPACT"])  # kill-chain order

    def test_first_phase(self) -> None:
        scenario = AttackScenario("s")
        self.assertIsNone(scenario.first_phase())
        scenario.add_step("phishing", 1.0)
        self.assertEqual(scenario.first_phase(), "INITIAL_ACCESS")


class TestCoverage(unittest.TestCase):
    def _detections(self) -> list[Detection]:
        return [
            Detection("RECON", "network_scan_detection"),
            Detection("INITIAL_ACCESS", "phishing_filter"),
            Detection("CREDENTIAL_ACCESS", "brute_force_alert"),
        ]

    def test_coverage_report(self) -> None:
        scenario = AttackScenario("s")
        scenario.add_step("active_scanning", 1.0)   # RECON
        scenario.add_step("phishing", 2.0)           # INITIAL_ACCESS
        scenario.add_step("brute_force", 3.0)        # CREDENTIAL_ACCESS
        report = coverage_for_scenario(scenario, self._detections())
        self.assertEqual(report.covered_phases, ["RECON", "INITIAL_ACCESS", "CREDENTIAL_ACCESS"])
        self.assertEqual(report.uncovered_phases, [])
        self.assertEqual(report.coverage_ratio, 1.0)

    def test_gap_detection(self) -> None:
        scenario = AttackScenario("s")
        scenario.add_step("active_scanning", 1.0)   # RECON (detected)
        scenario.add_step("powershell", 2.0)         # EXECUTION (NOT detected)
        report = coverage_for_scenario(scenario, self._detections())
        self.assertEqual(report.covered_phases, ["RECON"])
        self.assertEqual(report.uncovered_phases, ["EXECUTION"])
        self.assertEqual(report.gaps(), ["EXECUTION"])

    def test_best_detection(self) -> None:
        detections = self._detections()
        self.assertEqual(best_detection_for_phase(detections, "RECON").name, "network_scan_detection")
        self.assertIsNone(best_detection_for_phase(detections, "IMPACT"))


if __name__ == "__main__":
    unittest.main()
