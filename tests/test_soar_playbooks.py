"""Tests for S106 — SOAR / security orchestration playbooks."""

from __future__ import annotations

import unittest

from capri_runtime.soar_playbooks import (
    Playbook,
    PlaybookExecutor,
    PlaybookRun,
    PlaybookTrigger,
    RunResult,
    SOARError,
    Task,
    summarize_run,
)


def build_playbook() -> Playbook:
    playbook = Playbook("phishing-response", "1.0")
    playbook.add_task(Task("enrich", "enrich"))
    playbook.add_task(Task("isolate", "isolate", depends_on=("enrich",)))
    playbook.add_task(Task("notify", "notify", depends_on=("enrich",)))
    return playbook


class TestPlaybook(unittest.TestCase):
    def test_task_order(self) -> None:
        order = build_playbook().task_order()
        self.assertEqual(order[0], "enrich")
        self.assertIn("isolate", order)
        self.assertIn("notify", order)
        # dependencies before dependents
        self.assertLess(order.index("enrich"), order.index("isolate"))

    def test_cycle(self) -> None:
        playbook = Playbook("cyclic", "1.0")
        playbook.add_task(Task("a", "query", depends_on=("b",)))
        playbook.add_task(Task("b", "query", depends_on=("a",)))
        self.assertEqual(playbook.task_order(), [])

    def test_invalid_action(self) -> None:
        with self.assertRaises(SOARError):
            Task("x", "exploit")


class TestTrigger(unittest.TestCase):
    def test_invalid(self) -> None:
        with self.assertRaises(SOARError):
            PlaybookTrigger("poll", "every-5m")


class TestExecutor(unittest.TestCase):
    def test_success(self) -> None:
        run: PlaybookRun = PlaybookExecutor().run(build_playbook())
        self.assertTrue(run.completed)
        self.assertTrue(run.success)
        self.assertEqual(set(run.states.keys()),
                         {"enrich", "isolate", "notify"})

    def test_failure(self) -> None:
        playbook = build_playbook()
        playbook.add_task(Task("fail-isolate", "isolate",
                               depends_on=("enrich",)))
        run = PlaybookExecutor().run(playbook)
        self.assertTrue(run.completed)
        self.assertFalse(run.success)
        self.assertEqual(run.failed_tasks, ["fail-isolate"])

    def test_summary(self) -> None:
        run = PlaybookExecutor().run(build_playbook())
        summary: RunResult = summarize_run(run)
        self.assertEqual(summary.outcome, "success")
        self.assertEqual(len(summary.executed_tasks), 3)


if __name__ == "__main__":
    unittest.main()
