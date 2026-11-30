import unittest

from capri_runtime.mixture_of_experts_engineering import (
    MoeConfig, MoeOperation, MoeRun, MixtureOfExpertsError,
    check_config, check_run, score_moe_risk,
)


def _config(**over):
    base = dict(config_id="cfg-1", num_experts_set=True, routing_designed=True,
                expert_capacity_set=True, load_balancing_configured=True)
    base.update(over)
    return MoeConfig(**base)


def _run(config, **over):
    base = dict(run_id="run-1", config=config, routing_verified=True,
                balance_measured=True, capacity_verified=True)
    base.update(over)
    return MoeRun(**base)


def _op(run, **over):
    base = dict(operation_id="op-1", run=run, expert_utilization_checked=True,
                collapse_guarded=True)
    base.update(over)
    return MoeOperation(**base)


class TestS244MixtureOfExperts(unittest.TestCase):

    def test_check_config_pass(self):
        self.assertTrue(check_config(_config()).safe)

    def test_check_config_fail_count(self):
        v = check_config(_config(num_experts_set=False))
        self.assertFalse(v.safe)
        self.assertIn("expert-count-unset", v.reasons)

    def test_check_config_fail_routing(self):
        v = check_config(_config(routing_designed=False))
        self.assertIn("routing-undesigned", v.reasons)

    def test_check_config_fail_capacity(self):
        v = check_config(_config(expert_capacity_set=False))
        self.assertIn("expert-capacity-unset", v.reasons)

    def test_check_config_fail_balance(self):
        v = check_config(_config(load_balancing_configured=False))
        self.assertIn("load-balancing-unconfigured", v.reasons)

    def test_check_run_pass(self):
        self.assertTrue(check_run(_run(_config())).safe)

    def test_check_run_fail_routing(self):
        v = check_run(_run(_config(), routing_verified=False))
        self.assertFalse(v.safe)
        self.assertIn("routing-unverified", v.reasons)

    def test_check_run_fail_balance(self):
        v = check_run(_run(_config(), balance_measured=False))
        self.assertIn("balance-unmeasured", v.reasons)

    def test_check_run_fail_capacity(self):
        v = check_run(_run(_config(), capacity_verified=False))
        self.assertIn("capacity-unverified", v.reasons)

    def test_score_low_clean(self):
        risk = score_moe_risk(_op(_run(_config())),
                              check_config(_config()), check_run(_run(_config())))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_imbalance_critical(self):
        risk = score_moe_risk(_op(_run(_config())),
                              check_config(_config()), check_run(_run(_config())),
                              imbalance=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("expert-imbalance", risk.factors)

    def test_score_config_reason_weight(self):
        v = check_config(_config(routing_designed=False))
        risk = score_moe_risk(_op(_run(_config(routing_designed=False))),
                              v, check_run(_run(_config())))
        self.assertIn("routing-undesigned", risk.factors)

    def test_score_run_reason_weight(self):
        v = check_run(_run(_config(), balance_measured=False))
        risk = score_moe_risk(_op(_run(_config(), balance_measured=False)),
                              check_config(_config()), v)
        self.assertIn("balance-unmeasured", risk.factors)

    def test_score_utilization_unchecked(self):
        risk = score_moe_risk(_op(_run(_config()), expert_utilization_checked=False),
                              check_config(_config()), check_run(_run(_config())))
        self.assertIn("utilization-unchecked", risk.factors)

    def test_score_collapse_unguarded(self):
        risk = score_moe_risk(_op(_run(_config()), collapse_guarded=False),
                              check_config(_config()), check_run(_run(_config())))
        self.assertIn("collapse-unguarded", risk.factors)

    def test_score_capped(self):
        risk = score_moe_risk(
            _op(_run(_config(num_experts_set=False, routing_designed=False,
                               expert_capacity_set=False,
                               load_balancing_configured=False),
                     routing_verified=False, balance_measured=False,
                     capacity_verified=False),
                expert_utilization_checked=False, collapse_guarded=False),
            check_config(_config(num_experts_set=False, routing_designed=False,
                                 expert_capacity_set=False,
                                 load_balancing_configured=False)),
            check_run(_run(_config(num_experts_set=False, routing_designed=False,
                                   expert_capacity_set=False,
                                   load_balancing_configured=False),
                           routing_verified=False, balance_measured=False,
                           capacity_verified=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_config_id(self):
        with self.assertRaises(MixtureOfExpertsError):
            MoeConfig(config_id="", num_experts_set=True, routing_designed=True,
                      expert_capacity_set=True, load_balancing_configured=True)


if __name__ == "__main__":
    unittest.main()
