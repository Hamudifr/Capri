"""Tests for capri_runtime.agent_comparison - head-to-head agent scoring."""
from __future__ import annotations

import unittest

from capri_runtime.agent_comparison import (
    AgentRun,
    AgentComparisonError,
    AgentTaskScore,
    compare,
    score_task,
    summarize,
)


def _run(agent, task, passed, cost=0.1, time=10.0, i=1):
    return AgentRun(agent, task, passed, cost, time, i)


class AgentRunTests(unittest.TestCase):

    def test_valid(self) -> None:
        r = _run("a", "t", True, 0.1, 10.0, 1)
        self.assertTrue(r.passed)

    def test_accepts_int_cost_and_time(self) -> None:
        r = _run("a", "t", True, 1, 45, 1)
        self.assertEqual(r.cost, 1)

    def test_invalid_passed_rejected(self) -> None:
        with self.assertRaises(AgentComparisonError):
            _run("a", "t", "yes")

    def test_invalid_cost_rejected(self) -> None:
        with self.assertRaises(AgentComparisonError):
            _run("a", "t", True, -0.1)

    def test_invalid_run_index_rejected(self) -> None:
        with self.assertRaises(AgentComparisonError):
            _run("a", "t", True, 0.1, 1.0, 0)


class ScoreTaskTests(unittest.TestCase):

    def test_pass_rate_and_averages(self) -> None:
        runs = (
            _run("a", "t", True, 0.10, 10, 1),
            _run("a", "t", False, 0.20, 20, 2),
            _run("a", "t", True, 0.30, 30, 3),
        )
        s = score_task(runs)
        self.assertEqual(s.runs, 3)
        self.assertEqual(s.passed_runs, 2)
        self.assertAlmostEqual(s.pass_rate, 2 / 3)
        self.assertAlmostEqual(s.avg_cost, 0.2)
        self.assertAlmostEqual(s.avg_time, 20.0)

    def test_mixed_agents_rejected(self) -> None:
        runs = (_run("a", "t", True, 0.1, 1, 1), _run("b", "t", True, 0.1, 1, 2))
        with self.assertRaises(AgentComparisonError):
            score_task(runs)

    def test_empty_rejected(self) -> None:
        with self.assertRaises(AgentComparisonError):
            score_task(())


class SummarizeTests(unittest.TestCase):

    def test_consistency(self) -> None:
        scores = (
            score_task((_run("a", "t1", True, 0.1, 1, 1), _run("a", "t1", True, 0.1, 1, 2))),
            score_task((_run("a", "t2", True, 0.1, 1, 1), _run("a", "t2", False, 0.1, 1, 2))),
        )
        s = summarize(scores)
        self.assertEqual(s.tasks, 2)
        self.assertEqual(s.total_runs, 4)
        self.assertAlmostEqual(s.pass_rate, 0.75)  # 3 passed / 4 runs
        self.assertAlmostEqual(s.consistency, 0.5)  # only t1 passed every run

    def test_mixed_agents_rejected(self) -> None:
        scores = (score_task((_run("a", "t", True, 0.1, 1, 1),)),
                  score_task((_run("b", "t", True, 0.1, 1, 1),)))
        with self.assertRaises(AgentComparisonError):
            summarize(scores)


class CompareTests(unittest.TestCase):

    def test_ranks_by_pass_rate(self) -> None:
        runs = (
            _run("good", "t", True, 0.1, 1, 1),
            _run("good", "t", True, 0.1, 1, 2),
            _run("weak", "t", True, 0.1, 1, 1),
            _run("weak", "t", False, 0.1, 1, 2),
        )
        ranked = compare(runs)
        self.assertEqual([s.agent for s in ranked], ["good", "weak"])
        self.assertEqual(ranked[0].pass_rate, 1.0)
        self.assertAlmostEqual(ranked[1].pass_rate, 0.5)

    def test_cost_tiebreak(self) -> None:
        runs = (_run("expensive", "t", True, 0.5, 1, 1),
                _run("cheap", "t", True, 0.1, 1, 1))
        ranked = compare(runs)
        self.assertEqual([s.agent for s in ranked], ["cheap", "expensive"])

    def test_empty_runs(self) -> None:
        self.assertEqual(compare(()), ())

    def test_invalid_runs_rejected(self) -> None:
        with self.assertRaises(AgentComparisonError):
            compare("not-a-tuple")
        with self.assertRaises(AgentComparisonError):
            compare((_run("a", "t", True, 0.1, 1, 1), "bad"))


if __name__ == "__main__":
    unittest.main()
