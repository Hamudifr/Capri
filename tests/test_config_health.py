"""Tests for capri_runtime.config_health - rule staleness analyzer."""
from __future__ import annotations

import unittest

from capri_runtime.config_health import (
    ConfigHealthError,
    RuleHealthLog,
    RuleRecord,
    StalenessReport,
)


def _rec(rule="g", fires=0):
    return RuleRecord(rule, fires)


class RuleRecordTests(unittest.TestCase):

    def test_valid_record(self) -> None:
        r = _rec("guard", 3)
        self.assertEqual(r.rule, "guard")
        self.assertEqual(r.fires, 3)

    def test_invalid_rule_rejected(self) -> None:
        with self.assertRaises(ConfigHealthError):
            _rec("", 0)
        with self.assertRaises(ConfigHealthError):
            _rec("x" * 257, 0)

    def test_invalid_fires_rejected(self) -> None:
        with self.assertRaises(ConfigHealthError):
            _rec("x", -1)
        with self.assertRaises(ConfigHealthError):
            _rec("x", "3")
        with self.assertRaises(ConfigHealthError):
            _rec("x", True)


class StalenessTests(unittest.TestCase):

    def test_stale_rule_flagged(self) -> None:
        log = RuleHealthLog(window=5)
        log.add_many((_rec("a", 0), _rec("b", 3), _rec("a", 0),
                      _rec("b", 2), _rec("a", 0)))
        r = log.analyze()
        self.assertEqual(r.stale_rules, ("a",))
        self.assertEqual(r.active_rules, ("b",))
        self.assertEqual(r.fire_totals, {"a": 0, "b": 5})

    def test_verdict_needs_enough_records(self) -> None:
        log = RuleHealthLog(window=5)
        log.add_many((_rec("x", 0), _rec("y", 1)))
        r = log.analyze()
        self.assertFalse(r.verdict_possible)
        self.assertEqual(r.total_records, 2)

    def test_verdict_possible_at_window(self) -> None:
        log = RuleHealthLog(window=5)
        for _ in range(5):
            log.add(_rec("x", 0))
        self.assertTrue(log.analyze().verdict_possible)

    def test_fifo_window_only_counts_recent(self) -> None:
        log = RuleHealthLog(window=3)
        log.add_many((_rec("a", 5), _rec("a", 5), _rec("a", 0), _rec("a", 0)))
        self.assertEqual(log.size, 3)
        # last 3 records are [5, 0, 0]
        self.assertEqual(log.analyze().fire_totals, {"a": 5})

    def test_active_only_no_stale(self) -> None:
        log = RuleHealthLog(window=2)
        log.add_many((_rec("g", 1), _rec("g", 4)))
        r = log.analyze()
        self.assertEqual(r.stale_rules, ())
        self.assertEqual(r.active_rules, ("g",))

    def test_empty_log(self) -> None:
        r = RuleHealthLog(window=5).analyze()
        self.assertFalse(r.verdict_possible)
        self.assertEqual(r.total_records, 0)
        self.assertEqual(r.stale_rules, ())
        self.assertEqual(r.active_rules, ())


class JsonlParsingTests(unittest.TestCase):

    def test_from_jsonl_parses_and_skips_bad_lines(self) -> None:
        text = "\n".join([
            '{"rule": "p", "fires": 2}',
            "not json",
            '{"rule": "q", "fires": 0}',
            '{"rule": "p", "fires": 1}',
            '{"rule": "q", "fires": 0}',
        ])
        log = RuleHealthLog.from_jsonl(text, window=5)
        self.assertEqual(log.size, 4)
        r = log.analyze()
        self.assertEqual(r.stale_rules, ("q",))
        self.assertEqual(r.active_rules, ("p",))

    def test_from_jsonl_skips_non_object(self) -> None:
        log = RuleHealthLog.from_jsonl('[1,2,3]\n{"rule":"x","fires":1}', window=5)
        self.assertEqual(log.size, 1)


class LogBoundsTests(unittest.TestCase):

    def test_invalid_window_rejected(self) -> None:
        with self.assertRaises(ConfigHealthError):
            RuleHealthLog(window=0)
        with self.assertRaises(ConfigHealthError):
            RuleHealthLog(window=100)

    def test_invalid_add_rejected(self) -> None:
        log = RuleHealthLog(window=5)
        with self.assertRaises(ConfigHealthError):
            log.add("nope")
        with self.assertRaises(ConfigHealthError):
            log.add_many(("nope",))


if __name__ == "__main__":
    unittest.main()
