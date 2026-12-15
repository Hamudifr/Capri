"""Tests for capri_runtime.instinct_memory - atomic learned behaviors."""
from __future__ import annotations

import unittest

from capri_runtime.instinct_memory import (
    CONFIDENCE_MAX,
    CONFIDENCE_MIN,
    PROMOTION_THRESHOLD,
    Instinct,
    InstinctMemoryError,
    InstinctStore,
)


class InstinctValidationTests(unittest.TestCase):

    def test_confidence_bounds_enforced(self) -> None:
        with self.assertRaises(InstinctMemoryError):
            Instinct(trigger="t", action="a", domain="d", confidence=1.5)
        with self.assertRaises(InstinctMemoryError):
            Instinct(trigger="t", action="a", domain="d", confidence=0.1)

    def test_invalid_scope_rejected(self) -> None:
        with self.assertRaises(InstinctMemoryError):
            Instinct(trigger="t", action="a", domain="d", confidence=0.5,
                     scope="universal")

    def test_empty_trigger_rejected(self) -> None:
        with self.assertRaises(InstinctMemoryError):
            Instinct(trigger="  ", action="a", domain="d", confidence=0.5)

    def test_auto_id_assigned(self) -> None:
        i = Instinct(trigger="t", action="a", domain="d", confidence=0.5)
        self.assertTrue(i.instinct_id.startswith("ins-"))

    def test_strong_property(self) -> None:
        strong = Instinct(trigger="t", action="a", domain="d", confidence=0.7)
        weak = Instinct(trigger="t2", action="a", domain="d", confidence=0.5)
        self.assertTrue(strong.is_strong)
        self.assertFalse(weak.is_strong)


class InstinctStoreTests(unittest.TestCase):

    def test_create_and_len(self) -> None:
        store = InstinctStore()
        store.create("t", "a", domain="d")
        self.assertEqual(len(store), 1)
        self.assertTrue(store)

    def test_fifo_bounded(self) -> None:
        store = InstinctStore(max_size=3)
        for n in range(5):
            store.create(f"t{n}", f"a{n}", domain="d")
        self.assertEqual(len(store), 3)
        self.assertEqual(store.all()[0].trigger, "t2")
        self.assertEqual(store.all()[-1].trigger, "t4")

    def test_invalid_max_size(self) -> None:
        with self.assertRaises(InstinctMemoryError):
            InstinctStore(max_size=0)
        with self.assertRaises(InstinctMemoryError):
            InstinctStore(max_size=300)

    def test_clear(self) -> None:
        store = InstinctStore()
        store.create("t", "a", domain="d")
        store.clear()
        self.assertEqual(len(store), 0)


class ReinforcementTests(unittest.TestCase):

    def test_success_raises_confidence(self) -> None:
        store = InstinctStore()
        i = store.create("t", "a", domain="d", confidence=0.5)
        updated = store.reinforce(i.instinct_id, success=True)
        self.assertAlmostEqual(updated.confidence, 0.6, places=3)

    def test_failure_lowers_confidence(self) -> None:
        store = InstinctStore()
        i = store.create("t", "a", domain="d", confidence=0.5)
        updated = store.reinforce(i.instinct_id, success=False)
        self.assertAlmostEqual(updated.confidence, 0.4, places=3)

    def test_confidence_clamped_at_max(self) -> None:
        store = InstinctStore()
        i = store.create("t", "a", domain="d", confidence=0.85)
        for _ in range(10):
            i = store.reinforce(i.instinct_id, success=True)
        self.assertEqual(i.confidence, CONFIDENCE_MAX)

    def test_confidence_clamped_at_min(self) -> None:
        store = InstinctStore()
        i = store.create("t", "a", domain="d", confidence=0.35)
        for _ in range(10):
            i = store.reinforce(i.instinct_id, success=False)
        self.assertEqual(i.confidence, CONFIDENCE_MIN)

    def test_evidence_appended_bounded(self) -> None:
        store = InstinctStore()
        i = store.create("t", "a", domain="d", confidence=0.5,
                         evidence=tuple(f"e{n}" for n in range(16)))
        updated = store.reinforce(i.instinct_id, success=True, note="new")
        # Evidence cap is 16; the note is not added when already full.
        self.assertEqual(len(updated.evidence), 16)

    def test_unknown_id_raises(self) -> None:
        store = InstinctStore()
        with self.assertRaises(InstinctMemoryError):
            store.reinforce("no-such-id", success=True)

    def test_reinforce_preserves_position(self) -> None:
        store = InstinctStore()
        a = store.create("a", "x", domain="d")
        b = store.create("b", "y", domain="d")
        store.reinforce(a.instinct_id, success=True)
        self.assertEqual(store.all()[0].instinct_id, a.instinct_id)
        self.assertEqual(store.all()[1].instinct_id, b.instinct_id)


class RetrievalTests(unittest.TestCase):

    def _seed(self):
        store = InstinctStore()
        store.create("when build fails on starvation", "route fresh agent",
                     domain="routing", confidence=0.6, source_capability="build")
        store.create("when fetch returns malformed", "validate schema",
                     domain="fetch", confidence=0.5, source_capability="fetch")
        return store

    def test_domain_match_ranks_first(self) -> None:
        store = self._seed()
        hits = store.retrieve("build starvation", domain="routing")
        self.assertEqual(hits[0].domain, "routing")

    def test_capability_match(self) -> None:
        store = self._seed()
        hits = store.retrieve("anything", capability="fetch")
        self.assertEqual(hits[0].source_capability, "fetch")

    def test_text_similarity(self) -> None:
        store = self._seed()
        hits = store.retrieve("build starvation reroute")
        self.assertEqual(hits[0].domain, "routing")

    def test_limit(self) -> None:
        store = self._seed()
        self.assertEqual(len(store.retrieve("x", limit=1)), 1)


class EvolveTests(unittest.TestCase):

    def test_clusters_by_domain(self) -> None:
        store = InstinctStore()
        store.create("a", "x", domain="routing", confidence=0.5)
        store.create("b", "y", domain="routing", confidence=0.6)
        store.create("c", "z", domain="fetch", confidence=0.5)
        evolved = store.evolve()
        self.assertEqual(len(evolved["routing"]), 2)
        self.assertEqual(len(evolved["fetch"]), 1)

    def test_promotable_flagged(self) -> None:
        store = InstinctStore()
        strong = store.create("a", "x", domain="routing", confidence=0.8,
                              scope="project")
        weak = store.create("b", "y", domain="routing", confidence=0.4,
                            scope="project")
        evolved = store.evolve()
        promotable_ids = {i.instinct_id for i in evolved["_promotable"]}
        self.assertIn(strong.instinct_id, promotable_ids)
        self.assertNotIn(weak.instinct_id, promotable_ids)

    def test_global_not_promotable(self) -> None:
        # Already-global instincts are not flagged for promotion again.
        store = InstinctStore()
        store.create("a", "x", domain="routing", confidence=0.9, scope="global")
        evolved = store.evolve()
        self.assertEqual(len(evolved["_promotable"]), 0)


if __name__ == "__main__":
    unittest.main()
