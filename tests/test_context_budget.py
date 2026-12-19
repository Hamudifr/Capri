"""Tests for capri_runtime.context_budget - bounded context accounting."""
from __future__ import annotations

import unittest

from capri_runtime.context_budget import (
    CONTEXT_CATEGORIES,
    ContextBudget,
    ContextBudgetError,
    ContextComponent,
)


def _comp(name="c", size=100, cat="other"):
    return ContextComponent(name, size, cat)


class ContextComponentTests(unittest.TestCase):

    def test_valid_component(self) -> None:
        c = _comp("agent-a", 800, "agent_metadata")
        self.assertEqual(c.name, "agent-a")
        self.assertEqual(c.size_bytes, 800)

    def test_invalid_name_rejected(self) -> None:
        with self.assertRaises(ContextBudgetError):
            _comp("", 10)
        with self.assertRaises(ContextBudgetError):
            _comp("x" * 257, 10)

    def test_invalid_size_rejected(self) -> None:
        with self.assertRaises(ContextBudgetError):
            _comp("x", -1)
        with self.assertRaises(ContextBudgetError):
            _comp("x", 1.5)

    def test_invalid_category_rejected(self) -> None:
        with self.assertRaises(ContextBudgetError):
            _comp("x", 10, "nope")

    def test_categories_are_the_known_set(self) -> None:
        self.assertIn("unclassified", CONTEXT_CATEGORIES)
        self.assertIn("tool_schema", CONTEXT_CATEGORIES)


class ContextBudgetAccountingTests(unittest.TestCase):

    def test_total_and_sum_invariant(self) -> None:
        b = ContextBudget(capacity_bytes=10000)
        b.add_all((
            _comp("agent-a", 800, "agent_metadata"),
            _comp("skill-x", 1500, "skill_metadata"),
            _comp("tool-y", 400, "tool_schema"),
            _comp("misc", 300, "other"),
        ))
        self.assertEqual(b.total_bytes, 3000)
        self.assertTrue(b.categories_sum_to_total)
        self.assertEqual(b.category_bytes["skill_metadata"], 1500)

    def test_shares_sum_to_one(self) -> None:
        b = ContextBudget(capacity_bytes=1000)
        b.add_all((_comp("a", 300, "other"), _comp("b", 700, "tool_schema")))
        self.assertAlmostEqual(sum(b.shares.values()), 1.0)
        self.assertAlmostEqual(b.shares["tool_schema"], 0.7)

    def test_empty_budget(self) -> None:
        b = ContextBudget(capacity_bytes=1000)
        self.assertEqual(b.total_bytes, 0)
        self.assertTrue(b.categories_sum_to_total)
        self.assertEqual(sum(b.shares.values()), 0.0)
        self.assertEqual(b.headroom, 1000)
        self.assertTrue(b.fits)

    def test_headroom_and_utilization(self) -> None:
        b = ContextBudget(capacity_bytes=1000)
        b.add(_comp("x", 400, "other"))
        self.assertEqual(b.headroom, 600)
        self.assertAlmostEqual(b.utilization, 0.4)
        self.assertTrue(b.fits)

    def test_over_capacity_caps_utilization(self) -> None:
        b = ContextBudget(capacity_bytes=1000)
        b.add(_comp("x", 2500, "skill_metadata"))
        self.assertEqual(b.headroom, 0)
        self.assertEqual(b.utilization, 1.0)
        self.assertFalse(b.fits)

    def test_zero_capacity_utilization_is_zero(self) -> None:
        b = ContextBudget(capacity_bytes=0)
        b.add(_comp("x", 10, "other"))
        self.assertEqual(b.utilization, 0.0)

    def test_heaviest_ordering_and_top_n(self) -> None:
        b = ContextBudget(capacity_bytes=0)
        b.add_all((
            _comp("small", 100, "other"),
            _comp("big", 9000, "instruction_file"),
            _comp("mid", 500, "tool_schema"),
        ))
        self.assertEqual([c.name for c in b.heaviest], ["big", "mid", "small"])
        self.assertEqual([c.name for c in b.heaviest_n(2)], ["big", "mid"])


class ContextBudgetLedgerTests(unittest.TestCase):

    def test_fifo_eviction_keeps_newest(self) -> None:
        b = ContextBudget(capacity_bytes=0, max_per_category=2)
        for i in range(4):
            b.add(_comp(f"s{i}", 10, "skill_metadata"))
        kept = [c.name for c in b.components if c.category == "skill_metadata"]
        self.assertEqual(kept, ["s2", "s3"])
        self.assertEqual(b.evicted, 2)
        self.assertTrue(b.categories_sum_to_total)

    def test_eviction_does_not_affect_other_categories(self) -> None:
        b = ContextBudget(capacity_bytes=0, max_per_category=1)
        b.add(_comp("a1", 10, "tool_schema"))
        b.add(_comp("a2", 20, "tool_schema"))   # evicts a1
        b.add(_comp("o1", 30, "other"))
        self.assertEqual(b.category_bytes["tool_schema"], 20)
        self.assertEqual(b.category_bytes["other"], 30)

    def test_report_is_consistent(self) -> None:
        b = ContextBudget(capacity_bytes=1000)
        b.add_all((_comp("a", 300, "agent_metadata"), _comp("b", 200, "other")))
        report = b.report(top=3)
        self.assertTrue(report["categories_sum_to_total"])
        self.assertEqual(report["total_bytes"], 500)
        self.assertEqual(report["capacity_bytes"], 1000)
        self.assertEqual(len(report["heaviest"]), 2)

    def test_invalid_construction_rejected(self) -> None:
        with self.assertRaises(ContextBudgetError):
            ContextBudget(capacity_bytes=-1)
        with self.assertRaises(ContextBudgetError):
            ContextBudget(capacity_bytes=100, max_per_category=0)
        with self.assertRaises(ContextBudgetError):
            ContextBudget(capacity_bytes=100, max_per_category=999)

    def test_invalid_add_rejected(self) -> None:
        b = ContextBudget(capacity_bytes=10)
        with self.assertRaises(ContextBudgetError):
            b.add("not-a-component")
        with self.assertRaises(ContextBudgetError):
            b.add_all(("not-a-tuple-content",))

    def test_invalid_top_n_rejected(self) -> None:
        b = ContextBudget(capacity_bytes=10)
        with self.assertRaises(ContextBudgetError):
            b.heaviest_n(-1)


if __name__ == "__main__":
    unittest.main()
