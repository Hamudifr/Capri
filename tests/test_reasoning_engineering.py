import unittest

from capri_runtime.reasoning_engineering import (
    PlanningConfig, ReasoningConfig, ReasoningEngineeringError,
    ReasoningOperation, check_planning, check_reasoning, score_reasoning_risk,
)


def _reasoning(**over):
    base = dict(config_id="rea-1", decomposition_enabled=True,
                search_configured=True, verification_enabled=True,
                step_budget_set=True)
    base.update(over)
    return ReasoningConfig(**base)


def _planning(**over):
    base = dict(config_id="plan-1", goal_formulated=True,
                actions_enumerated=True, preconditions_checked=True,
                plan_verified=True)
    base.update(over)
    return PlanningConfig(**base)


def _op(reasoning, planning, **over):
    base = dict(operation_id="op-1", reasoning=reasoning, planning=planning,
                trace_recorded=True, conclusion_validated=True)
    base.update(over)
    return ReasoningOperation(**base)


class TestS236ReasoningEngineering(unittest.TestCase):

    def test_check_reasoning_pass(self):
        self.assertTrue(check_reasoning(_reasoning()).safe)

    def test_check_reasoning_fail_decomposition(self):
        v = check_reasoning(_reasoning(decomposition_enabled=False))
        self.assertFalse(v.safe)
        self.assertIn("decomposition-disabled", v.reasons)

    def test_check_reasoning_fail_search(self):
        v = check_reasoning(_reasoning(search_configured=False))
        self.assertIn("search-unconfigured", v.reasons)

    def test_check_reasoning_fail_verification(self):
        v = check_reasoning(_reasoning(verification_enabled=False))
        self.assertIn("verification-disabled", v.reasons)

    def test_check_reasoning_fail_budget(self):
        v = check_reasoning(_reasoning(step_budget_set=False))
        self.assertIn("step-budget-unset", v.reasons)

    def test_check_planning_pass(self):
        self.assertTrue(check_planning(_planning()).safe)

    def test_check_planning_fail_goal(self):
        v = check_planning(_planning(goal_formulated=False))
        self.assertFalse(v.safe)
        self.assertIn("goal-unformulated", v.reasons)

    def test_check_planning_fail_actions(self):
        v = check_planning(_planning(actions_enumerated=False))
        self.assertIn("actions-unenumerated", v.reasons)

    def test_check_planning_fail_preconditions(self):
        v = check_planning(_planning(preconditions_checked=False))
        self.assertIn("preconditions-unchecked", v.reasons)

    def test_check_planning_fail_verified(self):
        v = check_planning(_planning(plan_verified=False))
        self.assertIn("plan-unverified", v.reasons)

    def test_score_low_clean(self):
        risk = score_reasoning_risk(_op(_reasoning(), _planning()),
                                    check_reasoning(_reasoning()),
                                    check_planning(_planning()))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_invalid_conclusion_critical(self):
        risk = score_reasoning_risk(_op(_reasoning(), _planning()),
                                    check_reasoning(_reasoning()),
                                    check_planning(_planning()),
                                    invalid_conclusion=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("invalid-conclusion", risk.factors)

    def test_score_reasoning_reason_weight(self):
        v = check_reasoning(_reasoning(step_budget_set=False))
        risk = score_reasoning_risk(_op(_reasoning(step_budget_set=False),
                                        _planning()),
                                    v, check_planning(_planning()))
        self.assertIn("step-budget-unset", risk.factors)

    def test_score_planning_reason_weight(self):
        v = check_planning(_planning(plan_verified=False))
        risk = score_reasoning_risk(_op(_reasoning(), _planning(plan_verified=False)),
                                    check_reasoning(_reasoning()), v)
        self.assertIn("plan-unverified", risk.factors)

    def test_score_trace_unrecorded(self):
        risk = score_reasoning_risk(_op(_reasoning(), _planning(), trace_recorded=False),
                                    check_reasoning(_reasoning()),
                                    check_planning(_planning()))
        self.assertIn("trace-unrecorded", risk.factors)

    def test_score_conclusion_unvalidated(self):
        risk = score_reasoning_risk(_op(_reasoning(), _planning(), conclusion_validated=False),
                                    check_reasoning(_reasoning()),
                                    check_planning(_planning()))
        self.assertIn("conclusion-unvalidated", risk.factors)

    def test_score_capped(self):
        risk = score_reasoning_risk(
            _op(_reasoning(decomposition_enabled=False, search_configured=False,
                           verification_enabled=False, step_budget_set=False),
                _planning(goal_formulated=False, actions_enumerated=False,
                          preconditions_checked=False, plan_verified=False),
                trace_recorded=False, conclusion_validated=False),
            check_reasoning(_reasoning(decomposition_enabled=False,
                                       search_configured=False,
                                       verification_enabled=False,
                                       step_budget_set=False)),
            check_planning(_planning(goal_formulated=False, actions_enumerated=False,
                                     preconditions_checked=False,
                                     plan_verified=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_config_id(self):
        with self.assertRaises(ReasoningEngineeringError):
            ReasoningConfig(config_id="", decomposition_enabled=True,
                            search_configured=True, verification_enabled=True,
                            step_budget_set=True)

    # ---- contradiction detection (reasoning soundness) ----
    # A config that claims a verification/validation result without the work
    # it depends on is an active false claim, not a mere omission. These
    # regression tests pin that the checker flags the contradiction and the
    # scorer weights it above a plain missing-flag reason.

    def test_plan_verified_without_preconditions_is_contradiction(self):
        v = check_planning(_planning(preconditions_checked=False))
        self.assertFalse(v.safe)
        self.assertIn("preconditions-unchecked", v.reasons)
        self.assertIn("contradiction:verification-claim-without-preconditions",
                      v.reasons)

    def test_plan_verified_without_actions_is_contradiction(self):
        v = check_planning(_planning(actions_enumerated=False))
        self.assertIn("contradiction:verification-claim-without-actions",
                      v.reasons)

    def test_plan_verified_without_goal_is_contradiction(self):
        v = check_planning(_planning(goal_formulated=False))
        self.assertIn("contradiction:verification-claim-without-goal",
                      v.reasons)

    def test_no_contradiction_when_plan_not_verified(self):
        # plan_verified=False makes no false claim, so no contradiction
        # reason is emitted even with other prerequisites off.
        v = check_planning(_planning(plan_verified=False,
                                     actions_enumerated=False))
        self.assertIn("plan-unverified", v.reasons)
        self.assertIn("actions-unenumerated", v.reasons)
        self.assertFalse(any(r.startswith("contradiction:") for r in v.reasons))

    def test_contradiction_outweighs_omission(self):
        # Same two missing prerequisites; with plan_verified=True the
        # contradiction pushes the score higher than the plain-omission
        # case (plan_verified=False), where no contradiction is claimed.
        with_claim = score_reasoning_risk(
            _op(_reasoning(), _planning(actions_enumerated=False,
                                        preconditions_checked=False)),
            check_reasoning(_reasoning()),
            check_planning(_planning(actions_enumerated=False,
                                     preconditions_checked=False)))
        without_claim = score_reasoning_risk(
            _op(_reasoning(), _planning(plan_verified=False,
                                        actions_enumerated=False,
                                        preconditions_checked=False)),
            check_reasoning(_reasoning()),
            check_planning(_planning(plan_verified=False,
                                     actions_enumerated=False,
                                     preconditions_checked=False)))
        self.assertGreater(with_claim.score, without_claim.score)
        self.assertTrue(any("contradiction:" in f for f in with_claim.factors))

    def test_validated_conclusion_without_verification_is_contradiction(self):
        # conclusion_validated=True on a config with verification disabled.
        rc = _reasoning(verification_enabled=False)
        risk = score_reasoning_risk(
            _op(rc, _planning(), conclusion_validated=True),
            check_reasoning(rc), check_planning(_planning()))
        self.assertIn(
            "contradiction:validated-conclusion-without-verification",
            risk.factors)


class TestS236ActionSequencing(unittest.TestCase):
    """Action-dependency sequencing: cycles and dangling references."""

    def test_no_dependencies_passes(self):
        self.assertTrue(check_planning(_planning()).safe)

    def test_linear_chain_passes(self):
        # Every action is a key; leaves map to an empty tuple.
        plan = _planning(action_dependencies={
            "a": (), "b": ("a",), "c": ("b",)})
        v = check_planning(plan)
        self.assertTrue(v.safe, v.reasons)

    def test_self_loop_is_cycle(self):
        plan = _planning(action_dependencies={"a": ("a",)})
        v = check_planning(plan)
        self.assertFalse(v.safe)
        self.assertTrue(any("dependency-cycle" in r for r in v.reasons))
        self.assertTrue(any(r.startswith("contradiction:") for r in v.reasons))

    def test_two_node_cycle_is_detected(self):
        plan = _planning(action_dependencies={"a": ("b",), "b": ("a",)})
        v = check_planning(plan)
        self.assertFalse(v.safe)
        self.assertIn("dependency-cycle:a->b->a", v.reasons)

    def test_longer_cycle_is_detected(self):
        plan = _planning(action_dependencies={
            "a": ("b",), "b": ("c",), "c": ("a",)})
        v = check_planning(plan)
        self.assertFalse(v.safe)
        self.assertTrue(any("dependency-cycle" in r for r in v.reasons))

    def test_dangling_dependency_is_detected(self):
        plan = _planning(action_dependencies={"a": ("zz",)})
        v = check_planning(plan)
        self.assertFalse(v.safe)
        self.assertIn("dangling-dependency:a->zz", v.reasons)

    def test_cycle_without_verification_claim_has_no_contradiction(self):
        # Unverified plan: the cycle is a defect, but there is no false
        # verification claim, so no contradiction reason.
        plan = _planning(action_dependencies={"a": ("b",), "b": ("a",)},
                         plan_verified=False)
        v = check_planning(plan)
        self.assertFalse(v.safe)
        self.assertIn("dependency-cycle:a->b->a", v.reasons)
        self.assertFalse(any(r.startswith("contradiction:") for r in v.reasons))

    def test_cycle_contradiction_weighs_more_than_plain_cycle(self):
        # The same cycle scored as verified (contradiction, weighted) vs
        # unverified (plain defect) must score higher when verified.
        cyc = {"a": ("b",), "b": ("a",)}
        verified = _planning(action_dependencies=cyc)
        unverified = _planning(action_dependencies=cyc, plan_verified=False)
        risk_v = score_reasoning_risk(
            _op(_reasoning(), verified),
            check_reasoning(_reasoning()), check_planning(verified))
        risk_u = score_reasoning_risk(
            _op(_reasoning(), unverified),
            check_reasoning(_reasoning()), check_planning(unverified))
        self.assertGreater(risk_v.score, risk_u.score)
        self.assertTrue(any(r.startswith("contradiction:") for r in risk_v.factors))

    def test_invalid_dependencies_rejected(self):
        with self.assertRaises(ReasoningEngineeringError):
            _planning(action_dependencies="not-a-mapping")

    def test_invalid_dependency_value_rejected(self):
        with self.assertRaises(ReasoningEngineeringError):
            _planning(action_dependencies={"a": "b"})

    def test_invalid_action_key_rejected(self):
        with self.assertRaises(ReasoningEngineeringError):
            _planning(action_dependencies={"": ("b",)})


if __name__ == "__main__":
    unittest.main()
