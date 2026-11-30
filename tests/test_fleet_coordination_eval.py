"""Tests for coordination evaluation (capri_runtime/fleet_coordination_eval.py).

Covers the training loop made observable: cold (untrained) vs warm (trained)
measurement, the count-backed learning rate, the agent-aware verifier, the
failure breakdown, and report validation.
"""
from __future__ import annotations

import unittest

from capri_runtime.fleet_coordination import default_fleet, StepSpec
from capri_runtime.fleet_coordination_eval import (
    CoordinationEvalCase,
    CoordinationEvalError,
    CoordinationEvalReport,
    FleetCoordinatorEvaluator,
)
from capri_runtime.proof import PARTIAL, REFUTED, VERIFIED
from capri_runtime.swarm_learning import SwarmSkillLedger


def _case(*, behaviour, steps=None):
    steps = steps or (StepSpec("build", "build it", "build"),)
    return CoordinationEvalCase(
        case_id="c1", steps=steps, verifier_behaviour=behaviour)


class FleetCoordinatorEvaluatorTests(unittest.TestCase):
    def test_learning_rate_is_positive_when_skill_helps(self) -> None:
        # Two build steps. Amalfi verifies; every other build agent refutes.
        # Cold (rotation) cycles to a bad agent on one step -> goal partial.
        # Warm (skill-locked) routes both steps to Amalfi -> goal verified.
        case = _case(
            behaviour={"build": REFUTED, "amalfi": VERIFIED},
            steps=(
                StepSpec("b1", "build one", "build"),
                StepSpec("b2", "build two", "build"),
            ),
        )
        ledger = SwarmSkillLedger()
        report = FleetCoordinatorEvaluator(
            default_fleet(), skill_ledger=ledger).run([case])
        self.assertEqual(report.cases_run, 1)
        self.assertEqual(report.cold_goal_verified_rate, 0.0)
        self.assertEqual(report.goal_verified_rate, 1.0)
        self.assertEqual(report.learning_rate, 1.0)
        self.assertEqual(report.step_verified_rate, 1.0)

    def test_no_ledger_means_no_learning_rate(self) -> None:
        case = _case(behaviour={"build": VERIFIED})
        report = FleetCoordinatorEvaluator(default_fleet()).run([case])
        self.assertIsNone(report.learning_rate)
        # Without a ledger the warm state is the cold measurement.
        self.assertEqual(
            report.goal_verified_rate, report.cold_goal_verified_rate)

    def test_agent_aware_verifier_overrides_capability(self) -> None:
        # Capability 'build' is REFUTED, but agent 'amalfi' is VERIFIED.
        # Routing to Amalfi must verify despite the capability-level refute.
        case = _case(behaviour={"build": REFUTED, "amalfi": VERIFIED})
        ledger = SwarmSkillLedger()
        # Seed Amalfi's skill so warm routing targets it.
        ledger.record("amalfi", "build", verified=True, confidence=0.9)
        report = FleetCoordinatorEvaluator(
            default_fleet(), skill_ledger=ledger).run([case])
        self.assertEqual(report.goal_verified_rate, 1.0)

    def test_failure_breakdown_counts_refuted(self) -> None:
        # A refuted capability records a refuted failure, not a verified step.
        case = _case(behaviour={"build": REFUTED})
        report = FleetCoordinatorEvaluator(default_fleet()).run([case])
        self.assertEqual(report.failures["refuted"], 1)
        self.assertEqual(report.goal_verified_rate, 0.0)

    def test_partial_outcome_counted_in_failures(self) -> None:
        case = _case(behaviour={"build": PARTIAL})
        report = FleetCoordinatorEvaluator(default_fleet()).run([case])
        self.assertEqual(report.failures["partial"], 1)
        self.assertEqual(report.goal_verified_rate, 0.0)

    def test_report_validation_rejects_out_of_range(self) -> None:
        with self.assertRaises(CoordinationEvalError):
            CoordinationEvalReport(
                cases_run=1, goal_verified_rate=1.5, step_verified_rate=0.5,
                failures={}, cold_goal_verified_rate=0.5,
                learning_rate=None, baseline_delta=None,
            )

    def test_case_requires_non_empty_steps(self) -> None:
        with self.assertRaises(CoordinationEvalError):
            CoordinationEvalCase("c", steps=(), verifier_behaviour={})

    def test_case_rejects_bad_status(self) -> None:
        with self.assertRaises(CoordinationEvalError):
            CoordinationEvalCase(
                "c", steps=(StepSpec("s", "d", "build"),),
                verifier_behaviour={"build": "bogus"})


if __name__ == "__main__":
    unittest.main()
