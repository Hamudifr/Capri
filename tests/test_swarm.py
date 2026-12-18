"""Tests for the agent swarm dispatch layer (capri_runtime/swarm.py)."""
from __future__ import annotations

import unittest

from capri_runtime.proof import (
    PARTIAL,
    REFUTED,
    UNVERIFIABLE,
    VERIFIED,
    ProofClaim,
    ProofReport,
)
from capri_runtime.swarm import (
    SWARM_FAILED,
    SWARM_PARTIAL,
    SWARM_VERIFIED,
    SwarmAgent,
    SwarmDispatcher,
    SwarmError,
    SwarmTask,
    task_id_for,
)


def _report(status: str, confidence: float = 0.9) -> ProofReport:
    from capri_runtime.proof import proof_id_for
    claim = ProofClaim("x", claim_type="logical", confidence=0.95)
    return ProofReport(
        claim_id=proof_id_for(claim.statement), statement=claim.statement,
        status=status, score=confidence, suggested_confidence=confidence,
        verifier_name="test-verifier", problems=(),
    )


def _verifier(status: str, confidence: float = 0.9):
    """Return a verifier that always returns a fixed status."""
    def verify(claim: ProofClaim, context: dict) -> ProofReport:
        return _report(status, confidence)
    return verify


def _handler(task: SwarmTask, agent: SwarmAgent) -> str:
    return f"done:{agent.agent_id}:{task.required_capability}"


class SwarmAgentTests(unittest.TestCase):
    def test_agent_requires_capabilities(self) -> None:
        with self.assertRaises(SwarmError):
            SwarmAgent("a", "Agent", frozenset(), responsibilities=())

    def test_agent_capability_normalized(self) -> None:
        agent = SwarmAgent("a", "Agent", frozenset({" write "}))
        self.assertEqual(agent.capabilities, frozenset({"write"}))

    def test_agent_capability_bounded(self) -> None:
        with self.assertRaises(SwarmError):
            SwarmAgent("a", "Agent", frozenset({"x" * 129}))

    def test_agent_surrogate_rejected(self) -> None:
        with self.assertRaises(SwarmError):
            SwarmAgent("a\ud800", "Agent", frozenset({"c"}))

    def test_agent_responsibilities_bounded(self) -> None:
        with self.assertRaises(SwarmError):
            SwarmAgent("a", "Agent", frozenset({"c"}), responsibilities=("r" * 257,))

    def test_agent_id_bounded(self) -> None:
        with self.assertRaises(SwarmError):
            SwarmAgent("x" * 129, "Agent", frozenset({"c"}))


class SwarmTaskTests(unittest.TestCase):
    def test_task_description_required(self) -> None:
        with self.assertRaises(SwarmError):
            SwarmTask("   ", "code")

    def test_task_capability_required(self) -> None:
        with self.assertRaises(SwarmError):
            SwarmTask("desc", "")

    def test_task_surrogate_rejected(self) -> None:
        with self.assertRaises(SwarmError):
            SwarmTask("bad\ud800", "code")

    def test_task_id_defaults_allowed(self) -> None:
        t = SwarmTask("desc", "code", "")
        self.assertEqual(t.task_id, "")


class TaskIdTests(unittest.TestCase):
    def test_deterministic(self) -> None:
        self.assertEqual(task_id_for("g", 0, "code"), task_id_for("g", 0, "code"))

    def test_distinguishes_requirements(self) -> None:
        self.assertNotEqual(task_id_for("g", 0, "code"), task_id_for("g", 0, "test"))

    def test_distinguishes_index(self) -> None:
        self.assertNotEqual(task_id_for("g", 0, "code"), task_id_for("g", 1, "code"))


class RegistrationTests(unittest.TestCase):
    def test_register_returns_agent(self) -> None:
        d = SwarmDispatcher()
        a = SwarmAgent("a", "Agent", frozenset({"code"}))
        self.assertIs(d.register_agent(a), a)
        self.assertEqual(d.agents(), (a,))

    def test_register_rejects_non_agent(self) -> None:
        d = SwarmDispatcher()
        with self.assertRaises(SwarmError):
            d.register_agent("nope")


