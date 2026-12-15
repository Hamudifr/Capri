"""Tests for the swarm evaluation harness (capri_runtime/swarm_eval.py)."""
from __future__ import annotations

import unittest

from capri_runtime.proof import PARTIAL, REFUTED, UNVERIFIABLE, VERIFIED
from capri_runtime.swarm import SwarmAgent, SwarmTask
from capri_runtime.swarm_eval import (
    EvalCase,
    EvalReport,
    SwarmEvalError,
    SwarmEvaluator,
)


def _fleet():
    return (
        SwarmAgent("coder", "Coder", frozenset({"code", "test"})),
        SwarmAgent("writer", "Writer", frozenset({"write"})),
        SwarmAgent("generalist", "Generalist", frozenset({"code", "write", "math"})),
    )


def _tasks(*caps):
    return tuple(SwarmTask(f"t-{cap}", cap) for cap in caps)


class EvalCaseTests(unittest.TestCase):
    def test_requires_tasks(self) -> None:
        with self.assertRaises(SwarmEvalError):
            EvalCase("c1", (), {})

    def test_requires_case_id(self) -> None:
        with self.assertRaises(SwarmEvalError):
            EvalCase("  ", _tasks("code"), {"code": VERIFIED})

    def test_invalid_status_rejected(self) -> None:
        with self.assertRaises(SwarmEvalError):
            EvalCase("c1", _tasks("code"), {"code": "bogus"})

    def test_non_task_rejected(self) -> None:
        with self.assertRaises(SwarmEvalError):
            EvalCase("c1", ("nope",), {"code": VERIFIED})

    def test_valid_case(self) -> None:
        c = EvalCase("c1", _tasks("code"), {"code": VERIFIED})
        self.assertEqual(c.case_id, "c1")


class EvaluatorConstructionTests(unittest.TestCase):
    def test_requires_non_empty_fleet(self) -> None:
        with self.assertRaises(SwarmEvalError):
            SwarmEvaluator(())

    def test_rejects_non_agent(self) -> None:
        with self.assertRaises(SwarmEvalError):
            SwarmEvaluator(("not-an-agent",))


class RunTests(unittest.TestCase):
    def test_all_verified(self) -> None:
        ev = SwarmEvaluator(_fleet())
        cases = (
            EvalCase("c1", _tasks("code", "write"), {"code": VERIFIED, "write": VERIFIED}),
            EvalCase("c2", _tasks("math"), {"math": VERIFIED}),
        )
        report = ev.run(cases)
        self.assertEqual(report.cases_run, 2)
        self.assertEqual(report.task_success_rate, 1.0)
        self.assertEqual(report.swarm_verified_rate, 1.0)
        self.assertEqual(report.failures, {"refuted": 0, "unassigned": 0, "partial": 0, "unverifiable": 0})

    def test_refuted_fails_swarm_and_counts(self) -> None:
        ev = SwarmEvaluator(_fleet())
        report = ev.run((EvalCase("c1", _tasks("code"), {"code": REFUTED}),))
        self.assertEqual(report.swarm_verified_rate, 0.0)
        self.assertEqual(report.task_success_rate, 0.0)
        self.assertEqual(report.failures["refuted"], 1)

    def test_unassigned_counts(self) -> None:
        # "quantum" has no scripted behaviour -> no agent is capable -> unassigned.
        ev = SwarmEvaluator(_fleet())
        report = ev.run((EvalCase("c1", _tasks("quantum"), {}),))
        self.assertEqual(report.failures["unassigned"], 1)
        self.assertEqual(report.swarm_verified_rate, 0.0)

    def test_partial_and_unverifiable_counts(self) -> None:
        ev = SwarmEvaluator(_fleet())
        report = ev.run((
            EvalCase("c1", _tasks("code", "write"),
                     {"code": PARTIAL, "write": UNVERIFIABLE}),
        ))
        self.assertEqual(report.failures["partial"], 1)
        self.assertEqual(report.failures["unverifiable"], 1)
        self.assertEqual(report.swarm_verified_rate, 0.0)

    def test_mixed_case_verified_rate(self) -> None:
        ev = SwarmEvaluator(_fleet())
        cases = (
            EvalCase("ok", _tasks("code"), {"code": VERIFIED}),
            EvalCase("bad", _tasks("code"), {"code": REFUTED}),
        )
        report = ev.run(cases)
        self.assertEqual(report.swarm_verified_rate, 0.5)
        self.assertEqual(report.task_success_rate, 0.5)

    def test_task_success_rate_is_per_task(self) -> None:
        ev = SwarmEvaluator(_fleet())
        # one case, two tasks: code verified, write refuted -> 50% task success
        report = ev.run((EvalCase("c1", _tasks("code", "write"),
                                  {"code": VERIFIED, "write": REFUTED}),))
        self.assertEqual(report.task_success_rate, 0.5)

    def test_baseline_delta(self) -> None:
        ev = SwarmEvaluator(_fleet())
        cases = (
            EvalCase("ok", _tasks("code"), {"code": VERIFIED}),
            EvalCase("bad", _tasks("code"), {"code": REFUTED}),
        )
        report = ev.run(cases, baseline=0.0)
        self.assertEqual(report.baseline_delta, 0.5)

    def test_baseline_none(self) -> None:
        ev = SwarmEvaluator(_fleet())
        report = ev.run((EvalCase("c1", _tasks("code"), {"code": VERIFIED}),))
        self.assertIsNone(report.baseline_delta)

    def test_requires_cases(self) -> None:
        ev = SwarmEvaluator(_fleet())
        with self.assertRaises(SwarmEvalError):
            ev.run(())

    def test_rejects_non_case(self) -> None:
        ev = SwarmEvaluator(_fleet())
        with self.assertRaises(SwarmEvalError):
            ev.run(("not-a-case",))


class ReportValidationTests(unittest.TestCase):
    def test_invalid_rate(self) -> None:
        with self.assertRaises(SwarmEvalError):
            EvalReport(1, 1.5, 0.5, {}, None)

    def test_invalid_cases_run(self) -> None:
        with self.assertRaises(SwarmEvalError):
            EvalReport(-1, 0.5, 0.5, {}, None)

    def test_invalid_failures(self) -> None:
        with self.assertRaises(SwarmEvalError):
            EvalReport(1, 0.5, 0.5, {"refuted": -1}, None)

    def test_invalid_baseline_delta(self) -> None:
        with self.assertRaises(SwarmEvalError):
            EvalReport(1, 0.5, 0.5, {}, "nope")


class DeterminismTests(unittest.TestCase):
    def test_same_cases_same_report(self) -> None:
        ev = SwarmEvaluator(_fleet())
        cases = (
            EvalCase("c1", _tasks("code", "write"),
                     {"code": VERIFIED, "write": REFUTED}),
            EvalCase("c2", _tasks("math"), {"math": PARTIAL}),
        )
        r1 = ev.run(cases)
        r2 = ev.run(cases)
        self.assertEqual(r1, r2)


if __name__ == "__main__":
    unittest.main()
