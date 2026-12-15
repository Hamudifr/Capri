import unittest

from capri_runtime.planning_engineering import (
    PlannerConfig, PlannerOperation, PlannerRun,
    PlanningEngineeringError, check_config, check_run, score_planning_risk,
)


def _config(**over):
    base = dict(config_id="cfg-1", goal_decomposed=True, action_space_defined=True,
                search_strategy_set=True, plan_validation_configured=True)
    base.update(over)
    return PlannerConfig(**base)


def _run(config, **over):
    base = dict(run_id="run-1", config=config, plan_generated=True,
                plan_validated=True, replanning_checked=True)
    base.update(over)
    return PlannerRun(**base)


def _op(run, **over):
    base = dict(operation_id="op-1", run=run, goal_verified=True, cost_bounded=True)
    base.update(over)
    return PlannerOperation(**base)


class TestS259Planning(unittest.TestCase):

    def test_check_config_pass(self):
        self.assertTrue(check_config(_config()).safe)

    def test_check_config_fail_goal(self):
        v = check_config(_config(goal_decomposed=False))
        self.assertFalse(v.safe)
        self.assertIn("goal-undecomposed", v.reasons)

    def test_check_config_fail_actions(self):
        v = check_config(_config(action_space_defined=False))
        self.assertIn("actions-undefined", v.reasons)

    def test_check_config_fail_search(self):
        v = check_config(_config(search_strategy_set=False))
        self.assertIn("search-unset", v.reasons)

    def test_check_config_fail_validation(self):
        v = check_config(_config(plan_validation_configured=False))
        self.assertIn("validation-unconfigured", v.reasons)

    def test_check_run_pass(self):
        self.assertTrue(check_run(_run(_config())).safe)

    def test_check_run_fail_generated(self):
        v = check_run(_run(_config(), plan_generated=False))
        self.assertFalse(v.safe)
        self.assertIn("plan-ungenerated", v.reasons)

    def test_check_run_fail_validated(self):
        v = check_run(_run(_config(), plan_validated=False))
        self.assertIn("plan-unvalidated", v.reasons)

    def test_check_run_fail_replanning(self):
        v = check_run(_run(_config(), replanning_checked=False))
        self.assertIn("replanning-unchecked", v.reasons)

    def test_score_low_clean(self):
        risk = score_planning_risk(_op(_run(_config())),
                                   check_config(_config()), check_run(_run(_config())))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_failure_critical(self):
        risk = score_planning_risk(_op(_run(_config())),
                                   check_config(_config()), check_run(_run(_config())),
                                   plan_failure=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("plan-failure", risk.factors)

    def test_score_config_reason_weight(self):
        v = check_config(_config(search_strategy_set=False))
        risk = score_planning_risk(_op(_run(_config(search_strategy_set=False))),
                                   v, check_run(_run(_config())))
        self.assertIn("search-unset", risk.factors)

    def test_score_run_reason_weight(self):
        v = check_run(_run(_config(), replanning_checked=False))
        risk = score_planning_risk(_op(_run(_config(), replanning_checked=False)),
                                   check_config(_config()), v)
        self.assertIn("replanning-unchecked", risk.factors)

    def test_score_goal_unverified(self):
        risk = score_planning_risk(_op(_run(_config()), goal_verified=False),
                                   check_config(_config()), check_run(_run(_config())))
        self.assertIn("goal-unverified", risk.factors)

    def test_score_cost_unbounded(self):
        risk = score_planning_risk(_op(_run(_config()), cost_bounded=False),
                                   check_config(_config()), check_run(_run(_config())))
        self.assertIn("cost-unbounded", risk.factors)

    def test_score_capped(self):
        risk = score_planning_risk(
            _op(_run(_config(goal_decomposed=False, action_space_defined=False,
                             search_strategy_set=False, plan_validation_configured=False),
                    plan_generated=False, plan_validated=False, replanning_checked=False),
                goal_verified=False, cost_bounded=False),
            check_config(_config(goal_decomposed=False, action_space_defined=False,
                                 search_strategy_set=False, plan_validation_configured=False)),
            check_run(_run(_config(goal_decomposed=False, action_space_defined=False,
                                   search_strategy_set=False,
                                   plan_validation_configured=False),
                           plan_generated=False, plan_validated=False,
                           replanning_checked=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_config_id(self):
        with self.assertRaises(PlanningEngineeringError):
            PlannerConfig(config_id="", goal_decomposed=True, action_space_defined=True,
                          search_strategy_set=True, plan_validation_configured=True)


if __name__ == "__main__":
    unittest.main()
