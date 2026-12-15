import unittest

from capri_runtime.quantization_engineering import (
    QuantizationConfig, QuantizationOperation, QuantizationRun,
    QuantizationEngineeringError, check_config, check_run,
    score_quantization_risk,
)


def _config(**over):
    base = dict(config_id="cfg-1", precision_selected=True,
                calibration_configured=True, activation_quantization_set=True,
                accuracy_target_set=True)
    base.update(over)
    return QuantizationConfig(**base)


def _run(config, **over):
    base = dict(run_id="run-1", config=config, quantization_applied=True,
                accuracy_verified=True, latency_verified=True)
    base.update(over)
    return QuantizationRun(**base)


def _op(run, **over):
    base = dict(operation_id="op-1", run=run, fallback_checked=True,
                degradation_checked=True)
    base.update(over)
    return QuantizationOperation(**base)


class TestS254Quantization(unittest.TestCase):

    def test_check_config_pass(self):
        self.assertTrue(check_config(_config()).safe)

    def test_check_config_fail_precision(self):
        v = check_config(_config(precision_selected=False))
        self.assertFalse(v.safe)
        self.assertIn("precision-unselected", v.reasons)

    def test_check_config_fail_calibration(self):
        v = check_config(_config(calibration_configured=False))
        self.assertIn("calibration-unconfigured", v.reasons)

    def test_check_config_fail_activation(self):
        v = check_config(_config(activation_quantization_set=False))
        self.assertIn("activation-quantization-unset", v.reasons)

    def test_check_config_fail_target(self):
        v = check_config(_config(accuracy_target_set=False))
        self.assertIn("accuracy-target-unset", v.reasons)

    def test_check_run_pass(self):
        self.assertTrue(check_run(_run(_config())).safe)

    def test_check_run_fail_applied(self):
        v = check_run(_run(_config(), quantization_applied=False))
        self.assertFalse(v.safe)
        self.assertIn("quantization-unapplied", v.reasons)

    def test_check_run_fail_accuracy(self):
        v = check_run(_run(_config(), accuracy_verified=False))
        self.assertIn("accuracy-unverified", v.reasons)

    def test_check_run_fail_latency(self):
        v = check_run(_run(_config(), latency_verified=False))
        self.assertIn("latency-unverified", v.reasons)

    def test_score_low_clean(self):
        risk = score_quantization_risk(_op(_run(_config())),
                                       check_config(_config()), check_run(_run(_config())))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_failure_critical(self):
        risk = score_quantization_risk(_op(_run(_config())),
                                       check_config(_config()), check_run(_run(_config())),
                                       accuracy_failure=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("accuracy-failure", risk.factors)

    def test_score_config_reason_weight(self):
        v = check_config(_config(calibration_configured=False))
        risk = score_quantization_risk(_op(_run(_config(calibration_configured=False))),
                                       v, check_run(_run(_config())))
        self.assertIn("calibration-unconfigured", risk.factors)

    def test_score_run_reason_weight(self):
        v = check_run(_run(_config(), latency_verified=False))
        risk = score_quantization_risk(_op(_run(_config(), latency_verified=False)),
                                       check_config(_config()), v)
        self.assertIn("latency-unverified", risk.factors)

    def test_score_fallback_unchecked(self):
        risk = score_quantization_risk(_op(_run(_config()), fallback_checked=False),
                                       check_config(_config()), check_run(_run(_config())))
        self.assertIn("fallback-unchecked", risk.factors)

    def test_score_degradation_unchecked(self):
        risk = score_quantization_risk(_op(_run(_config()), degradation_checked=False),
                                       check_config(_config()), check_run(_run(_config())))
        self.assertIn("degradation-unchecked", risk.factors)

    def test_score_capped(self):
        risk = score_quantization_risk(
            _op(_run(_config(precision_selected=False, calibration_configured=False,
                             activation_quantization_set=False, accuracy_target_set=False),
                    quantization_applied=False, accuracy_verified=False,
                    latency_verified=False),
                fallback_checked=False, degradation_checked=False),
            check_config(_config(precision_selected=False, calibration_configured=False,
                                 activation_quantization_set=False, accuracy_target_set=False)),
            check_run(_run(_config(precision_selected=False, calibration_configured=False,
                                   activation_quantization_set=False,
                                   accuracy_target_set=False),
                           quantization_applied=False, accuracy_verified=False,
                           latency_verified=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_config_id(self):
        with self.assertRaises(QuantizationEngineeringError):
            QuantizationConfig(config_id="", precision_selected=True,
                               calibration_configured=True,
                               activation_quantization_set=True, accuracy_target_set=True)


if __name__ == "__main__":
    unittest.main()
