import unittest

from capri_runtime.computer_vision_engineering import (
    VisionConfig, VisionOperation, VisionRun,
    ComputerVisionEngineeringError, check_config, check_run, score_vision_risk,
)


def _config(**over):
    base = dict(config_id="cfg-1", architecture_selected=True,
                spatial_processing_configured=True, augmentation_configured=True,
                pretrained_weights_loaded=True)
    base.update(over)
    return VisionConfig(**base)


def _run(config, **over):
    base = dict(run_id="run-1", config=config, task_verified=True,
                spatial_consistency_checked=True, generalization_checked=True)
    base.update(over)
    return VisionRun(**base)


def _op(run, **over):
    base = dict(operation_id="op-1", run=run, inference_verified=True,
                robustness_checked=True)
    base.update(over)
    return VisionOperation(**base)


class TestS251ComputerVision(unittest.TestCase):

    def test_check_config_pass(self):
        self.assertTrue(check_config(_config()).safe)

    def test_check_config_fail_architecture(self):
        v = check_config(_config(architecture_selected=False))
        self.assertFalse(v.safe)
        self.assertIn("architecture-unselected", v.reasons)

    def test_check_config_fail_spatial(self):
        v = check_config(_config(spatial_processing_configured=False))
        self.assertIn("spatial-processing-unconfigured", v.reasons)

    def test_check_config_fail_augmentation(self):
        v = check_config(_config(augmentation_configured=False))
        self.assertIn("augmentation-unconfigured", v.reasons)

    def test_check_config_fail_weights(self):
        v = check_config(_config(pretrained_weights_loaded=False))
        self.assertIn("weights-unloaded", v.reasons)

    def test_check_run_pass(self):
        self.assertTrue(check_run(_run(_config())).safe)

    def test_check_run_fail_task(self):
        v = check_run(_run(_config(), task_verified=False))
        self.assertFalse(v.safe)
        self.assertIn("task-unverified", v.reasons)

    def test_check_run_fail_spatial(self):
        v = check_run(_run(_config(), spatial_consistency_checked=False))
        self.assertIn("spatial-consistency-unchecked", v.reasons)

    def test_check_run_fail_generalization(self):
        v = check_run(_run(_config(), generalization_checked=False))
        self.assertIn("generalization-unchecked", v.reasons)

    def test_score_low_clean(self):
        risk = score_vision_risk(_op(_run(_config())),
                                 check_config(_config()), check_run(_run(_config())))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_failure_critical(self):
        risk = score_vision_risk(_op(_run(_config())),
                                 check_config(_config()), check_run(_run(_config())),
                                 failure=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("vision-failure", risk.factors)

    def test_score_config_reason_weight(self):
        v = check_config(_config(augmentation_configured=False))
        risk = score_vision_risk(_op(_run(_config(augmentation_configured=False))),
                                 v, check_run(_run(_config())))
        self.assertIn("augmentation-unconfigured", risk.factors)

    def test_score_run_reason_weight(self):
        v = check_run(_run(_config(), generalization_checked=False))
        risk = score_vision_risk(_op(_run(_config(), generalization_checked=False)),
                                 check_config(_config()), v)
        self.assertIn("generalization-unchecked", risk.factors)

    def test_score_inference_unverified(self):
        risk = score_vision_risk(_op(_run(_config()), inference_verified=False),
                                 check_config(_config()), check_run(_run(_config())))
        self.assertIn("inference-unverified", risk.factors)

    def test_score_robustness_unchecked(self):
        risk = score_vision_risk(_op(_run(_config()), robustness_checked=False),
                                 check_config(_config()), check_run(_run(_config())))
        self.assertIn("robustness-unchecked", risk.factors)

    def test_score_capped(self):
        risk = score_vision_risk(
            _op(_run(_config(architecture_selected=False,
                             spatial_processing_configured=False,
                             augmentation_configured=False,
                             pretrained_weights_loaded=False),
                    task_verified=False, spatial_consistency_checked=False,
                    generalization_checked=False),
                inference_verified=False, robustness_checked=False),
            check_config(_config(architecture_selected=False,
                                 spatial_processing_configured=False,
                                 augmentation_configured=False,
                                 pretrained_weights_loaded=False)),
            check_run(_run(_config(architecture_selected=False,
                                   spatial_processing_configured=False,
                                   augmentation_configured=False,
                                   pretrained_weights_loaded=False),
                           task_verified=False, spatial_consistency_checked=False,
                           generalization_checked=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_config_id(self):
        with self.assertRaises(ComputerVisionEngineeringError):
            VisionConfig(config_id="", architecture_selected=True,
                         spatial_processing_configured=True,
                         augmentation_configured=True, pretrained_weights_loaded=True)


if __name__ == "__main__":
    unittest.main()