class RoutingTests(unittest.TestCase):
    def test_routes_to_only_matching_agent(self) -> None:
        d = SwarmDispatcher()
        d.register_agent(SwarmAgent("a", "Coder", frozenset({"code"})))
        d.register_agent(SwarmAgent("b", "Writer", frozenset({"write"})))
        outcome = d.dispatch("g", [SwarmTask("t1", "code")], handler=_handler,
                             verifier=_verifier(VERIFIED))
        self.assertEqual(outcome.results[0].agent_id, "a")

    def test_no_match_is_unassigned(self) -> None:
        d = SwarmDispatcher()
        d.register_agent(SwarmAgent("a", "Coder", frozenset({"code"})))
        outcome = d.dispatch("g", [SwarmTask("t1", "test")], handler=_handler,
                             verifier=_verifier(VERIFIED))
        self.assertIsNone(outcome.results[0].agent_id)
        self.assertIsNone(outcome.results[0].proof)
        self.assertEqual(outcome.status, SWARM_PARTIAL)

    def test_prefers_agent_with_most_capabilities(self) -> None:
        d = SwarmDispatcher()
        d.register_agent(SwarmAgent("a", "Solo", frozenset({"code"})))
        d.register_agent(SwarmAgent("b", "Generalist", frozenset({"code", "test", "math"})))
        outcome = d.dispatch("g", [SwarmTask("t1", "code")], handler=_handler,
                             verifier=_verifier(VERIFIED))
        self.assertEqual(outcome.results[0].agent_id, "b")

    def test_tie_broken_by_id(self) -> None:
        d = SwarmDispatcher()
        d.register_agent(SwarmAgent("a", "Alpha", frozenset({"code"})))
        d.register_agent(SwarmAgent("b", "Beta", frozenset({"code"})))
        outcome = d.dispatch("g", [SwarmTask("t1", "code")], handler=_handler,
                             verifier=_verifier(VERIFIED))
        self.assertEqual(outcome.results[0].agent_id, "a")

    def test_generated_task_id_when_empty(self) -> None:
        d = SwarmDispatcher()
        d.register_agent(SwarmAgent("a", "Coder", frozenset({"code"})))
        outcome = d.dispatch("g", [SwarmTask("t1", "code")], handler=_handler,
                             verifier=_verifier(VERIFIED))
        self.assertEqual(outcome.results[0].task.task_id, task_id_for("g", 0, "code"))


class VerificationTests(unittest.TestCase):
    def test_verified_swarm(self) -> None:
        d = SwarmDispatcher()
        d.register_agent(SwarmAgent("a", "Coder", frozenset({"code"})))
        outcome = d.dispatch("g", [SwarmTask("t1", "code")], handler=_handler,
                             verifier=_verifier(VERIFIED, 0.9))
        self.assertEqual(outcome.status, SWARM_VERIFIED)
        self.assertEqual(outcome.aggregate_confidence, 0.9)

    def test_refuted_fails_swarm(self) -> None:
        d = SwarmDispatcher()
        d.register_agent(SwarmAgent("a", "Coder", frozenset({"code"})))
        outcome = d.dispatch("g", [SwarmTask("t1", "code")], handler=_handler,
                             verifier=_verifier(REFUTED))
        self.assertEqual(outcome.status, SWARM_FAILED)
        self.assertEqual(outcome.aggregate_confidence, 0.0)

    def test_partial_result_makes_swarm_partial(self) -> None:
        d = SwarmDispatcher()
        d.register_agent(SwarmAgent("a", "Coder", frozenset({"code"})))
        outcome = d.dispatch("g", [SwarmTask("t1", "code")], handler=_handler,
                             verifier=_verifier(PARTIAL, 0.4))
        self.assertEqual(outcome.status, SWARM_PARTIAL)

    def test_unverifiable_makes_swarm_partial(self) -> None:
        d = SwarmDispatcher()
        d.register_agent(SwarmAgent("a", "Coder", frozenset({"code"})))
        outcome = d.dispatch("g", [SwarmTask("t1", "code")], handler=_handler,
                             verifier=_verifier(UNVERIFIABLE))
        self.assertEqual(outcome.status, SWARM_PARTIAL)

    def test_aggregate_is_weakest_verified(self) -> None:
        d = SwarmDispatcher()
        d.register_agent(SwarmAgent("a", "Coder", frozenset({"code"})))

        def varying(claim, ctx):
            text = claim.statement
            if "0.5" in text:
                return _report(VERIFIED, 0.5)
            if "0.7" in text:
                return _report(VERIFIED, 0.7)
            return _report(VERIFIED, 0.9)

        tasks = [SwarmTask("0.5", "code"), SwarmTask("0.7", "code"), SwarmTask("0.9", "code")]
        outcome = d.dispatch("g", tasks, handler=lambda t, a: t.description,
                             verifier=varying)
        self.assertEqual(outcome.status, SWARM_VERIFIED)
        self.assertEqual(outcome.aggregate_confidence, 0.5)

    def test_weakest_bounds_aggregate_confidence(self) -> None:
        d = SwarmDispatcher()
        d.register_agent(SwarmAgent("a", "Coder", frozenset({"code"})))
        tasks = [SwarmTask("weak", "code"), SwarmTask("strong", "code")]

        def varying(claim, ctx):
            if "weak" in claim.statement:
                return _report(VERIFIED, 0.2)
            return _report(VERIFIED, 0.95)

        outcome = d.dispatch("g", tasks, handler=lambda t, a: t.description,
                             verifier=varying)
        self.assertEqual(outcome.aggregate_confidence, 0.2)


