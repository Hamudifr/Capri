import unittest

from capri_runtime.transfer_learning_engineering import (
    TransferConfig, TransferOperation, TransferRun,
    TransferLearningEngineeringError, check_config, check_run, score_transfer_risk,
)


def _config(**over):
    base = dict(config_id="cfg-1", source_selected=True, target_defined=True,
                finetune_strategy_set=True, domain_gap_handled=True)
    base.update(over)
    return TransferConfig(**base)


def _run(config, **over):
    base = dict(run_id="run-1", config=config, adaptation_performed=True,
                target_performance_verified=True, negative_transfer_checked=True)
    base.update(over)
    return TransferRun(**base)


def _op(run, **over):
    base = dict(operation_id="op-1", run=run, source_verified=True,
                adaptation_verified=True)
    base.update(over)
    return TransferOperation(**base)


class TestS246TransferLearning(unittest.TestCase):

    def test_check_config_pass(self):
        self.assertTrue(check_config(_config()).safe)

    def test_check_config_fail_source(self):
        v = check_config(_config(source_selected=False))
        self.assertFalse(v.safe)
        self.assertIn("source-unselected", v.reasons)

    def test_check_config_fail_target(self):
        v = check_config(_config(target_defined=False))
        self.assertIn("target-undefined", v.reasons)

    def test_check_config_fail_strategy(self):
        v = check_config(_config(finetune_strategy_set=False))
        self.assertIn("strategy-unset", v.reasons)

    def test_check_config_fail_gap(self):
        v = check_config(_config(domain_gap_handled=False))
        self.assertIn("domain-gap-unhandled", v.reasons)

    def test_check_run_pass(self):
        self.assertTrue(check_run(_run(_config())).safe)

    def test_check_run_fail_adaptation(self):
        v = check_run(_run(_config(), adaptation_performed=False))
        self.assertFalse(v.safe)
        self.assertIn("adaptation-unperformed", v.reasons)

    def test_check_run_fail_performance(self):
        v = check_run(_run(_config(), target_performance_verified=False))
        self.assertIn("performance-unverified", v.reasons)

    def test_check_run_fail_negative(self):
        v = check_run(_run(_config(), negative_transfer_checked=False))
        self.assertIn("negative-transfer-unchecked", v.reasons)

    def test_score_low_clean(self):
        risk = score_transfer_risk(_op(_run(_config())),
                                   check_config(_config()), check_run(_run(_config())))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_degradation_critical(self):
        risk = score_transfer_risk(_op(_run(_config())),
                                   check_config(_config()), check_run(_run(_config())),
                                   degradation=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("performance-degradation", risk.factors)

    def test_score_config_reason_weight(self):
        v = check_config(_config(domain_gap_handled=False))
        risk = score_transfer_risk(_op(_run(_config(domain_gap_handled=False))),
                                   v, check_run(_run(_config())))
        self.assertIn("domain-gap-unhandled", risk.factors)

    def test_score_run_reason_weight(self):
        v = check_run(_run(_config(), negative_transfer_checked=False))
        risk = score_transfer_risk(_op(_run(_config(), negative_transfer_checked=False)),
                                   check_config(_config()), v)
        self.assertIn("negative-transfer-unchecked", risk.factors)

    def test_score_source_unverified(self):
        risk = score_transfer_risk(_op(_run(_config()), source_verified=False),
                                   check_config(_config()), check_run(_run(_config())))
        self.assertIn("source-unverified", risk.factors)

    def test_score_adaptation_unverified(self):
        risk = score_transfer_risk(_op(_run(_config()), adaptation_verified=False),
                                   check_config(_config()), check_run(_run(_config())))
        self.assertIn("adaptation-unverified", risk.factors)

    def test_score_capped(self):
        risk = score_transfer_risk(
            _op(_run(_config(source_selected=False, target_defined=False,
                             finetune_strategy_set=False, domain_gap_handled=False),
                    adaptation_performed=False, target_performance_verified=False,
                    negative_transfer_checked=False),
                source_verified=False, adaptation_verified=False),
            check_config(_config(source_selected=False, target_defined=False,
                                 finetune_strategy_set=False,
                                 domain_gap_handled=False)),
            check_run(_run(_config(source_selected=False, target_defined=False,
                                   finetune_strategy_set=False,
                                   domain_gap_handled=False),
                           adaptation_performed=False,
                           target_performance_verified=False,
                           negative_transfer_checked=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_config_id(self):
        with self.assertRaises(TransferLearningEngineeringError):
            TransferConfig(config_id="", source_selected=True, target_defined=True,
                           finetune_strategy_set=True, domain_gap_handled=True)


if __name__ == "__main__":
    unittest.main()
