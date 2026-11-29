"""Tests for the fast memory retrieval engine."""
from __future__ import annotations

import unittest

from capri_runtime.memory_retrieval import (
    _MAX_DOCS,
    MemoryDoc,
    MemoryIndex,
    MemoryRetrievalError,
)


def _doc(doc_id: str, text: str, **meta) -> MemoryDoc:
    return MemoryDoc(doc_id=doc_id, text=text, metadata=meta)


class TokenizationTests(unittest.TestCase):
    def test_stopwords_removed(self) -> None:
        idx = MemoryIndex()
        idx.add(_doc("d1", "the revenue of apple"))
        hits = idx.retrieve("revenue")
        self.assertEqual(len(hits), 1)

    def test_case_insensitive(self) -> None:
        idx = MemoryIndex()
        idx.add(_doc("d1", "Apple Revenue"))
        self.assertEqual(len(idx.retrieve("APPLE revenue")), 1)

    def test_empty_query_returns_nothing(self) -> None:
        idx = MemoryIndex()
        idx.add(_doc("d1", "apple revenue"))
        self.assertEqual(idx.retrieve("   "), ())


class RetrievalTests(unittest.TestCase):
    def setUp(self) -> None:
        self.idx = MemoryIndex([
            _doc("d-rev", "Apple Inc. reports Revenues of 394328 million USD"),
            _doc("d-assets", "Apple Inc. reports Assets of 352755 million USD"),
            _doc("d-mac", "Federal Reserve publishes CPI macroeconomic index"),
        ])

    def test_ranks_relevant_first(self) -> None:
        hits = self.idx.retrieve("Apple revenue")
        self.assertTrue(hits)
        self.assertEqual(hits[0].doc_id, "d-rev")

    def test_assets_query_ranks_assets(self) -> None:
        hits = self.idx.retrieve("Apple assets balance sheet")
        self.assertEqual(hits[0].doc_id, "d-assets")

    def test_top_k_bounded(self) -> None:
        hits = self.idx.retrieve("Apple", top_k=2)
        self.assertLessEqual(len(hits), 2)

    def test_irrelevant_query_low_score(self) -> None:
        hits = self.idx.retrieve("quantum entanglement")
        # No overlap -> no hits above zero.
        self.assertEqual(hits, ())

    def test_score_in_unit_range(self) -> None:
        for hit in self.idx.retrieve("Apple revenue"):
            self.assertGreaterEqual(hit.score, 0.0)
            self.assertLessEqual(hit.score, 1.0)

    def test_deterministic_tie_break(self) -> None:
        idx = MemoryIndex([
            _doc("b", "apple fruit"),
            _doc("a", "apple fruit"),
        ])
        hits = idx.retrieve("apple")
        # Equal scores -> stable doc_id order.
        self.assertEqual([h.doc_id for h in hits], ["a", "b"])

    def test_metadata_carried(self) -> None:
        hits = self.idx.retrieve("Apple revenue")
        self.assertEqual(hits[0].doc_id, "d-rev")
        self.assertIn("Apple", hits[0].text)


class IndexManagementTests(unittest.TestCase):
    def test_remove_doc(self) -> None:
        idx = MemoryIndex([_doc("d1", "apple revenue")])
        self.assertTrue(idx.remove("d1"))
        self.assertEqual(idx.size, 0)
        self.assertFalse(idx.remove("d1"))

    def test_re_add_updates(self) -> None:
        idx = MemoryIndex([_doc("d1", "apple revenue")])
        idx.add(_doc("d1", "banana fruit"))
        self.assertEqual(idx.size, 1)
        hits = idx.retrieve("banana")
        self.assertEqual(hits[0].doc_id, "d1")

    def test_index_limit(self) -> None:
        idx = MemoryIndex()
        for i in range(_MAX_DOCS):
            idx.add(_doc(f"d{i}", f"doc {i}"))
        self.assertEqual(idx.size, _MAX_DOCS)
        # The next add raises.
        with self.assertRaises(MemoryRetrievalError):
            idx.add(_doc("d-overflow", "overflow"))

    def test_invalid_doc_rejected(self) -> None:
        idx = MemoryIndex()
        with self.assertRaises(MemoryRetrievalError):
            idx.add(MemoryDoc(doc_id="", text="x"))

    def test_invalid_query_rejected(self) -> None:
        idx = MemoryIndex([_doc("d1", "apple")])
        with self.assertRaises(MemoryRetrievalError):
            idx.retrieve("x" * 600)

    def test_invalid_top_k(self) -> None:
        idx = MemoryIndex([_doc("d1", "apple")])
        with self.assertRaises(MemoryRetrievalError):
            idx.retrieve("apple", top_k=0)


class FromFactsTests(unittest.TestCase):
    def test_from_extracted_facts(self) -> None:
        from capri_runtime.fact_extraction import extract_from_structured
        fact = extract_from_structured(
            {"subject": "Apple Inc.", "predicate": "reports_Revenues",
             "value": "394328"},
            source="sec-edgar",
        )
        idx = MemoryIndex().from_facts((fact,))
        hits = idx.retrieve("Apple revenue")
        self.assertTrue(hits)
        self.assertEqual(hits[0].metadata["source"], "sec-edgar")


if __name__ == "__main__":
    unittest.main()
