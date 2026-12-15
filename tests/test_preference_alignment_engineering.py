import unittest

from capri_runtime.preference_alignment_engineering import (
    AlignmentConfig, AlignmentOperation, AlignmentRun,
    PreferenceAlignmentError, check_config, check_run, score_alignment_risk,
)


def _config(**over):
    base = dict(config_id="cfg-1", feedback_sourced=True,
                preference_data_verified=True, alignment_algorithm_set=True,
                safety_guardrails_set=True)
    base.update(over)
    return AlignmentConfig(**base)


def _run(config, **over):
    base = dict(run_id="run-1", config=config, reward_model_verified=True,
                preference_consistency_checked=True, oversight_active=True)
    base.update(over)
    return AlignmentRun(**base)


def _op(run, **over):
    base = dict(operation_id="op-1", run=run, distribution_covered=True,
                regressive_checked=True)
    base.update(over)
    return AlignmentOperation(**base)


class TestS242PreferenceAlignment(unittest.TestCase):

    def test_check_config_pass(self):
        self.assertTrue(check_config(_config()).safe)

    def test_check_config_fail_feedback(self):
        v = check_config(_config(feedback_sourced=False))
        self.assertFalse(v.safe)
        self.assertIn("feedback-unsourced", v.reasons)

    def test_check_config_fail_data(self):
        v = check_config(_config(preference_data_verified=False))
        self.assertIn("preference-data-unverified", v.reasons)

    def test_check_config_fail_algorithm(self):
        v = check_config(_config(alignment_algorithm_set=False))
        self.assertIn("alignment-algorithm-unset", v.reasons)

    def test_check_config_fail_guardrails(self):
        v = check_config(_config(safety_guardrails_set=False))
        self.assertIn("safety-guardrails-unset", v.reasons)

    def test_check_run_pass(self):
        self.assertTrue(check_run(_run(_config())).safe)

    def test_check_run_fail_reward(self):
        v = check_run(_run(_config(), reward_model_verified=False))
        self.assertFalse(v.safe)
        self.assertIn("reward-model-unverified", v.reasons)

    def test_check_run_fail_consistency(self):
        v = check_run(_run(_config(), preference_consistency_checked=False))
        self.assertIn("preference-consistency-unchecked", v.reasons)

    def test_check_run_fail_oversight(self):
        v = check_run(_run(_config(), oversight_active=False))
        self.assertIn("oversight-inactive", v.reasons)

    def test_score_low_clean(self):
        risk = score_alignment_risk(_op(_run(_config())),
                                    check_config(_config()), check_run(_run(_config())))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_misalignment_critical(self):
        risk = score_alignment_risk(_op(_run(_config())),
                                    check_config(_config()), check_run(_run(_config())),
                                    misalignment=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("alignment-misalignment", risk.factors)

    def test_score_config_reason_weight(self):
        v = check_config(_config(feedback_sourced=False))
        risk = score_alignment_risk(_op(_run(_config(feedback_sourced=False))),
                                    v, check_run(_run(_config())))
        self.assertIn("feedback-unsourced", risk.factors)

    def test_score_run_reason_weight(self):
        v = check_run(_run(_config(), oversight_active=False))
        risk = score_alignment_risk(_op(_run(_config(), oversight_active=False)),
                                    check_config(_config()), v)
        self.assertIn("oversight-inactive", risk.factors)

    def test_score_distribution_uncovered(self):
        risk = score_alignment_risk(_op(_run(_config()), distribution_covered=False),
                                    check_config(_config()), check_run(_run(_config())))
        self.assertIn("distribution-uncovered", risk.factors)

    def test_score_regression_unchecked(self):
        risk = score_alignment_risk(_op(_run(_config()), regressive_checked=False),
                                    check_config(_config()), check_run(_run(_config())))
        self.assertIn("regression-unchecked", risk.factors)

    def test_score_capped(self):
        risk = score_alignment_risk(
            _op(_run(_config(feedback_sourced=False, preference_data_verified=False,
                             alignment_algorithm_set=False,
                             safety_guardrails_set=False),
                    reward_model_verified=False, preference_consistency_checked=False,
                    oversight_active=False),
                distribution_covered=False, regressive_checked=False),
            check_config(_config(feedback_sourced=False, preference_data_verified=False,
                                 alignment_algorithm_set=False,
                                 safety_guardrails_set=False)),
            check_run(_run(_config(feedback_sourced=False, preference_data_verified=False,
                                   alignment_algorithm_set=False,
                                   safety_guardrails_set=False),
                           reward_model_verified=False,
                           preference_consistency_checked=False,
                           oversight_active=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_config_id(self):
        with self.assertRaises(PreferenceAlignmentError):
            AlignmentConfig(config_id="", feedback_sourced=True,
                            preference_data_verified=True, alignment_algorithm_set=True,
                            safety_guardrails_set=True)


if __name__ == "__main__":
    unittest.main()
