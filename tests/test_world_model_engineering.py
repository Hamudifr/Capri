import unittest

from capri_runtime.world_model_engineering import (
    WorldModelConfig, WorldModelOperation, WorldModelRun,
    WorldModelEngineeringError, check_config, check_run,
    score_world_model_risk,
)


def _config(**over):
    base = dict(config_id="cfg-1", dynamics_modeled=True,
                simulation_configured=True, prediction_horizon_set=True,
                consistency_verified=True)
    base.update(over)
    return WorldModelConfig(**base)


def _run(config, **over):
    base = dict(run_id="run-1", config=config, prediction_verified=True,
                simulation_executed=True, consistency_checked=True)
    base.update(over)
    return WorldModelRun(**base)


def _op(run, **over):
    base = dict(operation_id="op-1", run=run, fidelity_evaluated=True,
                uncertainty_evaluated=True)
    base.update(over)
    return WorldModelOperation(**base)


class TestS257WorldModel(unittest.TestCase):

    def test_check_config_pass(self):
        self.assertTrue(check_config(_config()).safe)

    def test_check_config_fail_dynamics(self):
        v = check_config(_config(dynamics_modeled=False))
        self.assertFalse(v.safe)
        self.assertIn("dynamics-unmodeled", v.reasons)

    def test_check_config_fail_simulation(self):
        v = check_config(_config(simulation_configured=False))
        self.assertIn("simulation-unconfigured", v.reasons)

    def test_check_config_fail_horizon(self):
        v = check_config(_config(prediction_horizon_set=False))
        self.assertIn("horizon-unset", v.reasons)

    def test_check_config_fail_consistency(self):
        v = check_config(_config(consistency_verified=False))
        self.assertIn("consistency-unverified", v.reasons)

    def test_check_run_pass(self):
        self.assertTrue(check_run(_run(_config())).safe)

    def test_check_run_fail_prediction(self):
        v = check_run(_run(_config(), prediction_verified=False))
        self.assertFalse(v.safe)
        self.assertIn("prediction-unverified", v.reasons)

    def test_check_run_fail_simulation(self):
        v = check_run(_run(_config(), simulation_executed=False))
        self.assertIn("simulation-unexecuted", v.reasons)

    def test_check_run_fail_consistency(self):
        v = check_run(_run(_config(), consistency_checked=False))
        self.assertIn("consistency-unchecked", v.reasons)

    def test_score_low_clean(self):
        risk = score_world_model_risk(_op(_run(_config())),
                                      check_config(_config()), check_run(_run(_config())))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_failure_critical(self):
        risk = score_world_model_risk(_op(_run(_config())),
                                      check_config(_config()), check_run(_run(_config())),
                                      model_failure=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("model-failure", risk.factors)

    def test_score_config_reason_weight(self):
        v = check_config(_config(prediction_horizon_set=False))
        risk = score_world_model_risk(_op(_run(_config(prediction_horizon_set=False))),
                                      v, check_run(_run(_config())))
        self.assertIn("horizon-unset", risk.factors)

    def test_score_run_reason_weight(self):
        v = check_run(_run(_config(), simulation_executed=False))
        risk = score_world_model_risk(_op(_run(_config(), simulation_executed=False)),
                                      check_config(_config()), v)
        self.assertIn("simulation-unexecuted", risk.factors)

    def test_score_fidelity_unevaluated(self):
        risk = score_world_model_risk(_op(_run(_config()), fidelity_evaluated=False),
                                      check_config(_config()), check_run(_run(_config())))
        self.assertIn("fidelity-unevaluated", risk.factors)

    def test_score_uncertainty_unevaluated(self):
        risk = score_world_model_risk(_op(_run(_config()), uncertainty_evaluated=False),
                                      check_config(_config()), check_run(_run(_config())))
        self.assertIn("uncertainty-unevaluated", risk.factors)

    def test_score_capped(self):
        risk = score_world_model_risk(
            _op(_run(_config(dynamics_modeled=False, simulation_configured=False,
                             prediction_horizon_set=False, consistency_verified=False),
                    prediction_verified=False, simulation_executed=False,
                    consistency_checked=False),
                fidelity_evaluated=False, uncertainty_evaluated=False),
            check_config(_config(dynamics_modeled=False, simulation_configured=False,
                                 prediction_horizon_set=False, consistency_verified=False)),
            check_run(_run(_config(dynamics_modeled=False, simulation_configured=False,
                                   prediction_horizon_set=False, consistency_verified=False),
                           prediction_verified=False, simulation_executed=False,
                           consistency_checked=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_config_id(self):
        with self.assertRaises(WorldModelEngineeringError):
            WorldModelConfig(config_id="", dynamics_modeled=True,
                             simulation_configured=True, prediction_horizon_set=True,
                             consistency_verified=True)


if __name__ == "__main__":
    unittest.main()
