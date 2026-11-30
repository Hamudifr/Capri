import unittest

import capri_runtime.rag_engineering as m


class TestRagChunk(unittest.TestCase):
    def test_all_healthy(self):
        c = m.DocumentChunk("C1", True, True, True, True)
        self.assertTrue(m.check_chunk(c).safe)

    def test_text_missing(self):
        c = m.DocumentChunk("C2", False, True, True, True)
        v = m.check_chunk(c)
        self.assertFalse(v.safe)
        self.assertIn("chunk-text-missing", v.reasons)

    def test_metadata_missing(self):
        c = m.DocumentChunk("C3", True, False, True, True)
        self.assertIn("chunk-metadata-missing", m.check_chunk(c).reasons)

    def test_chunk_size_invalid(self):
        c = m.DocumentChunk("C4", True, True, False, True)
        self.assertIn("chunk-size-invalid", m.check_chunk(c).reasons)

    def test_overlap_unconfigured(self):
        c = m.DocumentChunk("C5", True, True, True, False)
        self.assertIn("chunk-overlap-unconfigured", m.check_chunk(c).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.RagError):
            m.DocumentChunk("  ", True, True, True, True)


class TestRagIndex(unittest.TestCase):
    def test_all_healthy(self):
        i = m.RetrievalIndex("I1", True, True, True, True)
        self.assertTrue(m.check_index(i).safe)

    def test_embeddings_not_built(self):
        i = m.RetrievalIndex("I2", False, True, True, True)
        self.assertFalse(m.check_index(i).safe)

    def test_index_not_searchable(self):
        i = m.RetrievalIndex("I3", True, False, True, True)
        self.assertIn("index-not-searchable", m.check_index(i).reasons)

    def test_index_stale(self):
        i = m.RetrievalIndex("I4", True, True, False, True)
        self.assertIn("index-stale", m.check_index(i).reasons)

    def test_reranker_disabled(self):
        i = m.RetrievalIndex("I5", True, True, True, False)
        self.assertIn("reranker-disabled", m.check_index(i).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.RagError):
            m.RetrievalIndex("", True, True, True, True)


class TestRagQuery(unittest.TestCase):
    def _q(self):
        c = m.DocumentChunk("C", True, True, True, True)
        i = m.RetrievalIndex("I", True, True, True, True)
        return m.RagQuery("Q1", c, i, True, True)

    def test_healthy_score_low(self):
        q = self._q()
        score = m.score_rag_risk(q, m.check_chunk(q.chunk), m.check_index(q.index))
        self.assertEqual(score.score, 0.0)
        self.assertEqual(score.level, "low")

    def test_retrieval_failure_penalty(self):
        q = self._q()
        score = m.score_rag_risk(q, m.check_chunk(q.chunk), m.check_index(q.index),
                                 retrieval_failure=True)
        self.assertEqual(score.score, 30.0)
        self.assertIn("retrieval-failure", score.factors)

    def test_top_k_invalid(self):
        c = m.DocumentChunk("C", True, True, True, True)
        i = m.RetrievalIndex("I", True, True, True, True)
        q = m.RagQuery("Q", c, i, False, True)
        score = m.score_rag_risk(q, m.check_chunk(c), m.check_index(i))
        self.assertEqual(score.score, 15.0)

    def test_grounding_uncited(self):
        c = m.DocumentChunk("C", True, True, True, True)
        i = m.RetrievalIndex("I", True, True, True, True)
        q = m.RagQuery("Q", c, i, True, False)
        score = m.score_rag_risk(q, m.check_chunk(c), m.check_index(i))
        self.assertEqual(score.score, 10.0)

    def test_capped_at_100(self):
        c = m.DocumentChunk("C", False, False, False, False)
        i = m.RetrievalIndex("I", False, False, False, False)
        q = m.RagQuery("Q", c, i, False, False)
        score = m.score_rag_risk(q, m.check_chunk(c), m.check_index(i),
                                 retrieval_failure=True)
        self.assertEqual(score.score, 100.0)
        self.assertEqual(score.level, "critical")

    def test_empty_query_id(self):
        c = m.DocumentChunk("C", True, True, True, True)
        i = m.RetrievalIndex("I", True, True, True, True)
        with self.assertRaises(m.RagError):
            m.RagQuery("  ", c, i, True, True)


if __name__ == "__main__":
    unittest.main()
