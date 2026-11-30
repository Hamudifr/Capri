"""Tests for the durable skill ledger (capri_runtime/fleet_skill_store.py).

Covers SQLite persistence, reload across restarts, coordinator integration
(learning survives a process restart), and validation.
"""
from __future__ import annotations

import os
import tempfile
import unittest

from capri_runtime.fleet_coordination import FleetCoordinator, StepSpec
from capri_runtime.fleet_skill_store import SQLiteSkillLedger, SQLiteSkillLedgerError
from capri_runtime.proof import ProofReport, ProofClaim, VERIFIED, REFUTED, proof_id_for


def _report(status: str, confidence: float = 0.85) -> ProofReport:
    claim = ProofClaim("x", claim_type="logical", confidence=0.95)
    return ProofReport(
        claim_id=proof_id_for(claim.statement), statement=claim.statement,
        status=status, score=confidence, suggested_confidence=confidence,
        verifier_name="test-verifier", problems=(),
    )


def _verifier(status: str, confidence: float = 0.85):
    def verify(claim: ProofClaim, context: dict) -> ProofReport:
        return _report(status, confidence)
    return verify


def _handler(task, agent) -> str:
    return f"{agent.agent_id}:{task.required_capability}"


class SQLiteSkillLedgerTests(unittest.TestCase):
    def setUp(self) -> None:
        self._dir = tempfile.mkdtemp()
        self._path = os.path.join(self._dir, "skills.db")

    def test_record_persists_and_reloads(self) -> None:
        ledger = SQLiteSkillLedger(self._path)
        ledger.record("amalfi", "build", verified=True, confidence=0.9)
        ledger.close()
        # A fresh ledger on the same file reloads the persisted skill.
        reloaded = SQLiteSkillLedger(self._path)
        self.assertAlmostEqual(reloaded.skill("amalfi", "build"), 0.9, places=3)
        reloaded.close()

    def test_refuted_outcome_persists_halved_skill(self) -> None:
        ledger = SQLiteSkillLedger(self._path)
        ledger.record("amalfi", "build", verified=True, confidence=0.9)
        ledger.record("amalfi", "build", refuted=True)
        expected = ledger.skill("amalfi", "build")
        ledger.close()
        reloaded = SQLiteSkillLedger(self._path)
        self.assertAlmostEqual(reloaded.skill("amalfi", "build"), expected, places=3)
        reloaded.close()

    def test_snapshot_reloads_consistently(self) -> None:
        ledger = SQLiteSkillLedger(self._path)
        ledger.record("amalfi", "build", verified=True, confidence=0.7)
        ledger.record("cetara", "testing", verified=True, confidence=0.6)
        before = ledger.snapshot()
        ledger.close()
        reloaded = SQLiteSkillLedger(self._path)
        self.assertEqual(reloaded.snapshot(), before)
        reloaded.close()

    def test_invalid_path_rejected(self) -> None:
        with self.assertRaises(SQLiteSkillLedgerError):
            SQLiteSkillLedger("")

    def test_context_manager_closes(self) -> None:
        with SQLiteSkillLedger(self._path) as ledger:
            ledger.record("amalfi", "build", verified=True, confidence=0.5)
        # Closed cleanly; reopening reloads.
        reloaded = SQLiteSkillLedger(self._path)
        self.assertAlmostEqual(reloaded.skill("amalfi", "build"), 0.5, places=3)
        reloaded.close()


class DurableCoordinatorLearningTests(unittest.TestCase):
    """The fleet's learned routing survives a process restart."""

    def setUp(self) -> None:
        self._dir = tempfile.mkdtemp()
        self._path = os.path.join(self._dir, "skills.db")

    def test_learning_persists_across_restart_and_drives_routing(self) -> None:
        # Session 1: the fleet learns a skill and persists it.
        ledger1 = SQLiteSkillLedger(self._path)
        coord1 = FleetCoordinator(
            self._fleet(), skill_ledger=ledger1)
        coord1.run_goal(
            "g1", [StepSpec("build", "build it", "build")],
            actor_id="capri", handler=_handler, verifier=_verifier(VERIFIED),
        )
        snap1 = ledger1.snapshot()
        self.assertTrue(snap1)  # something was learned
        ledger1.close()

        # Session 2: a brand-new coordinator + ledger reloads the skill and
        # routes by the reloaded evidence (not exploration rotation).
        ledger2 = SQLiteSkillLedger(self._path)
        self.assertEqual(ledger2.snapshot(), snap1)
        coord2 = FleetCoordinator(self._fleet(), skill_ledger=ledger2)
        # The learned agent (first rotation pick, amalfi) is now locked by
        # skill; route returns it deterministically.
        routed = coord2.route(StepSpec("s", "build it", "build"))
        self.assertIn(routed.agent_id, snap1)
        ledger2.close()

    @staticmethod
    def _fleet():
        from capri_runtime.fleet_coordination import default_fleet
        return default_fleet()


if __name__ == "__main__":
    unittest.main()
