import unittest

import capri_runtime.llm_evaluation as m


class TestLlmEvalCase(unittest.TestCase):
    def test_all_healthy(self):
        c = m.EvalCase("C1", True, True, True, True)
        self.assertTrue(m.check_case(c).safe)

    def test_prompt_missing(self):
        c = m.EvalCase("C2", False, True, True, True)
        v = m.check_case(c)
        self.assertFalse(v.safe)
        self.assertIn("case-prompt-missing", v.reasons)

    def test_expected_missing(self):
        c = m.EvalCase("C3", True, False, True, True)
        self.assertIn("case-expected-missing", m.check_case(c).reasons)

    def test_nondeterministic(self):
        c = m.EvalCase("C4", True, True, False, True)
        self.assertIn("case-nondeterministic", m.check_case(c).reasons)

    def test_rubric_undefined(self):
        c = m.EvalCase("C5", True, True, True, False)
        self.assertIn("case-rubric-undefined", m.check_case(c).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.LlmEvalError):
            m.EvalCase("  ", True, True, True, True)


class TestLlmEvalMetric(unittest.TestCase):
    def test_all_healthy(self):
        mt = m.EvalMetric("M1", True, True, True, True)
        self.assertTrue(m.check_metric(mt).safe)

    def test_metric_undefined(self):
        mt = m.EvalMetric("M2", False, True, True, True)
        self.assertFalse(m.check_metric(mt).safe)

    def test_value_nonfinite(self):
        mt = m.EvalMetric("M3", True, False, True, True)
        self.assertIn("metric-value-nonfinite", m.check_metric(mt).reasons)

    def test_threshold_unset(self):
        mt = m.EvalMetric("M4", True, True, False, True)
        self.assertIn("metric-threshold-unset", m.check_metric(mt).reasons)

    def test_aggregation_invalid(self):
        mt = m.EvalMetric("M5", True, True, True, False)
        self.assertIn("metric-aggregation-invalid", m.check_metric(mt).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.LlmEvalError):
            m.EvalMetric("", True, True, True, True)


class TestLlmEvalSuite(unittest.TestCase):
    def _suite(self):
        c = m.EvalCase("C", True, True, True, True)
        mt = m.EvalMetric("M", True, True, True, True)
        return m.EvalSuite("S1", c, mt, True, True)

    def test_healthy_score_low(self):
        s = self._suite()
        score = m.score_eval_risk(s, m.check_case(s.case), m.check_metric(s.metric))
        self.assertEqual(score.score, 0.0)
        self.assertEqual(score.level, "low")

    def test_regression_penalty(self):
        s = self._suite()
        score = m.score_eval_risk(s, m.check_case(s.case), m.check_metric(s.metric),
                                  regression=True)
        self.assertEqual(score.score, 30.0)
        self.assertIn("eval-regression", score.factors)

    def test_coverage_insufficient(self):
        c = m.EvalCase("C", True, True, True, True)
        mt = m.EvalMetric("M", True, True, True, True)
        s = m.EvalSuite("S", c, mt, False, True)
        score = m.score_eval_risk(s, m.check_case(c), m.check_metric(mt))
        self.assertEqual(score.score, 15.0)

    def test_regression_ungated(self):
        c = m.EvalCase("C", True, True, True, True)
        mt = m.EvalMetric("M", True, True, True, True)
        s = m.EvalSuite("S", c, mt, True, False)
        score = m.score_eval_risk(s, m.check_case(c), m.check_metric(mt))
        self.assertEqual(score.score, 10.0)

    def test_capped_at_100(self):
        c = m.EvalCase("C", False, False, False, False)
        mt = m.EvalMetric("M", False, False, False, False)
        s = m.EvalSuite("S", c, mt, False, False)
        score = m.score_eval_risk(s, m.check_case(c), m.check_metric(mt),
                                  regression=True)
        self.assertEqual(score.score, 100.0)
        self.assertEqual(score.level, "critical")

    def test_empty_suite_id(self):
        c = m.EvalCase("C", True, True, True, True)
        mt = m.EvalMetric("M", True, True, True, True)
        with self.assertRaises(m.LlmEvalError):
            m.EvalSuite("  ", c, mt, True, True)


if __name__ == "__main__":
    unittest.main()
