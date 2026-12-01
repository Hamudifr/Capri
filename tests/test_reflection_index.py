"""Tests for capri_runtime.reflection_index - relevance-ranked retrieval."""
from __future__ import annotations

import unittest

from capri_runtime.proof import ProofClaim, ProofReport, REFUTED
from capri_runtime.reflection_index import (
    ReflectionIndex,
    ReflectionRetrievalError,
    RetrievalHit,
)
from capri_runtime.reflection_memory import ReflectionStore


def _add(store, subject, critique, agent, capability):
    claim = ProofClaim(statement=subject, claim_type="logical", confidence=0.5,
                       claim_id=subject)
    report = ProofReport(claim_id=subject, statement=subject, status=REFUTED,
                         score=0.0, suggested_confidence=0.0,
                         verifier_name="test", problems=())
    store.reflect_on_failure(
        claim, report, agent=agent, capability=capability,
        reflect=lambda c, r, a, cap: critique)


def _seeded_store():
    store = ReflectionStore()
    _add(store, "build one failed",
         "the build step timed out on resource starvation", "amalfi", "build")
    _add(store, "fetch data failed",
         "the source adapter returned a malformed payload", "furore", "fetch")
    _add(store, "build two failed",
         "the build step hit a missing dependency", "minori", "build")
    return store


class ReflectionIndexConstructionTests(unittest.TestCase):

    def test_valid_store(self) -> None:
        idx = ReflectionIndex(ReflectionStore())
        self.assertEqual(len(idx), 0)
        self.assertTrue(idx.is_empty)

    def test_invalid_store_rejected(self) -> None:
        with self.assertRaises(ReflectionRetrievalError):
            ReflectionIndex("not-a-store")

    def test_refresh_is_noop(self) -> None:
        idx = ReflectionIndex(ReflectionStore())
        idx.refresh()  # must not raise
        self.assertTrue(idx.is_empty)


class RetrieveCapabilityTests(unittest.TestCase):

    def test_capability_match_ranks_first(self) -> None:
        idx = ReflectionIndex(_seeded_store())
        hits = idx.retrieve("build the thing", capability="build")
        self.assertEqual(hits[0].reflection.source_capability, "build")
        self.assertIn("capability", hits[0].matched)

    def test_capability_match_score(self) -> None:
        idx = ReflectionIndex(_seeded_store())
        hits = idx.retrieve("unrelated query", capability="build")
        # Capability match alone is 0.5; no text overlap with "unrelated query".
        self.assertAlmostEqual(hits[0].score, 0.5, places=3)

    def test_no_capability_match_returns_other(self) -> None:
        idx = ReflectionIndex(_seeded_store())
        hits = idx.retrieve("build", capability="nonexistent")
        # No capability match; text overlap with "build" still ranks build refl.
        self.assertTrue(all(h.reflection.source_capability != "nonexistent"
                            for h in hits))


class RetrieveAgentTests(unittest.TestCase):

    def test_agent_match_ranks_first(self) -> None:
        idx = ReflectionIndex(_seeded_store())
        hits = idx.retrieve("anything", agent="amalfi")
        self.assertEqual(hits[0].reflection.source_agent, "amalfi")
        self.assertIn("agent", hits[0].matched)

    def test_agent_match_score(self) -> None:
        idx = ReflectionIndex(_seeded_store())
        hits = idx.retrieve("zzz no overlap", agent="amalfi")
        self.assertAlmostEqual(hits[0].score, 0.25, places=3)


class RetrieveTextTests(unittest.TestCase):

    def test_text_similarity_surfaces_relevant(self) -> None:
        idx = ReflectionIndex(_seeded_store())
        hits = idx.retrieve("resource starvation caused a timeout")
        self.assertIn("text", hits[0].matched)
        self.assertIn("starvation", hits[0].reflection.critique)

    def test_text_similarity_no_overlap(self) -> None:
        idx = ReflectionIndex(_seeded_store())
        hits = idx.retrieve("zzz qqq xxx")
        # No metadata, no text overlap -> all scores zero, but still returns
        # up to limit (most recent first).
        self.assertTrue(all(h.score == 0.0 for h in hits))


class RetrieveCombinedTests(unittest.TestCase):

    def test_combined_score(self) -> None:
        idx = ReflectionIndex(_seeded_store())
        hits = idx.retrieve("build timeout resource", capability="build", agent="amalfi")
        # 0.5 (cap) + 0.25 (agent) + text overlap.
        self.assertGreater(hits[0].score, 0.75)
        self.assertEqual(set(hits[0].matched), {"capability", "agent", "text"})

    def test_limit_respected(self) -> None:
        idx = ReflectionIndex(_seeded_store())
        hits = idx.retrieve("build", capability="build", limit=2)
        self.assertEqual(len(hits), 2)

    def test_default_limit(self) -> None:
        idx = ReflectionIndex(_seeded_store())
        hits = idx.retrieve("build", capability="build")
        self.assertLessEqual(len(hits), 5)

    def test_recency_tiebreak(self) -> None:
        # Two build reflections with identical capability match and no text
        # overlap with the query: the newer one (minori) ranks first.
        idx = ReflectionIndex(_seeded_store())
        hits = idx.retrieve("zzz", capability="build")
        self.assertEqual(hits[0].reflection.source_agent, "minori")


class RetrieveValidationTests(unittest.TestCase):

    def test_invalid_query_rejected(self) -> None:
        idx = ReflectionIndex(_seeded_store())
        with self.assertRaises(ReflectionRetrievalError):
            idx.retrieve("x" * 3000)

    def test_invalid_limit_rejected(self) -> None:
        idx = ReflectionIndex(_seeded_store())
        with self.assertRaises(ReflectionRetrievalError):
            idx.retrieve("x", limit=0)
        with self.assertRaises(ReflectionRetrievalError):
            idx.retrieve("x", limit=100)

    def test_empty_store_returns_empty(self) -> None:
        idx = ReflectionIndex(ReflectionStore())
        self.assertEqual(idx.retrieve("anything"), ())


class RetrievalHitValidationTests(unittest.TestCase):

    def test_invalid_hit_rejected(self) -> None:
        with self.assertRaises(ReflectionRetrievalError):
            RetrievalHit(reflection="not", score=0.5, matched=())

    def test_invalid_score_rejected(self) -> None:
        r = _seeded_store().all()[0]
        with self.assertRaises(ReflectionRetrievalError):
            RetrievalHit(reflection=r, score=1.5, matched=())


if __name__ == "__main__":
    unittest.main()
