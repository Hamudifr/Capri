import unittest

from capri_runtime.reinforcement_learning_engineering import (
    RlConfig, RlRun, ReinforcementLearningError, ReinforcementOperation,
    check_config, check_run, score_reinforcement_risk,
)


def _config(**over):
    base = dict(config_id="cfg-1", reward_designed=True,
                environment_modeled=True, exploration_configured=True,
                policy_optimized=True)
    base.update(over)
    return RlConfig(**base)


def _run(config, **over):
    base = dict(run_id="run-1", config=config, reward_verified=True,
                stability_verified=True, convergence_checked=True)
    base.update(over)
    return RlRun(**base)


def _op(run, **over):
    base = dict(operation_id="op-1", run=run, reward_sparse_guarded=True,
                replay_configured=True)
    base.update(over)
    return ReinforcementOperation(**base)


class TestS241ReinforcementLearning(unittest.TestCase):

    def test_check_config_pass(self):
        self.assertTrue(check_config(_config()).safe)

    def test_check_config_fail_reward(self):
        v = check_config(_config(reward_designed=False))
        self.assertFalse(v.safe)
        self.assertIn("reward-undesigned", v.reasons)

    def test_check_config_fail_environment(self):
        v = check_config(_config(environment_modeled=False))
        self.assertIn("environment-unmodeled", v.reasons)

    def test_check_config_fail_exploration(self):
        v = check_config(_config(exploration_configured=False))
        self.assertIn("exploration-unconfigured", v.reasons)

    def test_check_config_fail_policy(self):
        v = check_config(_config(policy_optimized=False))
        self.assertIn("policy-unoptimized", v.reasons)

    def test_check_run_pass(self):
        self.assertTrue(check_run(_run(_config())).safe)

    def test_check_run_fail_reward(self):
        v = check_run(_run(_config(), reward_verified=False))
        self.assertFalse(v.safe)
        self.assertIn("reward-unverified", v.reasons)

    def test_check_run_fail_stability(self):
        v = check_run(_run(_config(), stability_verified=False))
        self.assertIn("stability-unverified", v.reasons)

    def test_check_run_fail_convergence(self):
        v = check_run(_run(_config(), convergence_checked=False))
        self.assertIn("convergence-unchecked", v.reasons)

    def test_score_low_clean(self):
        risk = score_reinforcement_risk(_op(_run(_config())),
                                        check_config(_config()), check_run(_run(_config())))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_reward_hacking_critical(self):
        risk = score_reinforcement_risk(_op(_run(_config())),
                                        check_config(_config()), check_run(_run(_config())),
                                        reward_hacking=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("reward-hacking", risk.factors)

    def test_score_config_reason_weight(self):
        v = check_config(_config(exploration_configured=False))
        risk = score_reinforcement_risk(_op(_run(_config(exploration_configured=False))),
                                        v, check_run(_run(_config())))
        self.assertIn("exploration-unconfigured", risk.factors)

    def test_score_run_reason_weight(self):
        v = check_run(_run(_config(), stability_verified=False))
        risk = score_reinforcement_risk(_op(_run(_config(), stability_verified=False)),
                                        check_config(_config()), v)
        self.assertIn("stability-unverified", risk.factors)

    def test_score_reward_sparse_unguarded(self):
        risk = score_reinforcement_risk(_op(_run(_config()), reward_sparse_guarded=False),
                                        check_config(_config()), check_run(_run(_config())))
        self.assertIn("reward-sparse-unguarded", risk.factors)

    def test_score_replay_unconfigured(self):
        risk = score_reinforcement_risk(_op(_run(_config()), replay_configured=False),
                                        check_config(_config()), check_run(_run(_config())))
        self.assertIn("replay-unconfigured", risk.factors)

    def test_score_capped(self):
        risk = score_reinforcement_risk(
            _op(_run(_config(reward_designed=False, environment_modeled=False,
                             exploration_configured=False, policy_optimized=False),
                    reward_verified=False, stability_verified=False,
                    convergence_checked=False),
                reward_sparse_guarded=False, replay_configured=False),
            check_config(_config(reward_designed=False, environment_modeled=False,
                                 exploration_configured=False,
                                 policy_optimized=False)),
            check_run(_run(_config(reward_designed=False, environment_modeled=False,
                                   exploration_configured=False,
                                   policy_optimized=False),
                           reward_verified=False, stability_verified=False,
                           convergence_checked=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_config_id(self):
        with self.assertRaises(ReinforcementLearningError):
            RlConfig(config_id="", reward_designed=True, environment_modeled=True,
                     exploration_configured=True, policy_optimized=True)


if __name__ == "__main__":
    unittest.main()
