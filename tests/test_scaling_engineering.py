import unittest

from capri_runtime.scaling_engineering import (
    ScalingConfig, ScalingEngineeringError, ScalingExperiment,
    ScalingOperation, check_config, check_experiment, score_scaling_risk,
)


def _config(**over):
    base = dict(config_id="cfg-1", parameter_budget_set=True,
                data_budget_set=True, compute_budget_set=True,
                scaling_law_fit=True)
    base.update(over)
    return ScalingConfig(**base)


def _experiment(**over):
    base = dict(experiment_id="exp-1", baseline_established=True,
                scaling_curve_measured=True, extrapolation_validated=True,
                diminishing_returns_checked=True)
    base.update(over)
    return ScalingExperiment(**base)


def _op(config, experiment, **over):
    base = dict(operation_id="op-1", config=config, experiment=experiment,
                cost_accounted=True, trajectory_documented=True)
    base.update(over)
    return ScalingOperation(**base)


class TestS239Scaling(unittest.TestCase):

    def test_check_config_pass(self):
        self.assertTrue(check_config(_config()).safe)

    def test_check_config_fail_param(self):
        v = check_config(_config(parameter_budget_set=False))
        self.assertFalse(v.safe)
        self.assertIn("parameter-budget-unset", v.reasons)

    def test_check_config_fail_data(self):
        v = check_config(_config(data_budget_set=False))
        self.assertIn("data-budget-unset", v.reasons)

    def test_check_config_fail_compute(self):
        v = check_config(_config(compute_budget_set=False))
        self.assertIn("compute-budget-unset", v.reasons)

    def test_check_config_fail_law(self):
        v = check_config(_config(scaling_law_fit=False))
        self.assertIn("scaling-law-unfit", v.reasons)

    def test_check_experiment_pass(self):
        self.assertTrue(check_experiment(_experiment()).safe)

    def test_check_experiment_fail_baseline(self):
        v = check_experiment(_experiment(baseline_established=False))
        self.assertFalse(v.safe)
        self.assertIn("baseline-unestablished", v.reasons)

    def test_check_experiment_fail_curve(self):
        v = check_experiment(_experiment(scaling_curve_measured=False))
        self.assertIn("curve-unmeasured", v.reasons)

    def test_check_experiment_fail_extrapolation(self):
        v = check_experiment(_experiment(extrapolation_validated=False))
        self.assertIn("extrapolation-unvalidated", v.reasons)

    def test_check_experiment_fail_diminishing(self):
        v = check_experiment(_experiment(diminishing_returns_checked=False))
        self.assertIn("diminishing-returns-unchecked", v.reasons)

    def test_score_low_clean(self):
        risk = score_scaling_risk(_op(_config(), _experiment()),
                                  check_config(_config()), check_experiment(_experiment()))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_broken_scaling_critical(self):
        risk = score_scaling_risk(_op(_config(), _experiment()),
                                  check_config(_config()), check_experiment(_experiment()),
                                  broken_scaling=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("scaling-broken", risk.factors)

    def test_score_config_reason_weight(self):
        v = check_config(_config(compute_budget_set=False))
        risk = score_scaling_risk(_op(_config(compute_budget_set=False), _experiment()),
                                  v, check_experiment(_experiment()))
        self.assertIn("compute-budget-unset", risk.factors)

    def test_score_experiment_reason_weight(self):
        v = check_experiment(_experiment(extrapolation_validated=False))
        risk = score_scaling_risk(_op(_config(), _experiment(extrapolation_validated=False)),
                                  check_config(_config()), v)
        self.assertIn("extrapolation-unvalidated", risk.factors)

    def test_score_cost_unaccounted(self):
        risk = score_scaling_risk(_op(_config(), _experiment(), cost_accounted=False),
                                  check_config(_config()), check_experiment(_experiment()))
        self.assertIn("cost-unaccounted", risk.factors)

    def test_score_trajectory_undocumented(self):
        risk = score_scaling_risk(_op(_config(), _experiment(), trajectory_documented=False),
                                  check_config(_config()), check_experiment(_experiment()))
        self.assertIn("trajectory-undocumented", risk.factors)

    def test_score_capped(self):
        risk = score_scaling_risk(
            _op(_config(parameter_budget_set=False, data_budget_set=False,
                        compute_budget_set=False, scaling_law_fit=False),
                _experiment(baseline_established=False, scaling_curve_measured=False,
                            extrapolation_validated=False,
                            diminishing_returns_checked=False),
                cost_accounted=False, trajectory_documented=False),
            check_config(_config(parameter_budget_set=False, data_budget_set=False,
                                 compute_budget_set=False, scaling_law_fit=False)),
            check_experiment(_experiment(baseline_established=False,
                                         scaling_curve_measured=False,
                                         extrapolation_validated=False,
                                         diminishing_returns_checked=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_config_id(self):
        with self.assertRaises(ScalingEngineeringError):
            ScalingConfig(config_id="", parameter_budget_set=True,
                          data_budget_set=True, compute_budget_set=True,
                          scaling_law_fit=True)


if __name__ == "__main__":
    unittest.main()
