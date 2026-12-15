import unittest

from capri_runtime.curriculum_engineering import (
    CurriculumConfig, CurriculumOperation, CurriculumRun,
    CurriculumEngineeringError, check_config, check_run, score_curriculum_risk,
)


def _config(**over):
    base = dict(config_id="cfg-1", task_sequencing_defined=True,
                difficulty_staged=True, prerequisites_ordered=True,
                evaluation_checkpoints_set=True)
    base.update(over)
    return CurriculumConfig(**base)


def _run(config, **over):
    base = dict(run_id="run-1", config=config, stage_completed=True,
                progress_verified=True, advancement_checked=True)
    base.update(over)
    return CurriculumRun(**base)


def _op(run, **over):
    base = dict(operation_id="op-1", run=run, sequencing_verified=True,
                stagnation_checked=True)
    base.update(over)
    return CurriculumOperation(**base)


class TestS262Curriculum(unittest.TestCase):

    def test_check_config_pass(self):
        self.assertTrue(check_config(_config()).safe)

    def test_check_config_fail_sequencing(self):
        v = check_config(_config(task_sequencing_defined=False))
        self.assertFalse(v.safe)
        self.assertIn("sequencing-undefined", v.reasons)

    def test_check_config_fail_difficulty(self):
        v = check_config(_config(difficulty_staged=False))
        self.assertIn("difficulty-unstaged", v.reasons)

    def test_check_config_fail_prereqs(self):
        v = check_config(_config(prerequisites_ordered=False))
        self.assertIn("prerequisites-unordered", v.reasons)

    def test_check_config_fail_checkpoints(self):
        v = check_config(_config(evaluation_checkpoints_set=False))
        self.assertIn("checkpoints-unset", v.reasons)

    def test_check_run_pass(self):
        self.assertTrue(check_run(_run(_config())).safe)

    def test_check_run_fail_stage(self):
        v = check_run(_run(_config(), stage_completed=False))
        self.assertFalse(v.safe)
        self.assertIn("stage-incomplete", v.reasons)

    def test_check_run_fail_progress(self):
        v = check_run(_run(_config(), progress_verified=False))
        self.assertIn("progress-unverified", v.reasons)

    def test_check_run_fail_advancement(self):
        v = check_run(_run(_config(), advancement_checked=False))
        self.assertIn("advancement-unchecked", v.reasons)

    def test_score_low_clean(self):
        risk = score_curriculum_risk(_op(_run(_config())),
                                     check_config(_config()), check_run(_run(_config())))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_failure_critical(self):
        risk = score_curriculum_risk(_op(_run(_config())),
                                     check_config(_config()), check_run(_run(_config())),
                                     curriculum_failure=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("curriculum-failure", risk.factors)

    def test_score_config_reason_weight(self):
        v = check_config(_config(difficulty_staged=False))
        risk = score_curriculum_risk(_op(_run(_config(difficulty_staged=False))),
                                     v, check_run(_run(_config())))
        self.assertIn("difficulty-unstaged", risk.factors)

    def test_score_run_reason_weight(self):
        v = check_run(_run(_config(), advancement_checked=False))
        risk = score_curriculum_risk(_op(_run(_config(), advancement_checked=False)),
                                     check_config(_config()), v)
        self.assertIn("advancement-unchecked", risk.factors)

    def test_score_sequencing_unverified(self):
        risk = score_curriculum_risk(_op(_run(_config()), sequencing_verified=False),
                                     check_config(_config()), check_run(_run(_config())))
        self.assertIn("sequencing-unverified", risk.factors)

    def test_score_stagnation_unchecked(self):
        risk = score_curriculum_risk(_op(_run(_config()), stagnation_checked=False),
                                     check_config(_config()), check_run(_run(_config())))
        self.assertIn("stagnation-unchecked", risk.factors)

    def test_score_capped(self):
        risk = score_curriculum_risk(
            _op(_run(_config(task_sequencing_defined=False, difficulty_staged=False,
                             prerequisites_ordered=False, evaluation_checkpoints_set=False),
                    stage_completed=False, progress_verified=False,
                    advancement_checked=False),
                sequencing_verified=False, stagnation_checked=False),
            check_config(_config(task_sequencing_defined=False, difficulty_staged=False,
                                 prerequisites_ordered=False,
                                 evaluation_checkpoints_set=False)),
            check_run(_run(_config(task_sequencing_defined=False, difficulty_staged=False,
                                   prerequisites_ordered=False,
                                   evaluation_checkpoints_set=False),
                           stage_completed=False, progress_verified=False,
                           advancement_checked=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_config_id(self):
        with self.assertRaises(CurriculumEngineeringError):
            CurriculumConfig(config_id="", task_sequencing_defined=True,
                             difficulty_staged=True, prerequisites_ordered=True,
                             evaluation_checkpoints_set=True)


if __name__ == "__main__":
    unittest.main()
