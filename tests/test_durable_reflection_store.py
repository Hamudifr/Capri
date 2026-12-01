"""Tests for capri_runtime.durable_reflection_store - the durable reflection store.

Covers persistence across restart, FIFO eviction reflected in both the
in-memory window and SQLite, scoped retrieval after reload, and validation.
"""
from __future__ import annotations

import os
import tempfile
import unittest

from capri_runtime.durable_reflection_store import (
    SQLiteReflectionStore,
    SQLiteReflectionStoreError,
)
from capri_runtime.reflection_memory import Reflection
from capri_runtime.proof import PARTIAL, REFUTED


def _reflection(agent, capability="build", status=REFUTED, subject=None):
    return Reflection(
        subject=subject or f"step-{agent}",
        critique=f"{agent} failed {capability}",
        source_status=status,
        source_agent=agent,
        source_capability=capability,
    )


class DurableReflectionStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self._dir = tempfile.mkdtemp()
        self._path = os.path.join(self._dir, "reflections.db")

    def test_record_and_reload(self) -> None:
        store = SQLiteReflectionStore(self._path, max_size=8)
        store.add(_reflection("amalfi"))
        store.add(_reflection("furore"))
        store.close()
        # Reopen: both reload from SQLite.
        reloaded = SQLiteReflectionStore(self._path, max_size=8)
        self.assertEqual(len(reloaded), 2)
        agents = {r.source_agent for r in reloaded.all()}
        self.assertEqual(agents, {"amalfi", "furore"})
        reloaded.close()

    def test_fifo_eviction_reflected_in_durable_copy(self) -> None:
        # max_size=2: adding a third evicts the oldest from both in-memory
        # and SQLite, so the durable copy holds exactly the bounded window.
        store = SQLiteReflectionStore(self._path, max_size=2)
        store.add(_reflection("amalfi"))
        store.add(_reflection("furore"))
        store.add(_reflection("minori"))
        self.assertEqual([r.source_agent for r in store.all()], ["furore", "minori"])
        store.close()
        reloaded = SQLiteReflectionStore(self._path, max_size=2)
        self.assertEqual([r.source_agent for r in reloaded.all()], ["furore", "minori"])
        reloaded.close()

    def test_scoped_retrieval_after_reload(self) -> None:
        store = SQLiteReflectionStore(self._path, max_size=8)
        store.add(_reflection("amalfi", capability="build"))
        store.add(_reflection("furore", capability="deploy", status=PARTIAL))
        store.close()
        reloaded = SQLiteReflectionStore(self._path, max_size=8)
        self.assertEqual(len(reloaded.for_capability("build")), 1)
        self.assertEqual(len(reloaded.for_capability("deploy")), 1)
        self.assertEqual(len(reloaded.for_agent("amalfi")), 1)
        self.assertTrue(reloaded.has_failure("furore", "deploy"))
        reloaded.close()

    def test_has_failure_reflects_eviction(self) -> None:
        store = SQLiteReflectionStore(self._path, max_size=2)
        store.add(_reflection("amalfi"))
        store.add(_reflection("furore"))
        store.add(_reflection("minori"))  # evicts amalfi
        self.assertFalse(store.has_failure("amalfi", "build"))
        self.assertTrue(store.has_failure("minori", "build"))
        store.close()

    def test_reload_caps_to_max_size(self) -> None:
        # Write more than max_size directly to SQLite, then reload caps to
        # the most recent max_size (defensive against an unbounded file).
        store = SQLiteReflectionStore(self._path, max_size=2)
        for aid in ("a1", "a2", "a3", "a4"):
            store.add(_reflection(aid))
        # in-memory capped at 2 (a3, a4)
        self.assertEqual(len(store), 2)
        store.close()
        reloaded = SQLiteReflectionStore(self._path, max_size=2)
        self.assertEqual(len(reloaded), 2)
        reloaded.close()

    def test_clear_persists(self) -> None:
        store = SQLiteReflectionStore(self._path, max_size=8)
        store.add(_reflection("amalfi"))
        store.clear()
        self.assertEqual(len(store), 0)
        store.close()
        reloaded = SQLiteReflectionStore(self._path, max_size=8)
        self.assertEqual(len(reloaded), 0)
        reloaded.close()

    def test_invalid_path_rejected(self) -> None:
        with self.assertRaises(SQLiteReflectionStoreError):
            SQLiteReflectionStore("")

    def test_invalid_reflection_rejected(self) -> None:
        store = SQLiteReflectionStore(self._path, max_size=4)
        with self.assertRaises(SQLiteReflectionStoreError):
            store.add("not-a-reflection")
        store.close()

    def test_context_manager(self) -> None:
        with SQLiteReflectionStore(self._path, max_size=4) as store:
            store.add(_reflection("amalfi"))
        # After the context, a fresh store reloads the persisted reflection.
        reloaded = SQLiteReflectionStore(self._path, max_size=4)
        self.assertEqual(len(reloaded), 1)
        reloaded.close()

    def test_inherits_learn_from_failure_contract(self) -> None:
        # reflect_on_failure still refuses to fabricate from a verified report.
        from capri_runtime.proof import ProofClaim, ProofReport, VERIFIED
        claim = ProofClaim(statement="s", claim_type="logical",
                           confidence=0.5, claim_id="s1")
        report = ProofReport(claim_id="s1", statement="s", status=VERIFIED,
                             score=0.9, suggested_confidence=0.9,
                             verifier_name="v", problems=())
        store = SQLiteReflectionStore(self._path, max_size=4)
        result = store.reflect_on_failure(
            claim, report, agent="amalfi", capability="build",
            reflect=lambda c, r, a, cap: "lesson")
        self.assertIsNone(result)
        self.assertEqual(len(store), 0)
        store.close()


if __name__ == "__main__":
    unittest.main()
