"""Tests for the goal planner."""
from __future__ import annotations

import unittest

from capri_runtime.goal_planner import (
    GoalDecomposer,
    GoalPlan,
    GoalPlannerError,
    PlanStep,
)
from capri_runtime.provenance import verify_chain


def _strategy_linear(goal_id, context):
    return [
        {"description": "ingest source data", "capability": "ingest"},
        {"description": "extract facts", "capability": "extract",
         "dependencies": ["step-0"]},
        {"description": "verify claims", "capability": "verify",
         "dependencies": ["step-1"]},
    ]


class PlanTests(unittest.TestCase):
    def setUp(self) -> None:
        self.planner = GoalDecomposer(_strategy_linear)

    def test_plan_builds_ordered_steps(self) -> None:
        plan = self.planner.plan("research-apple")
        self.assertEqual(plan.goal_id, "research-apple")
        self.assertEqual(len(plan.steps), 3)
        self.assertEqual(plan.step_ids, ("step-0", "step-1", "step-2"))

    def test_capabilities_collected(self) -> None:
        plan = self.planner.plan("g")
        self.assertEqual(plan.capabilities, ("ingest", "extract", "verify"))

    def test_provenance_chain_verifies(self) -> None:
        plan = self.planner.plan("g")
        self.assertTrue(plan.verified())
        self.assertTrue(verify_chain(plan.chain))

    def test_dependencies_recorded(self) -> None:
        plan = self.planner.plan("g")
        self.assertEqual(plan.steps[2].dependencies, ("step-1",))


class DependencyValidationTests(unittest.TestCase):
    def test_forward_dependency_rejected(self) -> None:
        def strategy(goal_id, context):
            return [
                {"description": "a", "capability": "x", "dependencies": ["step-1"]},
                {"description": "b", "capability": "y"},
            ]
        with self.assertRaises(GoalPlannerError):
            GoalDecomposer(strategy).plan("g")

    def test_self_dependency_rejected(self) -> None:
        def strategy(goal_id, context):
            return [
                {"description": "a", "capability": "x", "dependencies": ["step-0"]},
            ]
        with self.assertRaises(GoalPlannerError):
            GoalDecomposer(strategy).plan("g")

    def test_dangling_dependency_rejected(self) -> None:
        def strategy(goal_id, context):
            return [
                {"description": "a", "capability": "x", "dependencies": ["ghost"]},
            ]
        with self.assertRaises(GoalPlannerError):
            GoalDecomposer(strategy).plan("g")

    def test_valid_diamond_dependency(self) -> None:
        def strategy(goal_id, context):
            return [
                {"description": "a", "capability": "x"},
                {"description": "b", "capability": "y", "dependencies": ["step-0"]},
                {"description": "c", "capability": "z", "dependencies": ["step-0"]},
                {"description": "d", "capability": "w",
                 "dependencies": ["step-1", "step-2"]},
            ]
        plan = GoalDecomposer(strategy).plan("g")
        self.assertEqual(len(plan.steps), 4)
        self.assertTrue(plan.verified())


class InputValidationTests(unittest.TestCase):
    def test_duplicate_step_id_rejected(self) -> None:
        def strategy(goal_id, context):
            return [
                {"step_id": "s", "description": "a", "capability": "x"},
                {"step_id": "s", "description": "b", "capability": "y"},
            ]
        with self.assertRaises(GoalPlannerError):
            GoalDecomposer(strategy).plan("g")

    def test_missing_capability_rejected(self) -> None:
        def strategy(goal_id, context):
            return [{"description": "a"}]
        with self.assertRaises(GoalPlannerError):
            GoalDecomposer(strategy).plan("g")

    def test_empty_strategy_result_rejected(self) -> None:
        with self.assertRaises(GoalPlannerError):
            GoalDecomposer(lambda g, c: []).plan("g")

    def test_too_many_steps_rejected(self) -> None:
        def strategy(goal_id, context):
            return [{"description": f"d{i}", "capability": "x"} for i in range(51)]
        with self.assertRaises(GoalPlannerError):
            GoalDecomposer(strategy).plan("g")

    def test_invalid_goal_id(self) -> None:
        with self.assertRaises(GoalPlannerError):
            GoalDecomposer(_strategy_linear).plan("")

    def test_non_callable_strategy(self) -> None:
        with self.assertRaises(GoalPlannerError):
            GoalDecomposer("not-callable")  # type: ignore[arg-type]

    def test_step_description_validated(self) -> None:
        def strategy(goal_id, context):
            return [{"description": "", "capability": "x"}]
        with self.assertRaises(GoalPlannerError):
            GoalDecomposer(strategy).plan("g")


class DataclassTests(unittest.TestCase):
    def test_plan_step_invalid_capability(self) -> None:
        with self.assertRaises(GoalPlannerError):
            PlanStep("s", "desc", "", (), "")

    def test_goal_plan_empty_rejected(self) -> None:
        # Build a minimal chain via the planner, then test the empty case.
        from capri_runtime.provenance import build_chain
        chain = build_chain([{"step_type": "x", "actor": "a", "payload": 1}])
        with self.assertRaises(GoalPlannerError):
            GoalPlan("g", (), chain)


if __name__ == "__main__":
    unittest.main()
