"""Tests for capri_runtime.plan_acceptance - deterministic plan acceptance."""
from __future__ import annotations

import unittest

from capri_runtime.goal_planner import GoalDecomposer, GoalPlan
from capri_runtime.plan_acceptance import (
    CAPABILITY,
    CONSTRAINTS,
    LOGICAL,
    RESOURCE,
    STRUCTURAL,
    TEMPORAL,
    AcceptanceReport,
    ConstraintCheck,
    PlanAcceptanceError,
    PlanProfile,
    PlanRequirements,
    verify_plan_acceptance,
)


def _plan(steps=None):
    if steps is None:
        steps = [
            {"description": "fetch data", "capability": "source_adapters"},
            {"description": "analyze", "capability": "forecasting",
             "dependencies": ["step-0"]},
        ]

    def strategy(goal_id, context):
        return steps

    return GoalDecomposer(strategy).plan("goal-1")


def _reqs(**kw):
    base = dict(
        goal_id="goal-1",
        required_resources={"api_key"},
        required_predicates={"verified"},
        required_capabilities={"source_adapters", "forecasting"},
        time_budget=10.0,
    )
    base.update(kw)
    return PlanRequirements(**base)


def _profile(**kw):
    base = dict(
        resources={"api_key"},
        predicates={"verified"},
        capabilities={"source_adapters", "forecasting"},
        estimated_time=5.0,
    )
    base.update(kw)
    return PlanProfile(**base)


class PlanRequirementsValidationTests(unittest.TestCase):

    def test_valid_requirements(self) -> None:
        r = _reqs()
        self.assertEqual(r.goal_id, "goal-1")
        self.assertIn("api_key", r.required_resources)

    def test_invalid_goal_id_rejected(self) -> None:
        with self.assertRaises(PlanAcceptanceError):
            _reqs(goal_id="")

    def test_invalid_time_budget_rejected(self) -> None:
        with self.assertRaises(PlanAcceptanceError):
            _reqs(time_budget=-1.0)
        with self.assertRaises(PlanAcceptanceError):
            _reqs(time_budget="ten")

    def test_invalid_resource_name_rejected(self) -> None:
        with self.assertRaises(PlanAcceptanceError):
            _reqs(required_resources={"x" * 200})

    def test_too_many_resources_rejected(self) -> None:
        with self.assertRaises(PlanAcceptanceError):
            _reqs(required_resources=set(f"r{i}" for i in range(80)))


class PlanProfileValidationTests(unittest.TestCase):

    def test_valid_profile(self) -> None:
        p = _profile()
        self.assertIn("api_key", p.resources)

    def test_invalid_estimated_time_rejected(self) -> None:
        with self.assertRaises(PlanAcceptanceError):
            _profile(estimated_time=-1.0)

    def test_string_normalized_to_singleton(self) -> None:
        p = PlanProfile(resources="api_key")
        self.assertEqual(p.resources, frozenset({"api_key"}))


class ConstraintCheckValidationTests(unittest.TestCase):

    def test_invalid_constraint_rejected(self) -> None:
        with self.assertRaises(PlanAcceptanceError):
            ConstraintCheck(constraint="bogus", passed=True, detail="")

    def test_valid_check(self) -> None:
        c = ConstraintCheck(constraint=RESOURCE, passed=True, detail="ok")
        self.assertTrue(c.passed)


class VerifyPlanAcceptanceTests(unittest.TestCase):

    def test_fully_satisfying_plan_accepted(self) -> None:
        rep = verify_plan_acceptance(_plan(), _profile(), _reqs())
        self.assertTrue(rep.accepted)
        self.assertEqual(rep.failed_constraints, ())
        self.assertTrue(rep.certified)

    def test_missing_resource_rejected(self) -> None:
        rep = verify_plan_acceptance(_plan(), _profile(resources=set()), _reqs())
        self.assertFalse(rep.accepted)
        self.assertIn(RESOURCE, rep.failed_constraints)

    def test_missing_predicate_rejected(self) -> None:
        rep = verify_plan_acceptance(_plan(), _profile(predicates=set()), _reqs())
        self.assertFalse(rep.accepted)
        self.assertIn(LOGICAL, rep.failed_constraints)

    def test_missing_capability_rejected(self) -> None:
        rep = verify_plan_acceptance(
            _plan(), _profile(capabilities={"source_adapters"}), _reqs())
        self.assertFalse(rep.accepted)
        self.assertIn(CAPABILITY, rep.failed_constraints)

    def test_over_budget_rejected(self) -> None:
        rep = verify_plan_acceptance(
            _plan(), _profile(estimated_time=15.0), _reqs())
        self.assertFalse(rep.accepted)
        self.assertIn(TEMPORAL, rep.failed_constraints)

    def test_at_budget_accepted(self) -> None:
        rep = verify_plan_acceptance(
            _plan(), _profile(estimated_time=10.0), _reqs())
        self.assertTrue(rep.accepted)

    def test_multiple_failures_reported(self) -> None:
        rep = verify_plan_acceptance(
            _plan(),
            _profile(resources=set(), predicates=set(), estimated_time=20.0),
            _reqs())
        self.assertFalse(rep.accepted)
        failed = set(rep.failed_constraints)
        self.assertEqual(failed, {RESOURCE, LOGICAL, TEMPORAL})

    def test_structural_check_present(self) -> None:
        rep = verify_plan_acceptance(_plan(), _profile(), _reqs())
        self.assertIn(STRUCTURAL, [c.constraint for c in rep.checks])

    def test_all_constraints_checked(self) -> None:
        rep = verify_plan_acceptance(_plan(), _profile(), _reqs())
        checked = {c.constraint for c in rep.checks}
        self.assertEqual(checked, set(CONSTRAINTS))

    def test_certificate_verifies(self) -> None:
        rep = verify_plan_acceptance(_plan(), _profile(), _reqs())
        self.assertTrue(rep.certified)

    def test_invalid_plan_type_rejected(self) -> None:
        with self.assertRaises(PlanAcceptanceError):
            verify_plan_acceptance("not-a-plan", _profile(), _reqs())

    def test_invalid_profile_type_rejected(self) -> None:
        with self.assertRaises(PlanAcceptanceError):
            verify_plan_acceptance(_plan(), "not-a-profile", _reqs())

    def test_invalid_requirements_type_rejected(self) -> None:
        with self.assertRaises(PlanAcceptanceError):
            verify_plan_acceptance(_plan(), _profile(), "not-reqs")


class AcceptanceReportValidationTests(unittest.TestCase):

    def test_invalid_report_rejected(self) -> None:
        with self.assertRaises(PlanAcceptanceError):
            AcceptanceReport(goal_id="g", checks=(), chain=None, accepted=True)


if __name__ == "__main__":
    unittest.main()
