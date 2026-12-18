import unittest

from capri_runtime.meta_learning_engineering import (
    MetaLearningConfig, MetaLearningOperation, MetaLearningRun,
    MetaLearningEngineeringError, check_config, check_run,
    score_meta_learning_risk,
)


def _config(**over):
    base = dict(config_id="cfg-1", task_distribution_defined=True,
                inner_loop_configured=True, outer_loop_configured=True,
                adaptation_strategy_set=True)
    base.update(over)
    return MetaLearningConfig(**base)


def _run(config, **over):
    base = dict(run_id="run-1", config=config, adaptation_verified=True,
                generalization_verified=True, transfer_verified=True)
    base.update(over)
    return MetaLearningRun(**base)


def _op(run, **over):
    base = dict(operation_id="op-1", run=run, meta_validation_performed=True,
                overfitting_checked=True)
    base.update(over)
    return MetaLearningOperation(**base)


class TestS256MetaLearning(unittest.TestCase):

    def test_check_config_pass(self):
        self.assertTrue(check_config(_config()).safe)

    def test_check_config_fail_distribution(self):
        v = check_config(_config(task_distribution_defined=False))
        self.assertFalse(v.safe)
        self.assertIn("task-distribution-undefined", v.reasons)

    def test_check_config_fail_inner(self):
        v = check_config(_config(inner_loop_configured=False))
        self.assertIn("inner-loop-unconfigured", v.reasons)

    def test_check_config_fail_outer(self):
        v = check_config(_config(outer_loop_configured=False))
        self.assertIn("outer-loop-unconfigured", v.reasons)

    def test_check_config_fail_adaptation(self):
        v = check_config(_config(adaptation_strategy_set=False))
        self.assertIn("adaptation-unset", v.reasons)

    def test_check_run_pass(self):
        self.assertTrue(check_run(_run(_config())).safe)

    def test_check_run_fail_adaptation(self):
        v = check_run(_run(_config(), adaptation_verified=False))
        self.assertFalse(v.safe)
        self.assertIn("adaptation-unverified", v.reasons)

    def test_check_run_fail_generalization(self):
        v = check_run(_run(_config(), generalization_verified=False))
        self.assertIn("generalization-unverified", v.reasons)

    def test_check_run_fail_transfer(self):
        v = check_run(_run(_config(), transfer_verified=False))
        self.assertIn("transfer-unverified", v.reasons)

    def test_score_low_clean(self):
        risk = score_meta_learning_risk(_op(_run(_config())),
                                        check_config(_config()), check_run(_run(_config())))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_failure_critical(self):
        risk = score_meta_learning_risk(_op(_run(_config())),
                                        check_config(_config()), check_run(_run(_config())),
                                        adaptation_failure=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("adaptation-failure", risk.factors)

    def test_score_config_reason_weight(self):
        v = check_config(_config(adaptation_strategy_set=False))
        risk = score_meta_learning_risk(_op(_run(_config(adaptation_strategy_set=False))),
                                        v, check_run(_run(_config())))
        self.assertIn("adaptation-unset", risk.factors)

    def test_score_run_reason_weight(self):
        v = check_run(_run(_config(), transfer_verified=False))
        risk = score_meta_learning_risk(_op(_run(_config(), transfer_verified=False)),
                                        check_config(_config()), v)
        self.assertIn("transfer-unverified", risk.factors)

    def test_score_meta_validation_unperformed(self):
        risk = score_meta_learning_risk(_op(_run(_config()), meta_validation_performed=False),
                                        check_config(_config()), check_run(_run(_config())))
        self.assertIn("meta-validation-unperformed", risk.factors)

    def test_score_overfitting_unchecked(self):
        risk = score_meta_learning_risk(_op(_run(_config()), overfitting_checked=False),
                                        check_config(_config()), check_run(_run(_config())))
        self.assertIn("overfitting-unchecked", risk.factors)

    def test_score_capped(self):
        risk = score_meta_learning_risk(
            _op(_run(_config(task_distribution_defined=False, inner_loop_configured=False,
                             outer_loop_configured=False, adaptation_strategy_set=False),
                    adaptation_verified=False, generalization_verified=False,
                    transfer_verified=False),
                meta_validation_performed=False, overfitting_checked=False),
            check_config(_config(task_distribution_defined=False, inner_loop_configured=False,
                                 outer_loop_configured=False, adaptation_strategy_set=False)),
            check_run(_run(_config(task_distribution_defined=False, inner_loop_configured=False,
                                   outer_loop_configured=False, adaptation_strategy_set=False),
                           adaptation_verified=False, generalization_verified=False,
                           transfer_verified=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_config_id(self):
        with self.assertRaises(MetaLearningEngineeringError):
            MetaLearningConfig(config_id="", task_distribution_defined=True,
                               inner_loop_configured=True, outer_loop_configured=True,
                               adaptation_strategy_set=True)


if __name__ == "__main__":
    unittest.main()
