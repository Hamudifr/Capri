"""Tests for capri_runtime.iterative_retrieval - progressive refinement."""
from __future__ import annotations

import unittest

from capri_runtime.iterative_retrieval import (
    HIGH_THRESHOLD,
    MID_THRESHOLD,
    IterativeRetrievalError,
    IterativeRetriever,
)
from capri_runtime.proof import ProofClaim, ProofReport, REFUTED
from capri_runtime.reflection_index import ReflectionIndex
from capri_runtime.reflection_memory import ReflectionStore


def _add(store, subject, critique, agent, capability):
    claim = ProofClaim(statement=subject, claim_type="logical", confidence=0.5,
                       claim_id=subject)
    report = ProofReport(claim_id=subject, statement=subject, status=REFUTED,
                         score=0.0, suggested_confidence=0.0,
                         verifier_name="test", problems=())
    store.reflect_on_failure(claim, report, agent=agent, capability=capability,
                             reflect=lambda c, r, a, cap: critique)


def _seeded_index():
    store = ReflectionStore(max_size=64)
    _add(store, "build one failed",
         "the build step timed out on resource starvation", "amalfi", "build")
    _add(store, "build two failed",
         "the build step hit a missing dependency", "minori", "build")
    _add(store, "fetch data failed",
         "the source adapter returned a malformed payload", "furore", "fetch")
    _add(store, "build three failed",
         "build crashed on memory starvation under load", "procida", "build")
    _add(store, "deploy failed",
         "deployment rolled back due to config error", "torre", "deploy")
    return ReflectionIndex(store)


class ConstructionTests(unittest.TestCase):

    def test_valid(self) -> None:
        it = IterativeRetriever(_seeded_index())
        self.assertIs(it.index, it._index)

    def test_invalid_index_rejected(self) -> None:
        with self.assertRaises(IterativeRetrievalError):
            IterativeRetriever("not-an-index")

    def test_invalid_cycles_rejected(self) -> None:
        with self.assertRaises(IterativeRetrievalError):
            IterativeRetriever(_seeded_index(), max_cycles=0)
        with self.assertRaises(IterativeRetrievalError):
            IterativeRetriever(_seeded_index(), max_cycles=10)

    def test_invalid_threshold_rejected(self) -> None:
        with self.assertRaises(IterativeRetrievalError):
            IterativeRetriever(_seeded_index(), high_threshold=1.5)
        with self.assertRaises(IterativeRetrievalError):
            IterativeRetriever(_seeded_index(), mid_threshold=-0.1)


class RetrievalTests(unittest.TestCase):

    def test_capability_scoped_surfaces_relevant(self) -> None:
        it = IterativeRetriever(_seeded_index())
        hits = it.retrieve("build timeout starvation", capability="build", limit=5)
        self.assertTrue(hits)
        self.assertTrue(all(h.reflection.source_capability == "build" for h in hits))
        self.assertTrue(any("starvation" in h.reflection.critique for h in hits))

    def test_text_only_finds_by_coverage(self) -> None:
        it = IterativeRetriever(_seeded_index())
        hits = it.retrieve("starvation", limit=5)
        self.assertGreaterEqual(len(hits), 2)
        self.assertTrue(all("starvation" in h.reflection.critique for h in hits))

    def test_limit_respected(self) -> None:
        it = IterativeRetriever(_seeded_index())
        self.assertEqual(len(it.retrieve("build", capability="build", limit=2)), 2)

    def test_empty_store_returns_empty(self) -> None:
        it = IterativeRetriever(ReflectionIndex(ReflectionStore()))
        self.assertEqual(it.retrieve("anything"), ())

    def test_deterministic(self) -> None:
        it = IterativeRetriever(_seeded_index())
        a = it.retrieve("build timeout starvation", capability="build", limit=5)
        b = it.retrieve("build timeout starvation", capability="build", limit=5)
        self.assertEqual(
            [h.reflection.reflection_id for h in a],
            [h.reflection.reflection_id for h in b],
        )


class RefinementTests(unittest.TestCase):

    def test_refines_to_high_relevance(self) -> None:
        # A broad query should progressively surface the most relevant lessons.
        it = IterativeRetriever(_seeded_index(), max_cycles=3, sufficient=3)
        hits = it.retrieve("build", capability="build", limit=5)
        subjects = {h.reflection.subject for h in hits}
        self.assertIn("build one failed", subjects)
        self.assertIn("build three failed", subjects)

    def test_low_relevance_excluded(self) -> None:
        # Tangential lessons (no query-token coverage) are excluded.
        it = IterativeRetriever(_seeded_index())
        hits = it.retrieve("starvation", limit=5)
        subjects = {h.reflection.subject for h in hits}
        self.assertNotIn("fetch data failed", subjects)
        self.assertNotIn("deploy failed", subjects)

    def test_multi_cycle_when_insufficient(self) -> None:
        # With a high sufficient count, the loop runs multiple cycles.
        it = IterativeRetriever(_seeded_index(), max_cycles=5, sufficient=5)
        hits = it.retrieve("build", capability="build", limit=5)
        self.assertTrue(hits)


class ValidationTests(unittest.TestCase):

    def test_invalid_query_rejected(self) -> None:
        it = IterativeRetriever(_seeded_index())
        with self.assertRaises(IterativeRetrievalError):
            it.retrieve("x" * 3000)

    def test_invalid_limit_rejected(self) -> None:
        it = IterativeRetriever(_seeded_index())
        with self.assertRaises(IterativeRetrievalError):
            it.retrieve("x", limit=0)
        with self.assertRaises(IterativeRetrievalError):
            it.retrieve("x", limit=100)


if __name__ == "__main__":
    unittest.main()
