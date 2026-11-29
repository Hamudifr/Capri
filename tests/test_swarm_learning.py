"""Tests for swarm skill learning (capri_runtime/swarm_learning.py)."""
from __future__ import annotations

import unittest

from capri_runtime.proof import REFUTED, VERIFIED, ProofClaim, ProofReport
from capri_runtime.swarm import SwarmAgent, SwarmDispatcher, SwarmTask
from capri_runtime.swarm_learning import SwarmLearningError, SwarmSkillLedger, combine_learning


def _report(status: str, confidence: float = 0.9) -> ProofReport:
    from capri_runtime.proof import proof_id_for
    claim = ProofClaim("x", claim_type="logical", confidence=0.95)
    return ProofReport(
        claim_id=proof_id_for(claim.statement), statement=claim.statement,
        status=status, score=confidence, suggested_confidence=confidence,
        verifier_name="test-verifier", problems=(),
    )


def _handler(task: SwarmTask, agent: SwarmAgent) -> str:
    return f"done:{agent.agent_id}"


def _verifier(status: str, confidence: float = 0.9):
    def verify(claim: ProofClaim, ctx: dict) -> ProofReport:
        return _report(status, confidence)
    return verify


class SkillQueryTests(unittest.TestCase):
    def test_default_skill_is_zero(self) -> None:
        ledger = SwarmSkillLedger()
        self.assertEqual(ledger.skill("a", "code"), 0.0)

    def test_agent_skills_empty_for_unknown(self) -> None:
        ledger = SwarmSkillLedger()
        self.assertEqual(ledger.agent_skills("unknown"), {})

    def test_agent_skills_lists_known(self) -> None:
        ledger = SwarmSkillLedger()
        ledger.record("a", "code", verified=True, confidence=0.8)
        ledger.record("a", "test", verified=True, confidence=0.5)
        skills = ledger.agent_skills("a")
        self.assertEqual(skills["code"], 0.8)
        self.assertEqual(skills["test"], 0.5)

    def test_snapshot_is_serialisable(self) -> None:
        ledger = SwarmSkillLedger()
        ledger.record("a", "code", verified=True, confidence=0.7)
        snap = ledger.snapshot()
        self.assertEqual(snap, {"a": {"code": 0.7}})


class SkillUpdateTests(unittest.TestCase):
    def test_verified_raises_skill(self) -> None:
        ledger = SwarmSkillLedger()
        v = ledger.record("a", "code", verified=True, confidence=0.8)
        self.assertGreater(v, 0.0)
        self.assertEqual(v, 0.8)  # first update equals the confidence

    def test_verified_never_exceeds_confidence(self) -> None:
        ledger = SwarmSkillLedger()
        ledger.record("a", "code", verified=True, confidence=0.9)
        # a lower subsequent confidence cannot be exceeded by the EMA ceiling
        v = ledger.record("a", "code", verified=True, confidence=0.2)
        self.assertLessEqual(v, 0.2 + 1e-9)

    def test_refuted_halves_skill(self) -> None:
        ledger = SwarmSkillLedger()
        ledger.record("a", "code", verified=True, confidence=0.8)
        before = ledger.skill("a", "code")
        v = ledger.record("a", "code", refuted=True)
        self.assertAlmostEqual(v, before * 0.5, places=3)

    def test_refuted_on_empty_floors_at_zero(self) -> None:
        ledger = SwarmSkillLedger()
        self.assertEqual(ledger.record("a", "code", refuted=True), 0.0)

    def test_no_flag_is_noop(self) -> None:
        ledger = SwarmSkillLedger()
        ledger.record("a", "code", verified=True, confidence=0.8)
        before = ledger.skill("a", "code")
        ledger.record("a", "code")  # neither verified nor refuted
        self.assertEqual(ledger.skill("a", "code"), before)

    def test_capability_is_isolated(self) -> None:
        ledger = SwarmSkillLedger()
        ledger.record("a", "code", verified=True, confidence=0.9)
        self.assertEqual(ledger.skill("a", "test"), 0.0)

    def test_agents_are_isolated(self) -> None:
        ledger = SwarmSkillLedger()
        ledger.record("a", "code", verified=True, confidence=0.9)
        self.assertEqual(ledger.skill("b", "code"), 0.0)

    def test_verified_and_refuted_mutually_exclusive(self) -> None:
        ledger = SwarmSkillLedger()
        with self.assertRaises(SwarmLearningError):
            ledger.record("a", "code", verified=True, refuted=True)

    def test_invalid_confidence(self) -> None:
        ledger = SwarmSkillLedger()
        with self.assertRaises(SwarmLearningError):
            ledger.record("a", "code", verified=True, confidence=1.5)

    def test_invalid_capability(self) -> None:
        ledger = SwarmSkillLedger()
        with self.assertRaises(SwarmLearningError):
            ledger.record("a", "  ", verified=True)

    def test_invalid_agent_id(self) -> None:
        ledger = SwarmSkillLedger()
        with self.assertRaises(SwarmLearningError):
            ledger.record("", "code", verified=True)


