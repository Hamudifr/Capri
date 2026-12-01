"""Tests for capri_runtime.self_evaluation - 5-axis scorecard + evidence rule."""
from __future__ import annotations

import unittest

from capri_runtime.self_evaluation import (
    ALL_AXES,
    Axis,
    AxisScore,
    SelfEvaluation,
    SelfEvaluationError,
)


def _scores(*pairs):
    """Build a tuple of AxisScore from (axis, score, evidence) triples."""
    return tuple(AxisScore(a, s, e) for a, s, e in pairs)


GOOD = _scores(
    (Axis.ACCURACY, 5, "retries use exponential backoff; tests pass"),
    (Axis.COMPLETENESS, 4, "missing timeout handling"),
    (Axis.CLARITY, 5, "comments explain the backoff formula"),
    (Axis.ACTIONABILITY, 5, "single merge, no follow-up"),
    (Axis.CONCISENESS, 4, "retry loop could be extracted"),
)


class AxisScoreTests(unittest.TestCase):

    def test_valid(self) -> None:
        ax = AxisScore(Axis.ACCURACY, 4, "a concrete gap")
        self.assertEqual(ax.score, 4)

    def test_score_below_5_requires_evidence(self) -> None:
        with self.assertRaises(SelfEvaluationError):
            AxisScore(Axis.ACCURACY, 3, "")
        with self.assertRaises(SelfEvaluationError):
            AxisScore(Axis.ACCURACY, 3, "   ")

    def test_score_5_allows_empty_evidence(self) -> None:
        ax = AxisScore(Axis.CLARITY, 5, "")
        self.assertEqual(ax.score, 5)

    def test_invalid_score_rejected(self) -> None:
        with self.assertRaises(SelfEvaluationError):
            AxisScore(Axis.ACCURACY, 0, "evidence")
        with self.assertRaises(SelfEvaluationError):
            AxisScore(Axis.ACCURACY, 6, "evidence")
        with self.assertRaises(SelfEvaluationError):
            AxisScore(Axis.ACCURACY, True, "evidence")

    def test_invalid_axis_rejected(self) -> None:
        with self.assertRaises(SelfEvaluationError):
            AxisScore("accuracy", 5, "")


class SelfEvaluationTests(unittest.TestCase):

    def test_valid_and_overall(self) -> None:
        ev = SelfEvaluation("task", "summary", GOOD, ("improve",), "self-check")
        # 5+4+5+5+4 = 23 / 5 = 4.6
        self.assertEqual(ev.overall, 4.6)

    def test_overall_rounding(self) -> None:
        scores = _scores(
            (Axis.ACCURACY, 3, "gap a"), (Axis.COMPLETENESS, 3, "gap b"),
            (Axis.CLARITY, 3, "gap c"), (Axis.ACTIONABILITY, 3, "gap d"),
            (Axis.CONCISENESS, 3, "gap e"),
        )
        ev = SelfEvaluation("t", "s", scores, (), "")
        self.assertEqual(ev.overall, 3.0)

    def test_all_five_axes_required(self) -> None:
        with self.assertRaises(SelfEvaluationError):
            SelfEvaluation("t", "s", GOOD[:4], (), "")
        with self.assertRaises(SelfEvaluationError):
            SelfEvaluation("t", "s", GOOD + GOOD[:1], (), "")

    def test_duplicate_axis_rejected(self) -> None:
        dup = _scores(
            (Axis.ACCURACY, 5, "ok"), (Axis.ACCURACY, 4, "gap"),
            (Axis.CLARITY, 5, "ok"), (Axis.ACTIONABILITY, 5, "ok"),
            (Axis.CONCISENESS, 5, "ok"),
        )
        with self.assertRaises(SelfEvaluationError):
            SelfEvaluation("t", "s", dup, (), "")

    def test_score_for(self) -> None:
        ev = SelfEvaluation("t", "s", GOOD, (), "")
        self.assertEqual(ev.score_for(Axis.ACCURACY), 5)
        self.assertEqual(ev.score_for(Axis.COMPLETENESS), 4)
        with self.assertRaises(SelfEvaluationError):
            ev.score_for("accuracy")

    def test_weak_axes(self) -> None:
        ev = SelfEvaluation("t", "s", GOOD, (), "")
        self.assertEqual(ev.weak_axes(), ())
        weak = _scores(
            (Axis.ACCURACY, 2, "wrong lib"), (Axis.COMPLETENESS, 3, "missing"),
            (Axis.CLARITY, 4, "ok"), (Axis.ACTIONABILITY, 2, "no tests"),
            (Axis.CONCISENESS, 3, "bloated"),
        )
        ev2 = SelfEvaluation("t", "s", weak, (), "")
        self.assertEqual(
            ev2.weak_axes(),
            (Axis.ACCURACY, Axis.COMPLETENESS, Axis.ACTIONABILITY, Axis.CONCISENESS),
        )

    def test_invalid_inputs_rejected(self) -> None:
        with self.assertRaises(SelfEvaluationError):
            SelfEvaluation("", "s", GOOD, (), "")
        with self.assertRaises(SelfEvaluationError):
            SelfEvaluation("t", "s", GOOD, ("ok", 5), "")


if __name__ == "__main__":
    unittest.main()
