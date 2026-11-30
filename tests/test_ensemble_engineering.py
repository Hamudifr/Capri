import unittest

from capri_runtime.ensemble_engineering import (
    EnsembleConfig, EnsembleEngineeringError, EnsembleOperation, EnsembleRun,
    check_config, check_run, score_ensemble_risk,
)


def _config(**over):
    base = dict(config_id="cfg-1", member_models_selected=True,
                combination_strategy_set=True, diversity_configured=True,
                member_budget_set=True)
    base.update(over)
    return EnsembleConfig(**base)


def _run(config, **over):
    base = dict(run_id="run-1", config=config, members_trained=True,
                combination_verified=True, diversity_measured=True)
    base.update(over)
    return EnsembleRun(**base)


def _op(run, **over):
    base = dict(operation_id="op-1", run=run, improvement_verified=True,
                failure_isolated=True)
    base.update(over)
    return EnsembleOperation(**base)


class TestS248Ensemble(unittest.TestCase):

    def test_check_config_pass(self):
        self.assertTrue(check_config(_config()).safe)

    def test_check_config_fail_members(self):
        v = check_config(_config(member_models_selected=False))
        self.assertFalse(v.safe)
        self.assertIn("members-unselected", v.reasons)

    def test_check_config_fail_combination(self):
        v = check_config(_config(combination_strategy_set=False))
        self.assertIn("combination-unset", v.reasons)

    def test_check_config_fail_diversity(self):
        v = check_config(_config(diversity_configured=False))
        self.assertIn("diversity-unconfigured", v.reasons)

    def test_check_config_fail_budget(self):
        v = check_config(_config(member_budget_set=False))
        self.assertIn("member-budget-unset", v.reasons)

    def test_check_run_pass(self):
        self.assertTrue(check_run(_run(_config())).safe)

    def test_check_run_fail_trained(self):
        v = check_run(_run(_config(), members_trained=False))
        self.assertFalse(v.safe)
        self.assertIn("members-untrained", v.reasons)

    def test_check_run_fail_combination(self):
        v = check_run(_run(_config(), combination_verified=False))
        self.assertIn("combination-unverified", v.reasons)

    def test_check_run_fail_diversity(self):
        v = check_run(_run(_config(), diversity_measured=False))
        self.assertIn("diversity-unmeasured", v.reasons)

    def test_score_low_clean(self):
        risk = score_ensemble_risk(_op(_run(_config())),
                                   check_config(_config()), check_run(_run(_config())))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_degeneracy_critical(self):
        risk = score_ensemble_risk(_op(_run(_config())),
                                   check_config(_config()), check_run(_run(_config())),
                                   degeneracy=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("ensemble-degeneracy", risk.factors)

    def test_score_config_reason_weight(self):
        v = check_config(_config(diversity_configured=False))
        risk = score_ensemble_risk(_op(_run(_config(diversity_configured=False))),
                                   v, check_run(_run(_config())))
        self.assertIn("diversity-unconfigured", risk.factors)

    def test_score_run_reason_weight(self):
        v = check_run(_run(_config(), diversity_measured=False))
        risk = score_ensemble_risk(_op(_run(_config(), diversity_measured=False)),
                                   check_config(_config()), v)
        self.assertIn("diversity-unmeasured", risk.factors)

    def test_score_improvement_unverified(self):
        risk = score_ensemble_risk(_op(_run(_config()), improvement_verified=False),
                                   check_config(_config()), check_run(_run(_config())))
        self.assertIn("improvement-unverified", risk.factors)

    def test_score_failure_unisolated(self):
        risk = score_ensemble_risk(_op(_run(_config()), failure_isolated=False),
                                   check_config(_config()), check_run(_run(_config())))
        self.assertIn("failure-unisolated", risk.factors)

    def test_score_capped(self):
        risk = score_ensemble_risk(
            _op(_run(_config(member_models_selected=False, combination_strategy_set=False,
                             diversity_configured=False, member_budget_set=False),
                    members_trained=False, combination_verified=False,
                    diversity_measured=False),
                improvement_verified=False, failure_isolated=False),
            check_config(_config(member_models_selected=False,
                                 combination_strategy_set=False,
                                 diversity_configured=False,
                                 member_budget_set=False)),
            check_run(_run(_config(member_models_selected=False,
                                   combination_strategy_set=False,
                                   diversity_configured=False,
                                   member_budget_set=False),
                           members_trained=False, combination_verified=False,
                           diversity_measured=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_config_id(self):
        with self.assertRaises(EnsembleEngineeringError):
            EnsembleConfig(config_id="", member_models_selected=True,
                           combination_strategy_set=True, diversity_configured=True,
                           member_budget_set=True)


if __name__ == "__main__":
    unittest.main()