class AggregationEdgeCases(unittest.TestCase):
    def test_verified_partial_mixed(self) -> None:
        d = SwarmDispatcher()
        d.register_agent(SwarmAgent("a", "Coder", frozenset({"code"})))
        d.register_agent(SwarmAgent("b", "Writer", frozenset({"write"})))

        def mixed(claim, ctx):
            return _report(REFUTED) if "bad" in claim.statement else _report(VERIFIED, 0.9)

        tasks = [SwarmTask("good code", "code"), SwarmTask("bad write", "write")]
        outcome = d.dispatch("g", tasks, handler=lambda t, a: t.description,
                             verifier=mixed)
        self.assertEqual(outcome.status, SWARM_FAILED)

    def test_all_verified_multi_agent(self) -> None:
        d = SwarmDispatcher()
        d.register_agent(SwarmAgent("a", "Coder", frozenset({"code"})))
        d.register_agent(SwarmAgent("b", "Writer", frozenset({"write"})))
        tasks = [SwarmTask("c1", "code"), SwarmTask("w1", "write")]
        outcome = d.dispatch("g", tasks, handler=_handler, verifier=_verifier(VERIFIED, 0.8))
        self.assertEqual(outcome.status, SWARM_VERIFIED)
        self.assertEqual(outcome.aggregate_confidence, 0.8)
        self.assertEqual({r.agent_id for r in outcome.results}, {"a", "b"})

    def test_unassigned_does_not_block_verified(self) -> None:
        d = SwarmDispatcher()
        d.register_agent(SwarmAgent("a", "Coder", frozenset({"code"})))
        tasks = [SwarmTask("c1", "code"), SwarmTask("no-cap", "test")]
        outcome = d.dispatch("g", tasks, handler=_handler, verifier=_verifier(VERIFIED, 0.9))
        self.assertEqual(outcome.status, SWARM_PARTIAL)
        self.assertEqual(len(outcome.unassigned), 1)

    def test_no_verified_with_unassigned(self) -> None:
        d = SwarmDispatcher()
        outcome = d.dispatch("g", [SwarmTask("c1", "code")], handler=_handler,
                             verifier=_verifier(VERIFIED))
        self.assertEqual(outcome.status, SWARM_PARTIAL)
        self.assertEqual(outcome.aggregate_confidence, 0.0)


class DispatchValidationTests(unittest.TestCase):
    def test_rejects_invalid_goal_id(self) -> None:
        d = SwarmDispatcher()
        with self.assertRaises(SwarmError):
            d.dispatch("", [], handler=_handler, verifier=_verifier(VERIFIED))

    def test_rejects_non_task(self) -> None:
        d = SwarmDispatcher()
        with self.assertRaises(SwarmError):
            d.dispatch("g", ["not a task"], handler=_handler, verifier=_verifier(VERIFIED))

    def test_rejects_non_callable_handler(self) -> None:
        d = SwarmDispatcher()
        d.register_agent(SwarmAgent("a", "A", frozenset({"code"})))
        with self.assertRaises(SwarmError):
            d.dispatch("g", [SwarmTask("t", "code")], handler="nope",
                       verifier=_verifier(VERIFIED))

    def test_single_task_accepted(self) -> None:
        d = SwarmDispatcher()
        d.register_agent(SwarmAgent("a", "A", frozenset({"code"})))
        outcome = d.dispatch("g", SwarmTask("t", "code"), handler=_handler,
                             verifier=_verifier(VERIFIED))
        self.assertEqual(len(outcome.results), 1)

    def test_rejects_too_many_tasks(self) -> None:
        d = SwarmDispatcher()
        d.register_agent(SwarmAgent("a", "A", frozenset({"code"})))
        with self.assertRaises(SwarmError):
            d.dispatch("g", [SwarmTask(f"t{i}", "code") for i in range(1001)],
                       handler=_handler, verifier=_verifier(VERIFIED))


class OutcomeTests(unittest.TestCase):
    def test_outcome_unassigned_property(self) -> None:
        d = SwarmDispatcher()
        outcome = d.dispatch("g", [SwarmTask("t", "code")], handler=_handler,
                             verifier=_verifier(VERIFIED))
        self.assertEqual(len(outcome.unassigned), 1)

    def test_outcome_invalid_status(self) -> None:
        from capri_runtime.swarm import SwarmOutcome
        with self.assertRaises(SwarmError):
            SwarmOutcome("g", (), "nope", 0.5)

    def test_outcome_invalid_confidence(self) -> None:
        from capri_runtime.swarm import SwarmOutcome
        with self.assertRaises(SwarmError):
            SwarmOutcome("g", (), SWARM_VERIFIED, 1.5)


if __name__ == "__main__":
    unittest.main()
