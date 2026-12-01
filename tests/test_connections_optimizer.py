"""Tests for capri_runtime.connections_optimizer - signal scoring model."""
from __future__ import annotations

import unittest

from capri_runtime.connections_optimizer import (
    ConnectionClass,
    ConnectionSignals,
    ConnectionsOptimizerError,
    OptimizeMode,
    ReviewPack,
    optimize,
    score_connection,
)


def _sig(handle="c", **kw):
    return ConnectionSignals(handle, **kw)


class SignalsValidationTests(unittest.TestCase):

    def test_invalid_handle_rejected(self) -> None:
        with self.assertRaises(ConnectionsOptimizerError):
            _sig("", reciprocity=True)
        with self.assertRaises(ConnectionsOptimizerError):
            _sig("x" * 129)

    def test_float_signals_must_be_in_range(self) -> None:
        with self.assertRaises(ConnectionsOptimizerError):
            _sig("x", bridge_value=1.5)
        with self.assertRaises(ConnectionsOptimizerError):
            _sig("x", engagement=-0.1)

    def test_float_signals_must_be_numbers(self) -> None:
        with self.assertRaises(ConnectionsOptimizerError):
            _sig("x", engagement="high")


class ScoringTests(unittest.TestCase):

    def test_strong_mutual_scores_high_and_keeps(self) -> None:
        s = _sig("alice", reciprocity=True, recent_activity=True,
                 priority_alignment=True, bridge_value=0.9,
                 engagement=0.8, responsiveness=0.7)
        result = score_connection(s, OptimizeMode.DEFAULT)
        self.assertEqual(result.classification, ConnectionClass.KEEP)
        self.assertAlmostEqual(result.net_score, 4.9)

    def test_stale_one_way_scores_low_and_prunes(self) -> None:
        s = _sig("bob", stale_one_way=True, off_priority=True)
        result = score_connection(s, OptimizeMode.DEFAULT)
        self.assertEqual(result.classification, ConnectionClass.PRUNE)
        self.assertAlmostEqual(result.net_score, -2.5)

    def test_mutual_not_penalized_for_no_follow_back(self) -> None:
        s = _sig("dave", reciprocity=True, no_follow_back=True)
        result = score_connection(s, OptimizeMode.DEFAULT)
        self.assertAlmostEqual(result.net_score, 1.0)
        self.assertEqual(result.classification, ConnectionClass.KEEP)

    def test_one_way_non_follow_back_penalized(self) -> None:
        s = _sig("eve", no_follow_back=True)
        result = score_connection(s, OptimizeMode.DEFAULT)
        self.assertAlmostEqual(result.net_score, -1.0)
        self.assertEqual(result.classification, ConnectionClass.PRUNE)

    def test_disappeared_penalized_heavily(self) -> None:
        s = _sig("gone", disappeared=True)
        result = score_connection(s, OptimizeMode.DEFAULT)
        self.assertAlmostEqual(result.net_score, -2.0)
        self.assertEqual(result.classification, ConnectionClass.PRUNE)


class ModeGatingTests(unittest.TestCase):

    def test_ambiguous_connection_classified_per_mode(self) -> None:
        s = _sig("carol", engagement=0.5)  # net = 0.4
        self.assertAlmostEqual(score_connection(s, OptimizeMode.DEFAULT).net_score, 0.4)
        self.assertEqual(score_connection(s, OptimizeMode.DEFAULT).classification,
                         ConnectionClass.REVIEW)
        self.assertEqual(score_connection(s, OptimizeMode.AGGRESSIVE).classification,
                         ConnectionClass.PRUNE)
        self.assertEqual(score_connection(s, OptimizeMode.LIGHT_PASS).classification,
                         ConnectionClass.REVIEW)

    def test_invalid_mode_rejected(self) -> None:
        with self.assertRaises(ConnectionsOptimizerError):
            score_connection(_sig(), "bogus_mode")


class OptimizeTests(unittest.TestCase):

    def test_optimize_builds_review_pack(self) -> None:
        alice = _sig("alice", reciprocity=True, recent_activity=True,
                     priority_alignment=True, bridge_value=0.9,
                     engagement=0.8, responsiveness=0.7)
        bob = _sig("bob", stale_one_way=True, off_priority=True)
        carol = _sig("carol", engagement=0.5)
        dave = _sig("dave", reciprocity=True, no_follow_back=True)
        pack = optimize((alice, bob, carol, dave), OptimizeMode.DEFAULT)
        self.assertIsInstance(pack, ReviewPack)
        self.assertEqual(pack.mode, OptimizeMode.DEFAULT)
        self.assertEqual([c.handle for c in pack.prune], ["bob"])
        self.assertEqual([c.handle for c in pack.review], ["carol"])
        self.assertEqual(sorted(c.handle for c in pack.keep), ["alice", "dave"])

    def test_optimize_invalid_input_rejected(self) -> None:
        with self.assertRaises(ConnectionsOptimizerError):
            optimize("not-a-tuple")
        with self.assertRaises(ConnectionsOptimizerError):
            optimize((_sig(), "bad"))

    def test_empty_optimize(self) -> None:
        pack = optimize((), OptimizeMode.DEFAULT)
        self.assertEqual(pack.prune, ())
        self.assertEqual(pack.review, ())
        self.assertEqual(pack.keep, ())


if __name__ == "__main__":
    unittest.main()
