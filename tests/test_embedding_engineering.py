import unittest

import capri_runtime.embedding_engineering as m


class TestEmbeddingModel(unittest.TestCase):
    def test_all_healthy(self):
        e = m.EmbeddingModel("E1", True, True, True, True)
        self.assertTrue(m.check_model(e).safe)

    def test_dimension_invalid(self):
        e = m.EmbeddingModel("E2", False, True, True, True)
        v = m.check_model(e)
        self.assertFalse(v.safe)
        self.assertIn("dimension-invalid", v.reasons)

    def test_normalization_disabled(self):
        e = m.EmbeddingModel("E3", True, False, True, True)
        self.assertIn("normalization-disabled", m.check_model(e).reasons)

    def test_batching_unconfigured(self):
        e = m.EmbeddingModel("E4", True, True, False, True)
        self.assertIn("batching-unconfigured", m.check_model(e).reasons)

    def test_quality_unverified(self):
        e = m.EmbeddingModel("E5", True, True, True, False)
        self.assertIn("quality-unverified", m.check_model(e).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.EmbeddingError):
            m.EmbeddingModel("  ", True, True, True, True)


class TestEmbeddingIndex(unittest.TestCase):
    def test_all_healthy(self):
        i = m.VectorIndex("I1", True, True, True, True)
        self.assertTrue(m.check_index(i).safe)

    def test_vectors_not_indexed(self):
        i = m.VectorIndex("I2", False, True, True, True)
        self.assertFalse(m.check_index(i).safe)

    def test_index_not_searchable(self):
        i = m.VectorIndex("I3", True, False, True, True)
        self.assertIn("index-not-searchable", m.check_index(i).reasons)

    def test_recall_unverified(self):
        i = m.VectorIndex("I4", True, True, False, True)
        self.assertIn("recall-unverified", m.check_index(i).reasons)

    def test_distance_metric_unset(self):
        i = m.VectorIndex("I5", True, True, True, False)
        self.assertIn("distance-metric-unset", m.check_index(i).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.EmbeddingError):
            m.VectorIndex("", True, True, True, True)


class TestEmbeddingQuery(unittest.TestCase):
    def _q(self):
        e = m.EmbeddingModel("E", True, True, True, True)
        i = m.VectorIndex("I", True, True, True, True)
        return m.SimilarityQuery("Q1", e, i, True, True)

    def test_healthy_score_low(self):
        q = self._q()
        score = m.score_embedding_risk(q, m.check_model(q.model), m.check_index(q.index))
        self.assertEqual(score.score, 0.0)
        self.assertEqual(score.level, "low")

    def test_degradation_penalty(self):
        q = self._q()
        score = m.score_embedding_risk(q, m.check_model(q.model),
                                       m.check_index(q.index), degradation=True)
        self.assertEqual(score.score, 30.0)
        self.assertIn("embedding-degradation", score.factors)

    def test_top_k_invalid(self):
        e = m.EmbeddingModel("E", True, True, True, True)
        i = m.VectorIndex("I", True, True, True, True)
        q = m.SimilarityQuery("Q", e, i, False, True)
        score = m.score_embedding_risk(q, m.check_model(e), m.check_index(i))
        self.assertEqual(score.score, 15.0)

    def test_results_unnormalized(self):
        e = m.EmbeddingModel("E", True, True, True, True)
        i = m.VectorIndex("I", True, True, True, True)
        q = m.SimilarityQuery("Q", e, i, True, False)
        score = m.score_embedding_risk(q, m.check_model(e), m.check_index(i))
        self.assertEqual(score.score, 10.0)

    def test_capped_at_100(self):
        e = m.EmbeddingModel("E", False, False, False, False)
        i = m.VectorIndex("I", False, False, False, False)
        q = m.SimilarityQuery("Q", e, i, False, False)
        score = m.score_embedding_risk(q, m.check_model(e), m.check_index(i),
                                       degradation=True)
        self.assertEqual(score.score, 100.0)
        self.assertEqual(score.level, "critical")

    def test_empty_query_id(self):
        e = m.EmbeddingModel("E", True, True, True, True)
        i = m.VectorIndex("I", True, True, True, True)
        with self.assertRaises(m.EmbeddingError):
            m.SimilarityQuery("  ", e, i, True, True)


if __name__ == "__main__":
    unittest.main()
