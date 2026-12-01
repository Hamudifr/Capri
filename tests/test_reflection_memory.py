"""Tests for capri_runtime.reflection_memory - the episodic reflection store.

Covers the soundness properties: learn from failure (not success), bounded
FIFO eviction, scoped retrieval, and provenance validation.
"""
from __future__ import annotations

import unittest

from capri_runtime.proof import (
    PARTIAL,
    REFUTED,
    VERIFIED,
    ProofClaim,
    ProofReport,
    _report,
)
from capri_runtime.reflection_memory import (
    Reflection,
    ReflectionMemoryError,
    ReflectionStore,
)


def make_claim(claim_id: str = "step-1") -> ProofClaim:
    return ProofClaim(
        statement="do the thing", claim_type="logical",
        confidence=0.8, claim_id=claim_id,
    )


def make_report(claim: ProofClaim, status: str, score: float = 0.0) -> ProofReport:
    return _report(claim, "v", status, score)


def _reflect(claim, report, agent, capability):
    return f"{capability} failed on {claim.claim_id}: try a different agent"


class ReflectionStoreFailureTests(unittest.TestCase):

    def test_reflect_on_refuted_stores(self):
        store = ReflectionStore(max_size=8)
        claim = make_claim()
        reflection = store.reflect_on_failure(
            claim, make_report(claim, REFUTED),
            agent="amalfi", capability="build", reflect=_reflect)
        self.assertIsNotNone(reflection)
        self.assertEqual(reflection.source_status, REFUTED)
        self.assertEqual(reflection.subject, "step-1")
        self.assertEqual(len(store), 1)

    def test_reflect_on_partial_stores(self):
        store = ReflectionStore(max_size=8)
        claim = make_claim()
        reflection = store.reflect_on_failure(
            claim, make_report(claim, PARTIAL),
            agent="furore", capability="build", reflect=_reflect)
        self.assertIsNotNone(reflection)
        self.assertEqual(reflection.source_status, PARTIAL)

    def test_reflect_on_verified_returns_none_no_fabrication(self):
        # A verified step is not a failure; no lesson should be fabricated.
        store = ReflectionStore(max_size=8)
        claim = make_claim()
        reflection = store.reflect_on_failure(
            claim, make_report(claim, VERIFIED, 0.9),
            agent="amalfi", capability="build", reflect=_reflect)
        self.assertIsNone(reflection)
        self.assertEqual(len(store), 0)

    def test_reflect_non_callable_rejected(self):
        store = ReflectionStore(max_size=8)
        claim = make_claim()
        with self.assertRaises(ReflectionMemoryError):
            store.reflect_on_failure(
                claim, make_report(claim, REFUTED),
                agent="amalfi", capability="build", reflect="not-callable")


class ReflectionStoreBoundedMemoryTests(unittest.TestCase):

    def test_fifo_eviction_at_max_size(self):
        store = ReflectionStore(max_size=3)
        for i in range(5):
            claim = make_claim(f"step-{i}")
            store.reflect_on_failure(
                claim, make_report(claim, REFUTED),
                agent=f"agent-{i}", capability="build", reflect=_reflect)
        self.assertEqual(len(store), 3)
        # Oldest two evicted; the last three remain, oldest first.
        self.assertEqual([r.subject for r in store.recent()],
                         ["step-2", "step-3", "step-4"])

    def test_max_size_one(self):
        store = ReflectionStore(max_size=1)
        for i in range(3):
            claim = make_claim(f"step-{i}")
            store.reflect_on_failure(
                claim, make_report(claim, REFUTED),
                agent="a", capability="build", reflect=_reflect)
        self.assertEqual(len(store), 1)
        self.assertEqual(store.recent()[0].subject, "step-2")

    def test_invalid_max_size_rejected(self):
        with self.assertRaises(ReflectionMemoryError):
            ReflectionStore(max_size=0)
        with self.assertRaises(ReflectionMemoryError):
            ReflectionStore(max_size=1000)


class ReflectionStoreRetrievalTests(unittest.TestCase):

    def setUp(self) -> None:
        self.store = ReflectionStore(max_size=8)
        self.c1 = make_claim("s1")
        self.c2 = make_claim("s2")
        self.store.reflect_on_failure(
            self.c1, make_report(self.c1, REFUTED),
            agent="amalfi", capability="build", reflect=_reflect)
        self.store.reflect_on_failure(
            self.c2, make_report(self.c2, PARTIAL),
            agent="furore", capability="build", reflect=_reflect)
        self.store.reflect_on_failure(
            self.c1, make_report(self.c1, REFUTED),
            agent="amalfi", capability="deploy", reflect=_reflect)

    def test_for_subject(self):
        self.assertEqual(len(self.store.for_subject("s1")), 2)
        self.assertEqual(len(self.store.for_subject("s2")), 1)
        self.assertEqual(len(self.store.for_subject("nope")), 0)

    def test_for_agent(self):
        self.assertEqual(len(self.store.for_agent("amalfi")), 2)
        self.assertEqual(len(self.store.for_agent("furore")), 1)

    def test_for_capability(self):
        self.assertEqual(len(self.store.for_capability("build")), 2)
        self.assertEqual(len(self.store.for_capability("deploy")), 1)

    def test_recent_limit(self):
        self.assertEqual(len(self.store.recent(2)), 2)
        self.assertEqual(len(self.store.recent()), 3)

    def test_clear(self):
        self.store.clear()
        self.assertEqual(len(self.store), 0)
        self.assertFalse(self.store)


class ReflectionValidationTests(unittest.TestCase):

    def test_reflection_requires_failed_source(self):
        with self.assertRaises(ReflectionMemoryError):
            Reflection(
                subject="s", critique="x", source_status=VERIFIED,
                source_agent="a", source_capability="c",
            )

    def test_reflection_empty_subject_rejected(self):
        with self.assertRaises(ReflectionMemoryError):
            Reflection(
                subject="", critique="x", source_status=REFUTED,
                source_agent="a", source_capability="c",
            )

    def test_reflection_empty_critique_rejected(self):
        with self.assertRaises(ReflectionMemoryError):
            Reflection(
                subject="s", critique="   ", source_status=REFUTED,
                source_agent="a", source_capability="c",
            )

    def test_add_non_reflection_rejected(self):
        store = ReflectionStore(max_size=4)
        with self.assertRaises(ReflectionMemoryError):
            store.add("not-a-reflection")


if __name__ == "__main__":
    unittest.main()
