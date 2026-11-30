import unittest

from capri_runtime.self_supervised_engineering import (
    SslConfig, SslRun, SelfSupervisedEngineeringError,
    SelfSupervisedOperation, check_config, check_run, score_self_supervised_risk,
)


def _config(**over):
    base = dict(config_id="cfg-1", objective_designed=True,
                unlabeled_data_available=True, representation_target_set=True,
                augmentation_configured=True)
    base.update(over)
    return SslConfig(**base)


def _run(config, **over):
    base = dict(run_id="run-1", config=config, representation_learned=True,
                objective_verified=True, downstream_evaluated=True)
    base.update(over)
    return SslRun(**base)


def _op(run, **over):
    base = dict(operation_id="op-1", run=run, representation_verified=True,
                scale_bounded=True)
    base.update(over)
    return SelfSupervisedOperation(**base)


class TestS245SelfSupervised(unittest.TestCase):

    def test_check_config_pass(self):
        self.assertTrue(check_config(_config()).safe)

    def test_check_config_fail_objective(self):
        v = check_config(_config(objective_designed=False))
        self.assertFalse(v.safe)
        self.assertIn("objective-undesigned", v.reasons)

    def test_check_config_fail_data(self):
        v = check_config(_config(unlabeled_data_available=False))
        self.assertIn("data-unavailable", v.reasons)

    def test_check_config_fail_target(self):
        v = check_config(_config(representation_target_set=False))
        self.assertIn("target-unset", v.reasons)

    def test_check_config_fail_augmentation(self):
        v = check_config(_config(augmentation_configured=False))
        self.assertIn("augmentation-unconfigured", v.reasons)

    def test_check_run_pass(self):
        self.assertTrue(check_run(_run(_config())).safe)

    def test_check_run_fail_learned(self):
        v = check_run(_run(_config(), representation_learned=False))
        self.assertFalse(v.safe)
        self.assertIn("representation-unlearned", v.reasons)

    def test_check_run_fail_objective(self):
        v = check_run(_run(_config(), objective_verified=False))
        self.assertIn("objective-unverified", v.reasons)

    def test_check_run_fail_downstream(self):
        v = check_run(_run(_config(), downstream_evaluated=False))
        self.assertIn("downstream-unevaluated", v.reasons)

    def test_score_low_clean(self):
        risk = score_self_supervised_risk(_op(_run(_config())),
                                          check_config(_config()), check_run(_run(_config())))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_degeneracy_critical(self):
        risk = score_self_supervised_risk(_op(_run(_config())),
                                          check_config(_config()), check_run(_run(_config())),
                                          degenerate=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("representation-degeneracy", risk.factors)

    def test_score_config_reason_weight(self):
        v = check_config(_config(augmentation_configured=False))
        risk = score_self_supervised_risk(_op(_run(_config(augmentation_configured=False))),
                                          v, check_run(_run(_config())))
        self.assertIn("augmentation-unconfigured", risk.factors)

    def test_score_run_reason_weight(self):
        v = check_run(_run(_config(), downstream_evaluated=False))
        risk = score_self_supervised_risk(_op(_run(_config(), downstream_evaluated=False)),
                                          check_config(_config()), v)
        self.assertIn("downstream-unevaluated", risk.factors)

    def test_score_representation_unverified(self):
        risk = score_self_supervised_risk(_op(_run(_config()), representation_verified=False),
                                          check_config(_config()), check_run(_run(_config())))
        self.assertIn("representation-unverified", risk.factors)

    def test_score_scale_unbounded(self):
        risk = score_self_supervised_risk(_op(_run(_config()), scale_bounded=False),
                                          check_config(_config()), check_run(_run(_config())))
        self.assertIn("scale-unbounded", risk.factors)

    def test_score_capped(self):
        risk = score_self_supervised_risk(
            _op(_run(_config(objective_designed=False, unlabeled_data_available=False,
                             representation_target_set=False,
                             augmentation_configured=False),
                    representation_learned=False, objective_verified=False,
                    downstream_evaluated=False),
                representation_verified=False, scale_bounded=False),
            check_config(_config(objective_designed=False,
                                 unlabeled_data_available=False,
                                 representation_target_set=False,
                                 augmentation_configured=False)),
            check_run(_run(_config(objective_designed=False,
                                   unlabeled_data_available=False,
                                   representation_target_set=False,
                                   augmentation_configured=False),
                           representation_learned=False, objective_verified=False,
                           downstream_evaluated=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_config_id(self):
        with self.assertRaises(SelfSupervisedEngineeringError):
            SslConfig(config_id="", objective_designed=True,
                      unlabeled_data_available=True, representation_target_set=True,
                      augmentation_configured=True)


if __name__ == "__main__":
    unittest.main()
