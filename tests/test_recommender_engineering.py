import unittest

from capri_runtime.recommender_engineering import (
    RecommenderConfig, RecommenderOperation, RecommenderRun,
    RecommenderEngineeringError, check_config, check_run, score_recommender_risk,
)


def _config(**over):
    base = dict(config_id="cfg-1", candidate_generation_configured=True,
                ranking_model_selected=True, feedback_loop_configured=True,
                cold_start_handling_configured=True)
    base.update(over)
    return RecommenderConfig(**base)


def _run(config, **over):
    base = dict(run_id="run-1", config=config, recommendations_verified=True,
                ranking_quality_checked=True, feedback_checked=True)
    base.update(over)
    return RecommenderRun(**base)


def _op(run, **over):
    base = dict(operation_id="op-1", run=run, diversity_checked=True,
                bias_checked=True)
    base.update(over)
    return RecommenderOperation(**base)


class TestS264Recommender(unittest.TestCase):

    def test_check_config_pass(self):
        self.assertTrue(check_config(_config()).safe)

    def test_check_config_fail_generation(self):
        v = check_config(_config(candidate_generation_configured=False))
        self.assertFalse(v.safe)
        self.assertIn("generation-unconfigured", v.reasons)

    def test_check_config_fail_ranking(self):
        v = check_config(_config(ranking_model_selected=False))
        self.assertIn("ranking-unselected", v.reasons)

    def test_check_config_fail_feedback(self):
        v = check_config(_config(feedback_loop_configured=False))
        self.assertIn("feedback-unconfigured", v.reasons)

    def test_check_config_fail_cold(self):
        v = check_config(_config(cold_start_handling_configured=False))
        self.assertIn("cold-start-unconfigured", v.reasons)

    def test_check_run_pass(self):
        self.assertTrue(check_run(_run(_config())).safe)

    def test_check_run_fail_verified(self):
        v = check_run(_run(_config(), recommendations_verified=False))
        self.assertFalse(v.safe)
        self.assertIn("recommendations-unverified", v.reasons)

    def test_check_run_fail_quality(self):
        v = check_run(_run(_config(), ranking_quality_checked=False))
        self.assertIn("quality-unchecked", v.reasons)

    def test_check_run_fail_feedback(self):
        v = check_run(_run(_config(), feedback_checked=False))
        self.assertIn("feedback-unchecked", v.reasons)

    def test_score_low_clean(self):
        risk = score_recommender_risk(_op(_run(_config())),
                                      check_config(_config()), check_run(_run(_config())))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_failure_critical(self):
        risk = score_recommender_risk(_op(_run(_config())),
                                      check_config(_config()), check_run(_run(_config())),
                                      recommendation_failure=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("recommendation-failure", risk.factors)

    def test_score_config_reason_weight(self):
        v = check_config(_config(ranking_model_selected=False))
        risk = score_recommender_risk(_op(_run(_config(ranking_model_selected=False))),
                                      v, check_run(_run(_config())))
        self.assertIn("ranking-unselected", risk.factors)

    def test_score_run_reason_weight(self):
        v = check_run(_run(_config(), ranking_quality_checked=False))
        risk = score_recommender_risk(_op(_run(_config(), ranking_quality_checked=False)),
                                      check_config(_config()), v)
        self.assertIn("quality-unchecked", risk.factors)

    def test_score_diversity_unchecked(self):
        risk = score_recommender_risk(_op(_run(_config()), diversity_checked=False),
                                      check_config(_config()), check_run(_run(_config())))
        self.assertIn("diversity-unchecked", risk.factors)

    def test_score_bias_unchecked(self):
        risk = score_recommender_risk(_op(_run(_config()), bias_checked=False),
                                      check_config(_config()), check_run(_run(_config())))
        self.assertIn("bias-unchecked", risk.factors)

    def test_score_capped(self):
        risk = score_recommender_risk(
            _op(_run(_config(candidate_generation_configured=False,
                             ranking_model_selected=False, feedback_loop_configured=False,
                             cold_start_handling_configured=False),
                    recommendations_verified=False, ranking_quality_checked=False,
                    feedback_checked=False),
                diversity_checked=False, bias_checked=False),
            check_config(_config(candidate_generation_configured=False,
                                 ranking_model_selected=False, feedback_loop_configured=False,
                                 cold_start_handling_configured=False)),
            check_run(_run(_config(candidate_generation_configured=False,
                                   ranking_model_selected=False,
                                   feedback_loop_configured=False,
                                   cold_start_handling_configured=False),
                           recommendations_verified=False, ranking_quality_checked=False,
                           feedback_checked=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_config_id(self):
        with self.assertRaises(RecommenderEngineeringError):
            RecommenderConfig(config_id="", candidate_generation_configured=True,
                              ranking_model_selected=True,
                              feedback_loop_configured=True,
                              cold_start_handling_configured=True)


if __name__ == "__main__":
    unittest.main()
