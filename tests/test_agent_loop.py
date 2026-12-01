"""Tests for capri_runtime.agent_loop - continuous loop selection + recovery."""
from __future__ import annotations

import unittest

from capri_runtime.agent_loop import (
    AgentLoopError,
    FailureMode,
    LoopDecision,
    LoopRun,
    LoopSelector,
    LoopSession,
    LoopVariant,
    recovery_for,
)


class LoopSelectorTests(unittest.TestCase):

    def test_default_is_sequential(self) -> None:
        self.assertEqual(LoopSelector.select().variant, LoopVariant.SEQUENTIAL)

    def test_ci_pr_routes_to_continuous_pr(self) -> None:
        d = LoopSelector.select(need_ci_pr=True)
        self.assertEqual(d.variant, LoopVariant.CONTINUOUS_PR)

    def test_rfc_routes_to_rfc_dag(self) -> None:
        d = LoopSelector.select(need_rfc_decomposition=True)
        self.assertEqual(d.variant, LoopVariant.RFC_DAG)

    def test_exploratory_routes_to_infinite(self) -> None:
        d = LoopSelector.select(need_exploratory_parallel=True)
        self.assertEqual(d.variant, LoopVariant.INFINITE)

    def test_precedence_ci_first(self) -> None:
        d = LoopSelector.select(True, True, True)
        self.assertEqual(d.variant, LoopVariant.CONTINUOUS_PR)

    def test_precedence_rfc_before_exploratory(self) -> None:
        d = LoopSelector.select(False, True, True)
        self.assertEqual(d.variant, LoopVariant.RFC_DAG)

    def test_rationale_present(self) -> None:
        d = LoopSelector.select(need_ci_pr=True)
        self.assertIn("CI/PR", d.rationale)

    def test_non_boolean_signal_rejected(self) -> None:
        with self.assertRaises(AgentLoopError):
            LoopSelector.select(need_ci_pr="yes")


class RecoveryTableTests(unittest.TestCase):

    def test_loop_churn(self) -> None:
        self.assertEqual(
            recovery_for(FailureMode.LOOP_CHURN),
            ("freeze_loop", "harness_audit", "reduce_scope"))

    def test_repeated_retries(self) -> None:
        self.assertEqual(
            recovery_for(FailureMode.REPEATED_RETRIES),
            ("harness_audit", "reduce_scope", "replay_acceptance"))

    def test_merge_queue_stall(self) -> None:
        self.assertEqual(
            recovery_for(FailureMode.MERGE_QUEUE_STALL),
            ("freeze_loop", "harness_audit"))

    def test_cost_drift(self) -> None:
        self.assertEqual(
            recovery_for(FailureMode.COST_DRIFT),
            ("freeze_loop", "reduce_scope"))

    def test_unknown_mode_rejected(self) -> None:
        with self.assertRaises(AgentLoopError):
            recovery_for("nope")


class LoopSessionTests(unittest.TestCase):

    def test_run_records_variant_and_recovery(self) -> None:
        sess = LoopSession()
        run = sess.run("ship PR", need_ci_pr=True,
                       failure_mode=FailureMode.MERGE_QUEUE_STALL)
        self.assertEqual(run.variant, LoopVariant.CONTINUOUS_PR)
        self.assertEqual(run.recovery, ("freeze_loop", "harness_audit"))
        self.assertEqual(sess.count(), 1)
        self.assertEqual(sess.all(), (run,))

    def test_default_failure_mode_is_loop_churn(self) -> None:
        sess = LoopSession()
        run = sess.run("steady")
        self.assertEqual(run.failure_mode, FailureMode.LOOP_CHURN)
        self.assertEqual(run.recovery,
                         ("freeze_loop", "harness_audit", "reduce_scope"))

    def test_bounded_fifo(self) -> None:
        sess = LoopSession(max_size=2)
        for i in range(5):
            sess.run(f"n{i}")
        self.assertEqual(sess.count(), 2)
        self.assertEqual([r.need for r in sess.all()], ["n3", "n4"])

    def test_variants_used_first_use_order(self) -> None:
        sess = LoopSession()
        sess.run("a", need_ci_pr=True)
        sess.run("b")
        sess.run("c", need_exploratory_parallel=True)
        sess.run("d", need_ci_pr=True)
        self.assertEqual(sess.variants_used(),
                         (LoopVariant.CONTINUOUS_PR, LoopVariant.SEQUENTIAL,
                          LoopVariant.INFINITE))

    def test_invalid_max_size_rejected(self) -> None:
        with self.assertRaises(AgentLoopError):
            LoopSession(max_size=0)
        with self.assertRaises(AgentLoopError):
            LoopSession(max_size=100)


class ValidationTests(unittest.TestCase):

    def test_invalid_decision_variant(self) -> None:
        with self.assertRaises(AgentLoopError):
            LoopDecision("bogus", "r")

    def test_invalid_run_need(self) -> None:
        with self.assertRaises(AgentLoopError):
            LoopRun("", LoopVariant.SEQUENTIAL, FailureMode.LOOP_CHURN,
                    ("freeze_loop",))

    def test_invalid_run_variant(self) -> None:
        with self.assertRaises(AgentLoopError):
            LoopRun("n", "bogus", FailureMode.LOOP_CHURN, ("freeze_loop",))

    def test_invalid_run_failure_mode(self) -> None:
        with self.assertRaises(AgentLoopError):
            LoopRun("n", LoopVariant.SEQUENTIAL, "bogus", ("freeze_loop",))

    def test_invalid_run_recovery(self) -> None:
        with self.assertRaises(AgentLoopError):
            LoopRun("n", LoopVariant.SEQUENTIAL, FailureMode.LOOP_CHURN,
                    ("bogus",))


if __name__ == "__main__":
    unittest.main()