class RankingTests(unittest.TestCase):
    def _agents(self):
        return [
            SwarmAgent("a", "Newcomer", frozenset({"code"})),
            SwarmAgent("b", "Veteran", frozenset({"code"})),
        ]

    def test_ranked_prefers_higher_skill(self) -> None:
        ledger = SwarmSkillLedger()
        ledger.record("b", "code", verified=True, confidence=0.9)
        ranked = ledger.ranked_agents(SwarmTask("t", "code"), self._agents())
        self.assertEqual(ranked[0].agent_id, "b")

    def test_ranked_no_skill_falls_back_to_id(self) -> None:
        ledger = SwarmSkillLedger()
        ranked = ledger.ranked_agents(SwarmTask("t", "code"), self._agents())
        self.assertEqual(ranked[0].agent_id, "a")

    def test_ranked_excludes_uncapable(self) -> None:
        ledger = SwarmSkillLedger()
        agents = self._agents() + [SwarmAgent("c", "Writer", frozenset({"write"}))]
        ranked = ledger.ranked_agents(SwarmTask("t", "code"), agents)
        self.assertEqual({a.agent_id for a in ranked}, {"a", "b"})


class RecordResultTests(unittest.TestCase):
    def test_record_result_verified(self) -> None:
        ledger = SwarmSkillLedger()
        v = ledger.record_result("a", SwarmTask("t", "code"), _report(VERIFIED, 0.7))
        self.assertEqual(v, 0.7)

    def test_record_result_refuted(self) -> None:
        ledger = SwarmSkillLedger()
        ledger.record("a", "code", verified=True, confidence=0.8)
        before = ledger.skill("a", "code")
        ledger.record_result("a", SwarmTask("t", "code"), _report(REFUTED))
        self.assertAlmostEqual(ledger.skill("a", "code"), before * 0.5, places=3)

    def test_record_result_none_is_noop(self) -> None:
        ledger = SwarmSkillLedger()
        self.assertIsNone(ledger.record_result("a", SwarmTask("t", "code"), None))


class CombineLearningTests(unittest.TestCase):
    def test_feeds_verified_results(self) -> None:
        ledger = SwarmSkillLedger()
        d = SwarmDispatcher()
        d.register_agent(SwarmAgent("a", "Coder", frozenset({"code"})))
        outcome = d.dispatch("g", [SwarmTask("t", "code")], handler=_handler,
                             verifier=_verifier(VERIFIED, 0.8))
        combine_learning(ledger, outcome)
        self.assertEqual(ledger.skill("a", "code"), 0.8)

    def test_feeds_refuted_results(self) -> None:
        ledger = SwarmSkillLedger()
        d = SwarmDispatcher()
        d.register_agent(SwarmAgent("a", "Coder", frozenset({"code"})))
        outcome = d.dispatch("g", [SwarmTask("t", "code")], handler=_handler,
                             verifier=_verifier(REFUTED))
        combine_learning(ledger, outcome)
        self.assertEqual(ledger.skill("a", "code"), 0.0)

    def test_skips_unassigned(self) -> None:
        ledger = SwarmSkillLedger()
        d = SwarmDispatcher()
        outcome = d.dispatch("g", [SwarmTask("t", "code")], handler=_handler,
                             verifier=_verifier(VERIFIED))
        combine_learning(ledger, outcome)  # no capable agent
        self.assertEqual(ledger.snapshot(), {})


class DispatcherLearningIntegrationTests(unittest.TestCase):
    def test_ledger_drives_routing_after_learning(self) -> None:
        ledger = SwarmSkillLedger()
        d = SwarmDispatcher(skill_ledger=ledger)
        d.register_agent(SwarmAgent("a", "Newcomer", frozenset({"code"})))
        d.register_agent(SwarmAgent("b", "Veteran", frozenset({"code"})))

        # First round: no skill yet -> deterministic id tie-break picks "a".
        out1 = d.dispatch("g", [SwarmTask("t", "code")], handler=_handler,
                          verifier=_verifier(VERIFIED, 0.9))
        self.assertEqual(out1.results[0].agent_id, "a")
        combine_learning(ledger, out1)

        # Learn "a" is good at code; routing now prefers "a" over "b".
        out2 = d.dispatch("g", [SwarmTask("t2", "code")], handler=_handler,
                          verifier=_verifier(VERIFIED, 0.9))
        self.assertEqual(out2.results[0].agent_id, "a")
        self.assertGreater(ledger.skill("a", "code"), ledger.skill("b", "code"))

    def test_ledger_routing_prefers_proven_agent(self) -> None:
        ledger = SwarmSkillLedger()
        # Pre-prove "b" is the strong coder.
        ledger.record("b", "code", verified=True, confidence=0.95)
        d = SwarmDispatcher(skill_ledger=ledger)
        d.register_agent(SwarmAgent("a", "Newcomer", frozenset({"code"})))
        d.register_agent(SwarmAgent("b", "Veteran", frozenset({"code"})))
        out = d.dispatch("g", [SwarmTask("t", "code")], handler=_handler,
                         verifier=_verifier(VERIFIED))
        self.assertEqual(out.results[0].agent_id, "b")

    def test_dispatch_without_ledger_still_works(self) -> None:
        d = SwarmDispatcher()
        d.register_agent(SwarmAgent("a", "A", frozenset({"code"})))
        out = d.dispatch("g", [SwarmTask("t", "code")], handler=_handler,
                         verifier=_verifier(VERIFIED))
        self.assertEqual(out.status, "verified")


if __name__ == "__main__":
    unittest.main()
