import unittest

from capri_runtime.distributed_training_engineering import (
    ClusterSpec, DistributedError, DistributedRun, TrainingJob,
    check_job, check_spec, score_distributed_risk,
)


def _spec(**over):
    base = dict(spec_id="spec-1", nodes_configured=True, sync_verified=True,
                fault_tolerant=True, communication_secure=True)
    base.update(over)
    return ClusterSpec(**base)


def _job(spec, **over):
    base = dict(job_id="job-1", spec=spec, strategy_set=True,
                checkpoint_interval_set=True, progress_tracked=True)
    base.update(over)
    return TrainingJob(**base)


def _run(job, **over):
    base = dict(run_id="run-1", job=job, throughput_verified=True,
                wall_clock_bounded=True, completion_verified=True)
    base.update(over)
    return DistributedRun(**base)


class TestS230DistributedTraining(unittest.TestCase):

    def test_check_spec_pass(self):
        self.assertTrue(check_spec(_spec()).safe)

    def test_check_spec_fail_nodes(self):
        v = check_spec(_spec(nodes_configured=False))
        self.assertFalse(v.safe)
        self.assertIn("nodes-unconfigured", v.reasons)

    def test_check_spec_fail_sync(self):
        v = check_spec(_spec(sync_verified=False))
        self.assertIn("sync-unverified", v.reasons)

    def test_check_spec_fail_fault(self):
        v = check_spec(_spec(fault_tolerant=False))
        self.assertIn("fault-tolerance-missing", v.reasons)

    def test_check_spec_fail_communication(self):
        v = check_spec(_spec(communication_secure=False))
        self.assertIn("communication-insecure", v.reasons)

    def test_check_job_pass(self):
        self.assertTrue(check_job(_job(_spec())).safe)

    def test_check_job_fail_strategy(self):
        v = check_job(_job(_spec(), strategy_set=False))
        self.assertFalse(v.safe)
        self.assertIn("strategy-unset", v.reasons)

    def test_check_job_fail_checkpoint(self):
        v = check_job(_job(_spec(), checkpoint_interval_set=False))
        self.assertIn("checkpoint-unset", v.reasons)

    def test_check_job_fail_progress(self):
        v = check_job(_job(_spec(), progress_tracked=False))
        self.assertIn("progress-untracked", v.reasons)

    def test_score_low_clean(self):
        risk = score_distributed_risk(_run(_job(_spec())),
                                      check_spec(_spec()), check_job(_job(_spec())))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_stall_critical(self):
        risk = score_distributed_risk(_run(_job(_spec())),
                                      check_spec(_spec()), check_job(_job(_spec())),
                                      stall=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("training-stall", risk.factors)

    def test_score_spec_reason_weight(self):
        v = check_spec(_spec(sync_verified=False))
        risk = score_distributed_risk(_run(_job(_spec(sync_verified=False))),
                                      v, check_job(_job(_spec())))
        self.assertIn("sync-unverified", risk.factors)

    def test_score_job_reason_weight(self):
        v = check_job(_job(_spec(), strategy_set=False))
        risk = score_distributed_risk(_run(_job(_spec(), strategy_set=False)),
                                      check_spec(_spec()), v)
        self.assertIn("strategy-unset", risk.factors)

    def test_score_throughput_unverified(self):
        risk = score_distributed_risk(
            _run(_job(_spec()), throughput_verified=False),
            check_spec(_spec()), check_job(_job(_spec())))
        self.assertIn("throughput-unverified", risk.factors)

    def test_score_completion_unverified(self):
        risk = score_distributed_risk(
            _run(_job(_spec()), completion_verified=False),
            check_spec(_spec()), check_job(_job(_spec())))
        self.assertIn("completion-unverified", risk.factors)

    def test_score_capped(self):
        risk = score_distributed_risk(
            _run(_job(_spec(nodes_configured=False, sync_verified=False,
                            fault_tolerant=False, communication_secure=False),
                       strategy_set=False, checkpoint_interval_set=False,
                       progress_tracked=False),
                 throughput_verified=False, wall_clock_bounded=False,
                 completion_verified=False),
            check_spec(_spec(nodes_configured=False, sync_verified=False,
                             fault_tolerant=False, communication_secure=False)),
            check_job(_job(_spec(nodes_configured=False, sync_verified=False,
                                 fault_tolerant=False, communication_secure=False),
                           strategy_set=False, checkpoint_interval_set=False,
                           progress_tracked=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_spec_id(self):
        with self.assertRaises(DistributedError):
            ClusterSpec(spec_id="", nodes_configured=True, sync_verified=True,
                        fault_tolerant=True, communication_secure=True)


if __name__ == "__main__":
    unittest.main()
