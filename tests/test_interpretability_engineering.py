import unittest

from capri_runtime.interpretability_engineering import (
    ExplanationConfig, ExplanationReport,
    InterpretabilityError, InterpretabilityOperation,
    check_config, check_report, score_interpretability_risk,
)


def _config(**over):
    base = dict(config_id="cfg-1", method_selected=True, coverage_configured=True,
                stability_configured=True, fidelity_configured=True)
    base.update(over)
    return ExplanationConfig(**base)


def _report(**over):
    base = dict(report_id="rep-1", explanation_present=True, feature_mapped=True,
                fidelity_verified=True, stability_verified=True)
    base.update(over)
    return ExplanationReport(**base)


def _op(config, report, **over):
    base = dict(operation_id="op-1", config=config, report=report,
                faithful=True, decision_traceable=True)
    base.update(over)
    return InterpretabilityOperation(**base)


class TestS232Interpretability(unittest.TestCase):

    def test_check_config_pass(self):
        self.assertTrue(check_config(_config()).safe)

    def test_check_config_fail_method(self):
        v = check_config(_config(method_selected=False))
        self.assertFalse(v.safe)
        self.assertIn("method-unselected", v.reasons)

    def test_check_config_fail_coverage(self):
        v = check_config(_config(coverage_configured=False))
        self.assertIn("coverage-unconfigured", v.reasons)

    def test_check_config_fail_stability(self):
        v = check_config(_config(stability_configured=False))
        self.assertIn("stability-unconfigured", v.reasons)

    def test_check_config_fail_fidelity(self):
        v = check_config(_config(fidelity_configured=False))
        self.assertIn("fidelity-unconfigured", v.reasons)

    def test_check_report_pass(self):
        self.assertTrue(check_report(_report()).safe)

    def test_check_report_fail_present(self):
        v = check_report(_report(explanation_present=False))
        self.assertFalse(v.safe)
        self.assertIn("explanation-missing", v.reasons)

    def test_check_report_fail_feature(self):
        v = check_report(_report(feature_mapped=False))
        self.assertIn("feature-unmapped", v.reasons)

    def test_check_report_fail_fidelity(self):
        v = check_report(_report(fidelity_verified=False))
        self.assertIn("fidelity-unverified", v.reasons)

    def test_check_report_fail_stability(self):
        v = check_report(_report(stability_verified=False))
        self.assertIn("stability-unverified", v.reasons)

    def test_score_low_clean(self):
        risk = score_interpretability_risk(_op(_config(), _report()),
                                           check_config(_config()),
                                           check_report(_report()))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_unfaithful_critical(self):
        risk = score_interpretability_risk(_op(_config(), _report()),
                                           check_config(_config()),
                                           check_report(_report()),
                                           unfaithful=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("explanation-unfaithful", risk.factors)

    def test_score_config_reason_weight(self):
        v = check_config(_config(method_selected=False))
        risk = score_interpretability_risk(_op(_config(method_selected=False), _report()),
                                           v, check_report(_report()))
        self.assertIn("method-unselected", risk.factors)

    def test_score_report_reason_weight(self):
        v = check_report(_report(feature_mapped=False))
        risk = score_interpretability_risk(_op(_config(), _report(feature_mapped=False)),
                                           check_config(_config()), v)
        self.assertIn("feature-unmapped", risk.factors)

    def test_score_faithfulness_unverified(self):
        risk = score_interpretability_risk(_op(_config(), _report(), faithful=False),
                                           check_config(_config()), check_report(_report()))
        self.assertIn("faithfulness-unverified", risk.factors)

    def test_score_decision_untraceable(self):
        risk = score_interpretability_risk(_op(_config(), _report(), decision_traceable=False),
                                           check_config(_config()), check_report(_report()))
        self.assertIn("decision-untraceable", risk.factors)

    def test_score_capped(self):
        risk = score_interpretability_risk(
            _op(_config(method_selected=False, coverage_configured=False,
                        stability_configured=False, fidelity_configured=False),
                _report(explanation_present=False, feature_mapped=False,
                        fidelity_verified=False, stability_verified=False),
                faithful=False, decision_traceable=False),
            check_config(_config(method_selected=False, coverage_configured=False,
                                 stability_configured=False, fidelity_configured=False)),
            check_report(_report(explanation_present=False, feature_mapped=False,
                                 fidelity_verified=False, stability_verified=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_config_id(self):
        with self.assertRaises(InterpretabilityError):
            ExplanationConfig(config_id="", method_selected=True,
                              coverage_configured=True, stability_configured=True,
                              fidelity_configured=True)


if __name__ == "__main__":
    unittest.main()
