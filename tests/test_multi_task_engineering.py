import unittest

from capri_runtime.multi_task_engineering import (
    MultiTaskConfig, MultiTaskOperation, MultiTaskRun,
    MultiTaskEngineeringError, check_config, check_run, score_multi_task_risk,
)


def _config(**over):
    base = dict(config_id="cfg-1", tasks_selected=True,
                shared_representation_configured=True, task_balancing_configured=True,
                interference_control_configured=True)
    base.update(over)
    return MultiTaskConfig(**base)


def _run(config, **over):
    base = dict(run_id="run-1", config=config, tasks_trained=True,
                balancing_verified=True, interference_checked=True)
    base.update(over)
    return MultiTaskRun(**base)


def _op(run, **over):
    base = dict(operation_id="op-1", run=run, task_performance_verified=True,
                generalization_checked=True)
    base.update(over)
    return MultiTaskOperation(**base)


class TestS263MultiTask(unittest.TestCase):

    def test_check_config_pass(self):
        self.assertTrue(check_config(_config()).safe)

    def test_check_config_fail_tasks(self):
        v = check_config(_config(tasks_selected=False))
        self.assertFalse(v.safe)
        self.assertIn("tasks-unselected", v.reasons)

    def test_check_config_fail_representation(self):
        v = check_config(_config(shared_representation_configured=False))
        self.assertIn("representation-unconfigured", v.reasons)

    def test_check_config_fail_balancing(self):
        v = check_config(_config(task_balancing_configured=False))
        self.assertIn("balancing-unconfigured", v.reasons)

    def test_check_config_fail_interference(self):
        v = check_config(_config(interference_control_configured=False))
        self.assertIn("interference-unconfigured", v.reasons)

    def test_check_run_pass(self):
        self.assertTrue(check_run(_run(_config())).safe)

    def test_check_run_fail_trained(self):
        v = check_run(_run(_config(), tasks_trained=False))
        self.assertFalse(v.safe)
        self.assertIn("tasks-untrained", v.reasons)

    def test_check_run_fail_balancing(self):
        v = check_run(_run(_config(), balancing_verified=False))
        self.assertIn("balancing-unverified", v.reasons)

    def test_check_run_fail_interference(self):
        v = check_run(_run(_config(), interference_checked=False))
        self.assertIn("interference-unchecked", v.reasons)

    def test_score_low_clean(self):
        risk = score_multi_task_risk(_op(_run(_config())),
                                     check_config(_config()), check_run(_run(_config())))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_failure_critical(self):
        risk = score_multi_task_risk(_op(_run(_config())),
                                     check_config(_config()), check_run(_run(_config())),
                                     task_interference=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("task-interference", risk.factors)

    def test_score_config_reason_weight(self):
        v = check_config(_config(task_balancing_configured=False))
        risk = score_multi_task_risk(_op(_run(_config(task_balancing_configured=False))),
                                     v, check_run(_run(_config())))
        self.assertIn("balancing-unconfigured", risk.factors)

    def test_score_run_reason_weight(self):
        v = check_run(_run(_config(), interference_checked=False))
        risk = score_multi_task_risk(_op(_run(_config(), interference_checked=False)),
                                     check_config(_config()), v)
        self.assertIn("interference-unchecked", risk.factors)

    def test_score_task_performance_unverified(self):
        risk = score_multi_task_risk(_op(_run(_config()), task_performance_verified=False),
                                     check_config(_config()), check_run(_run(_config())))
        self.assertIn("task-performance-unverified", risk.factors)

    def test_score_generalization_unchecked(self):
        risk = score_multi_task_risk(_op(_run(_config()), generalization_checked=False),
                                     check_config(_config()), check_run(_run(_config())))
        self.assertIn("generalization-unchecked", risk.factors)

    def test_score_capped(self):
        risk = score_multi_task_risk(
            _op(_run(_config(tasks_selected=False, shared_representation_configured=False,
                             task_balancing_configured=False,
                             interference_control_configured=False),
                    tasks_trained=False, balancing_verified=False,
                    interference_checked=False),
                task_performance_verified=False, generalization_checked=False),
            check_config(_config(tasks_selected=False, shared_representation_configured=False,
                                 task_balancing_configured=False,
                                 interference_control_configured=False)),
            check_run(_run(_config(tasks_selected=False, shared_representation_configured=False,
                                   task_balancing_configured=False,
                                   interference_control_configured=False),
                           tasks_trained=False, balancing_verified=False,
                           interference_checked=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_config_id(self):
        with self.assertRaises(MultiTaskEngineeringError):
            MultiTaskConfig(config_id="", tasks_selected=True,
                            shared_representation_configured=True,
                            task_balancing_configured=True,
                            interference_control_configured=True)


if __name__ == "__main__":
    unittest.main()
