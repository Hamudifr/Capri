import unittest

import capri_runtime.llm_inference as m


class TestLlmInferenceSampling(unittest.TestCase):
    def test_all_healthy(self):
        s = m.SamplingConfig("S1", True, True, True, True)
        self.assertTrue(m.check_sampling(s).safe)

    def test_temperature_invalid(self):
        s = m.SamplingConfig("S2", False, True, True, True)
        v = m.check_sampling(s)
        self.assertFalse(v.safe)
        self.assertIn("temperature-invalid", v.reasons)

    def test_top_p_invalid(self):
        s = m.SamplingConfig("S3", True, False, True, True)
        self.assertIn("top-p-invalid", m.check_sampling(s).reasons)

    def test_max_tokens_nonpositive(self):
        s = m.SamplingConfig("S4", True, True, False, True)
        self.assertIn("max-tokens-nonpositive", m.check_sampling(s).reasons)

    def test_repetition_penalty_invalid(self):
        s = m.SamplingConfig("S5", True, True, True, False)
        self.assertIn("repetition-penalty-invalid", m.check_sampling(s).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.LlmInferenceError):
            m.SamplingConfig("  ", True, True, True, True)


class TestLlmInferenceService(unittest.TestCase):
    def test_all_healthy(self):
        s = m.InferenceService("V1", True, True, True, True)
        self.assertTrue(m.check_service(s).safe)

    def test_model_not_loaded(self):
        s = m.InferenceService("V2", False, True, True, True)
        self.assertFalse(m.check_service(s).safe)

    def test_kv_cache_disabled(self):
        s = m.InferenceService("V3", True, False, True, True)
        self.assertIn("kv-cache-disabled", m.check_service(s).reasons)

    def test_batching_disabled(self):
        s = m.InferenceService("V4", True, True, False, True)
        self.assertIn("batching-disabled", m.check_service(s).reasons)

    def test_quantization_disabled(self):
        s = m.InferenceService("V5", True, True, True, False)
        self.assertIn("quantization-disabled", m.check_service(s).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.LlmInferenceError):
            m.InferenceService("", True, True, True, True)


class TestLlmInferenceRequest(unittest.TestCase):
    def _req(self):
        s = m.SamplingConfig("S", True, True, True, True)
        v = m.InferenceService("V", True, True, True, True)
        return m.InferenceRequest("R1", s, v, True, True)

    def test_healthy_score_low(self):
        req = self._req()
        score = m.score_inference_risk(req, m.check_sampling(req.sampling),
                                       m.check_service(req.service))
        self.assertEqual(score.score, 0.0)
        self.assertEqual(score.level, "low")

    def test_failure_penalty(self):
        req = self._req()
        score = m.score_inference_risk(req, m.check_sampling(req.sampling),
                                       m.check_service(req.service), failure=True)
        self.assertEqual(score.score, 30.0)
        self.assertIn("inference-failure", score.factors)

    def test_request_not_routed(self):
        s = m.SamplingConfig("S", True, True, True, True)
        v = m.InferenceService("V", True, True, True, True)
        req = m.InferenceRequest("R", s, v, False, True)
        score = m.score_inference_risk(req, m.check_sampling(s), m.check_service(v))
        self.assertEqual(score.score, 15.0)

    def test_budget_not_enforced(self):
        s = m.SamplingConfig("S", True, True, True, True)
        v = m.InferenceService("V", True, True, True, True)
        req = m.InferenceRequest("R", s, v, True, False)
        score = m.score_inference_risk(req, m.check_sampling(s), m.check_service(v))
        self.assertEqual(score.score, 10.0)

    def test_capped_at_100(self):
        s = m.SamplingConfig("S", False, False, False, False)
        v = m.InferenceService("V", False, False, False, False)
        req = m.InferenceRequest("R", s, v, False, False)
        score = m.score_inference_risk(req, m.check_sampling(s),
                                       m.check_service(v), failure=True)
        self.assertEqual(score.score, 100.0)
        self.assertEqual(score.level, "critical")

    def test_empty_request_id(self):
        s = m.SamplingConfig("S", True, True, True, True)
        v = m.InferenceService("V", True, True, True, True)
        with self.assertRaises(m.LlmInferenceError):
            m.InferenceRequest("  ", s, v, True, True)


if __name__ == "__main__":
    unittest.main()
