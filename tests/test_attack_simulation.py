"""Tests for S100 — breach & attack simulation."""

from __future__ import annotations

import unittest

from capri_runtime.attack_simulation import (
    AttackSimulation,
    AttackStep,
    AttackTechnique,
    Campaign,
    Control,
    SimulationReport,
    StepResult,
)


def make_simulation() -> AttackSimulation:
    technique = AttackTechnique("spear-phish", "phishing", impact="high")
    simulation = AttackSimulation(technique)
    simulation.add_step(AttackStep("step-1", "phishing", "mail-server"))
    simulation.add_control(Control(
        "mail-gateway", "preventive",
        detects=frozenset({"phishing"}),
        prevents=frozenset({"phishing"})))
    return simulation


class TestSimulation(unittest.TestCase):
    def test_prevented(self) -> None:
        simulation = make_simulation().run()
        self.assertFalse(simulation.success)
        self.assertEqual(len(simulation.results), 1)
        self.assertTrue(simulation.results[0].prevented)

    def test_executed_undetected(self) -> None:
        simulation = AttackSimulation(
            AttackTechnique("exploitation", "exploitation"))
        simulation.add_step(AttackStep("step-1", "exploitation", "web-server"))
        simulation.run()
        result: StepResult = simulation.results[0]
        self.assertTrue(result.executed)
        self.assertFalse(result.detected)
        self.assertTrue(simulation.success)

    def test_unmet_prerequisite(self) -> None:
        simulation = AttackSimulation(
            AttackTechnique("lateral", "lateral-movement"))
        simulation.add_step(AttackStep("step-1", "lateral", "db",
                                       prerequisite_satisfied=False))
        simulation.run()
        self.assertFalse(simulation.results[0].executed)
        self.assertFalse(simulation.success)

    def test_detection_coverage(self) -> None:
        simulation = AttackSimulation(
            AttackTechnique("exploit", "exploitation"))
        simulation.add_step(AttackStep("s1", "exploitation", "a"))
        simulation.add_step(AttackStep("s2", "exploitation", "b"))
        simulation.add_control(Control(
            "detector", "detective", detects=frozenset({"exploitation"})))
        simulation.run()
        self.assertEqual(simulation.detection_coverage, 1.0)


class TestCampaign(unittest.TestCase):
    def test_campaign_report(self) -> None:
        campaign = Campaign("q3-bas")
        campaign.add(make_simulation())
        campaign.add(AttackSimulation(
            AttackTechnique("ransomware", "exploitation"))
            .add_step(AttackStep("s1", "exploitation", "file-server"))
            .run())
        report: SimulationReport = campaign.run()
        summary = report.summary()
        self.assertIn("2 simulations", summary)
        self.assertIn("1 succeeded", summary)
        self.assertIn("mail-gateway", report.validated_controls)

    def test_control_efficacy(self) -> None:
        campaign = Campaign("efficacy")
        campaign.add(make_simulation())
        report = campaign.run()
        efficacy = report.control_efficacy
        self.assertEqual(efficacy["mail-gateway"], 1.0)


if __name__ == "__main__":
    unittest.main()
