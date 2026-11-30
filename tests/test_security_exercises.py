"""Tests for capri_runtime.security_exercises (S120)."""

import unittest

from capri_runtime.security_exercises import (
    Exercise,
    ExerciseError,
    ExerciseParticipant,
    ExerciseReport,
    ExerciseObjective,
    ResponseAction,
    ScenarioEvent,
    score_exercise,
)


def _exercise() -> Exercise:
    exercise = Exercise("ransomware-tabletop", "tabletop")
    exercise.add_objective(ExerciseObjective("detect-incident",
                                             "detection"))
    exercise.add_objective(ExerciseObjective("comms-notification",
                                             "comms"))
    exercise.add_event(ScenarioEvent("e1", "encryption begins",
                                     "detect-incident", t_minutes=5.0))
    return exercise


class TestExercise(unittest.TestCase):

    def test_bad_kind(self):
        with self.assertRaises(ExerciseError):
            Exercise("x", "dance-off")

    def test_bad_category(self):
        with self.assertRaises(ExerciseError):
            ExerciseObjective("x", "cooking")

    def test_structure(self):
        exercise = _exercise()
        self.assertEqual(len(exercise.objectives), 2)
        self.assertEqual(len(exercise.events), 1)


class TestScoring(unittest.TestCase):

    def test_excellent_run(self):
        exercise = _exercise()
        actions = [
            ResponseAction("blue", "e1", "detect-incident", 3.0, True),
            ResponseAction("blue", "", "comms-notification", 4.0, True),
        ]
        report: ExerciseReport = score_exercise(exercise, actions)
        self.assertEqual(report.level, "excellent")
        self.assertEqual(report.score, 100.0)
        self.assertEqual(report.findings, [])

    def test_missed_objective(self):
        exercise = _exercise()
        actions = [ResponseAction("blue", "e1", "detect-incident", 3.0)]
        report = score_exercise(exercise, actions)
        self.assertLess(report.score, 100.0)
        self.assertTrue(any("comms-notification" in f
                            for f in report.findings))

    def test_late_response(self):
        exercise = _exercise()
        actions = [
            ResponseAction("blue", "e1", "detect-incident", 45.0, True),
            ResponseAction("blue", "", "comms-notification", 5.0, True),
        ]
        report = score_exercise(exercise, actions,
                                target_latency_minutes=30.0)
        self.assertEqual(report.score, 85.0)
        self.assertIn("responded late", report.findings[0])

    def test_no_actions(self):
        report = score_exercise(_exercise(), [])
        self.assertEqual(report.score, 0.0)
        self.assertEqual(report.level, "poor")
        self.assertEqual(len(report.objective_results), 2)


if __name__ == "__main__":
    unittest.main()
