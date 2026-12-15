import unittest

from capri_runtime.lifelong_learning_engineering import (
    ContinualTask, LifelongError, LearningProgram, check_program,
    check_task, score_lifelong_risk,
)


def _task(**over):
    base = dict(task_id="task-1", task_identified=True,
                distribution_represented=True, data_available=True,
                memory_budget_set=True)
    base.update(over)
    return ContinualTask(**base)


def _program(task, **over):
    base = dict(program_id="prog-1", task=task, forgetting_guarded=True,
                transfer_enabled=True, replay_configured=True)
    base.update(over)
    return LearningProgram(**base)


class TestS231LifelongLearning(unittest.TestCase):

    def test_check_task_pass(self):
        self.assertTrue(check_task(_task()).safe)

    def test_check_task_fail_identified(self):
        v = check_task(_task(task_identified=False))
        self.assertFalse(v.safe)
        self.assertIn("task-unidentified", v.reasons)

    def test_check_task_fail_distribution(self):
        v = check_task(_task(distribution_represented=False))
        self.assertIn("distribution-unrepresented", v.reasons)

    def test_check_task_fail_data(self):
        v = check_task(_task(data_available=False))
        self.assertIn("data-unavailable", v.reasons)

    def test_check_task_fail_memory(self):
        v = check_task(_task(memory_budget_set=False))
        self.assertIn("memory-budget-unset", v.reasons)

    def test_check_program_pass(self):
        self.assertTrue(check_program(_program(_task())).safe)

    def test_check_program_fail_forgetting(self):
        v = check_program(_program(_task(), forgetting_guarded=False))
        self.assertFalse(v.safe)
        self.assertIn("forgetting-unguarded", v.reasons)

    def test_check_program_fail_transfer(self):
        v = check_program(_program(_task(), transfer_enabled=False))
        self.assertIn("transfer-disabled", v.reasons)

    def test_check_program_fail_replay(self):
        v = check_program(_program(_task(), replay_configured=False))
        self.assertIn("replay-unconfigured", v.reasons)

    def test_score_low_clean(self):
        risk = score_lifelong_risk(_program(_task()),
                                   check_task(_task()), check_program(_program(_task())))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_forgetting_critical(self):
        risk = score_lifelong_risk(_program(_task()),
                                   check_task(_task()), check_program(_program(_task())),
                                   catastrophic_forgetting=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("catastrophic-forgetting", risk.factors)

    def test_score_task_reason_weight(self):
        v = check_task(_task(data_available=False))
        risk = score_lifelong_risk(_program(_task(data_available=False)),
                                   v, check_program(_program(_task())))
        self.assertIn("data-unavailable", risk.factors)

    def test_score_program_reason_weight(self):
        v = check_program(_program(_task(), transfer_enabled=False))
        risk = score_lifelong_risk(_program(_task(), transfer_enabled=False),
                                   check_task(_task()), v)
        self.assertIn("transfer-disabled", risk.factors)

    def test_score_forgetting_guard_missing(self):
        risk = score_lifelong_risk(_program(_task(), forgetting_guarded=False),
                                   check_task(_task()), check_program(_program(_task())))
        self.assertIn("forgetting-guard-missing", risk.factors)

    def test_score_replay_missing(self):
        risk = score_lifelong_risk(_program(_task(), replay_configured=False),
                                   check_task(_task()), check_program(_program(_task())))
        self.assertIn("replay-missing", risk.factors)

    def test_score_capped(self):
        risk = score_lifelong_risk(
            _program(_task(task_identified=False, distribution_represented=False,
                           data_available=False, memory_budget_set=False),
                     forgetting_guarded=False, transfer_enabled=False,
                     replay_configured=False),
            check_task(_task(task_identified=False, distribution_represented=False,
                             data_available=False, memory_budget_set=False)),
            check_program(_program(_task(task_identified=False,
                                         distribution_represented=False,
                                         data_available=False,
                                         memory_budget_set=False),
                                   forgetting_guarded=False, transfer_enabled=False,
                                   replay_configured=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_task_id(self):
        with self.assertRaises(LifelongError):
            ContinualTask(task_id="", task_identified=True,
                          distribution_represented=True, data_available=True,
                          memory_budget_set=True)


if __name__ == "__main__":
    unittest.main()
