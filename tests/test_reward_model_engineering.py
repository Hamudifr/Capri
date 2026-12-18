import unittest

from capri_runtime.reward_model_engineering import (
    RewardModelConfig, RewardModelOperation, RewardModelRun,
    RewardModelEngineeringError, check_config, check_run,
    score_reward_model_risk,
)


def _config(**over):
    base = dict(config_id="cfg-1", preference_data_prepared=True,
                reward_model_trained=True, reward_calibration_configured=True,
                hacking_defense_configured=True)
    base.update(over)
    return RewardModelConfig(**base)


def _run(config, **over):
    base = dict(run_id="run-1", config=config, reward_verified=True,
                hacking_checked=True, calibration_verified=True)
    base.update(over)
    return RewardModelRun(**base)


def _op(run, **over):
    base = dict(operation_id="op-1", run=run, generalization_checked=True,
                degeneracy_checked=True)
    base.update(over)
    return RewardModelOperation(**base)


class TestS260RewardModel(unittest.TestCase):

    def test_check_config_pass(self):
        self.assertTrue(check_config(_config()).safe)

    def test_check_config_fail_data(self):
        v = check_config(_config(preference_data_prepared=False))
        self.assertFalse(v.safe)
        self.assertIn("data-unprepared", v.reasons)

    def test_check_config_fail_trained(self):
        v = check_config(_config(reward_model_trained=False))
        self.assertIn("model-untrained", v.reasons)

    def test_check_config_fail_calibration(self):
        v = check_config(_config(reward_calibration_configured=False))
        self.assertIn("calibration-unconfigured", v.reasons)

    def test_check_config_fail_defense(self):
        v = check_config(_config(hacking_defense_configured=False))
        self.assertIn("hacking-defense-unconfigured", v.reasons)

    def test_check_run_pass(self):
        self.assertTrue(check_run(_run(_config())).safe)

    def test_check_run_fail_reward(self):
        v = check_run(_run(_config(), reward_verified=False))
        self.assertFalse(v.safe)
        self.assertIn("reward-unverified", v.reasons)

    def test_check_run_fail_hacking(self):
        v = check_run(_run(_config(), hacking_checked=False))
        self.assertIn("hacking-unchecked", v.reasons)

    def test_check_run_fail_calibration(self):
        v = check_run(_run(_config(), calibration_verified=False))
        self.assertIn("calibration-unverified", v.reasons)

    def test_score_low_clean(self):
        risk = score_reward_model_risk(_op(_run(_config())),
                                       check_config(_config()), check_run(_run(_config())))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_failure_critical(self):
        risk = score_reward_model_risk(_op(_run(_config())),
                                       check_config(_config()), check_run(_run(_config())),
                                       misspecification=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("reward-misspecification", risk.factors)

    def test_score_config_reason_weight(self):
        v = check_config(_config(hacking_defense_configured=False))
        risk = score_reward_model_risk(_op(_run(_config(hacking_defense_configured=False))),
                                       v, check_run(_run(_config())))
        self.assertIn("hacking-defense-unconfigured", risk.factors)

    def test_score_run_reason_weight(self):
        v = check_run(_run(_config(), calibration_verified=False))
        risk = score_reward_model_risk(_op(_run(_config(), calibration_verified=False)),
                                       check_config(_config()), v)
        self.assertIn("calibration-unverified", risk.factors)

    def test_score_generalization_unchecked(self):
        risk = score_reward_model_risk(_op(_run(_config()), generalization_checked=False),
                                       check_config(_config()), check_run(_run(_config())))
        self.assertIn("generalization-unchecked", risk.factors)

    def test_score_degeneracy_unchecked(self):
        risk = score_reward_model_risk(_op(_run(_config()), degeneracy_checked=False),
                                       check_config(_config()), check_run(_run(_config())))
        self.assertIn("degeneracy-unchecked", risk.factors)

    def test_score_capped(self):
        risk = score_reward_model_risk(
            _op(_run(_config(preference_data_prepared=False, reward_model_trained=False,
                             reward_calibration_configured=False,
                             hacking_defense_configured=False),
                    reward_verified=False, hacking_checked=False, calibration_verified=False),
                generalization_checked=False, degeneracy_checked=False),
            check_config(_config(preference_data_prepared=False, reward_model_trained=False,
                                 reward_calibration_configured=False,
                                 hacking_defense_configured=False)),
            check_run(_run(_config(preference_data_prepared=False, reward_model_trained=False,
                                   reward_calibration_configured=False,
                                   hacking_defense_configured=False),
                           reward_verified=False, hacking_checked=False,
                           calibration_verified=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_config_id(self):
        with self.assertRaises(RewardModelEngineeringError):
            RewardModelConfig(config_id="", preference_data_prepared=True,
                              reward_model_trained=True,
                              reward_calibration_configured=True,
                              hacking_defense_configured=True)


if __name__ == "__main__":
    unittest.main()
