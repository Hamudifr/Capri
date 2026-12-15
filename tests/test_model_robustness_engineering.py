import unittest

from capri_runtime.model_robustness_engineering import (
    RobustnessConfig, RobustnessEngineeringError, RobustnessOperation,
    RobustnessReport, check_config, check_report, score_robustness_risk,
)


def _config(**over):
    base = dict(config_id="cfg-1", adversarial_training_set=True,
                calibration_configured=True, uncertainty_quantified=True,
                stress_testing_configured=True)
    base.update(over)
    return RobustnessConfig(**base)


def _report(**over):
    base = dict(report_id="rep-1", shift_tested=True, adversarial_tested=True,
                calibration_verified=True, uncertainty_verified=True)
    base.update(over)
    return RobustnessReport(**base)


def _op(config, report, **over):
    base = dict(operation_id="op-1", config=config, report=report,
                confidence_bounded=True, failure_modes_documented=True)
    base.update(over)
    return RobustnessOperation(**base)


class TestS238ModelRobustness(unittest.TestCase):

    def test_check_config_pass(self):
        self.assertTrue(check_config(_config()).safe)

    def test_check_config_fail_adversarial(self):
        v = check_config(_config(adversarial_training_set=False))
        self.assertFalse(v.safe)
        self.assertIn("adversarial-training-unset", v.reasons)

    def test_check_config_fail_calibration(self):
        v = check_config(_config(calibration_configured=False))
        self.assertIn("calibration-unconfigured", v.reasons)

    def test_check_config_fail_uncertainty(self):
        v = check_config(_config(uncertainty_quantified=False))
        self.assertIn("uncertainty-unquantified", v.reasons)

    def test_check_config_fail_stress(self):
        v = check_config(_config(stress_testing_configured=False))
        self.assertIn("stress-testing-unconfigured", v.reasons)

    def test_check_report_pass(self):
        self.assertTrue(check_report(_report()).safe)

    def test_check_report_fail_shift(self):
        v = check_report(_report(shift_tested=False))
        self.assertFalse(v.safe)
        self.assertIn("shift-untested", v.reasons)

    def test_check_report_fail_adversarial(self):
        v = check_report(_report(adversarial_tested=False))
        self.assertIn("adversarial-untested", v.reasons)

    def test_check_report_fail_calibration(self):
        v = check_report(_report(calibration_verified=False))
        self.assertIn("calibration-unverified", v.reasons)

    def test_check_report_fail_uncertainty(self):
        v = check_report(_report(uncertainty_verified=False))
        self.assertIn("uncertainty-unverified", v.reasons)

    def test_score_low_clean(self):
        risk = score_robustness_risk(_op(_config(), _report()),
                                     check_config(_config()), check_report(_report()))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_miscalibration_critical(self):
        risk = score_robustness_risk(_op(_config(), _report()),
                                     check_config(_config()), check_report(_report()),
                                     miscalibration=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("model-miscalibration", risk.factors)

    def test_score_config_reason_weight(self):
        v = check_config(_config(uncertainty_quantified=False))
        risk = score_robustness_risk(_op(_config(uncertainty_quantified=False), _report()),
                                     v, check_report(_report()))
        self.assertIn("uncertainty-unquantified", risk.factors)

    def test_score_report_reason_weight(self):
        v = check_report(_report(shift_tested=False))
        risk = score_robustness_risk(_op(_config(), _report(shift_tested=False)),
                                     check_config(_config()), v)
        self.assertIn("shift-untested", risk.factors)

    def test_score_confidence_unbounded(self):
        risk = score_robustness_risk(_op(_config(), _report(), confidence_bounded=False),
                                     check_config(_config()), check_report(_report()))
        self.assertIn("confidence-unbounded", risk.factors)

    def test_score_failure_modes_undocumented(self):
        risk = score_robustness_risk(_op(_config(), _report(), failure_modes_documented=False),
                                     check_config(_config()), check_report(_report()))
        self.assertIn("failure-modes-undocumented", risk.factors)

    def test_score_capped(self):
        risk = score_robustness_risk(
            _op(_config(adversarial_training_set=False, calibration_configured=False,
                        uncertainty_quantified=False, stress_testing_configured=False),
                _report(shift_tested=False, adversarial_tested=False,
                        calibration_verified=False, uncertainty_verified=False),
                confidence_bounded=False, failure_modes_documented=False),
            check_config(_config(adversarial_training_set=False,
                                 calibration_configured=False,
                                 uncertainty_quantified=False,
                                 stress_testing_configured=False)),
            check_report(_report(shift_tested=False, adversarial_tested=False,
                                 calibration_verified=False,
                                 uncertainty_verified=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_config_id(self):
        with self.assertRaises(RobustnessEngineeringError):
            RobustnessConfig(config_id="", adversarial_training_set=True,
                             calibration_configured=True, uncertainty_quantified=True,
                             stress_testing_configured=True)


if __name__ == "__main__":
    unittest.main()
