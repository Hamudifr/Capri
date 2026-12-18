"""Tests for capri_runtime.module_regression - regression ledger and audit."""
from __future__ import annotations

import unittest

from capri_runtime.module_regression import (
    ModuleEntry,
    ModuleRegressionError,
    RegressionLedger,
    run_audit,
)


def _entry(name, downstream=(), command="pytest tests/test_x.py",
           rule="external -> run downstream"):
    return ModuleEntry(name, tuple(downstream), command, rule)


def _ledger():
    ledger = RegressionLedger()
    ledger.add(_entry("03", ["05", "07"]))
    ledger.add(_entry("05", ["07"]))
    ledger.add(_entry("07"))
    return ledger


class ModuleEntryTests(unittest.TestCase):

    def test_valid_entry(self) -> None:
        e = _entry("03", ["05"])
        self.assertEqual(e.name, "03")
        self.assertEqual(e.downstream, ("05",))

    def test_invalid_name_rejected(self) -> None:
        with self.assertRaises(ModuleRegressionError):
            _entry("")

    def test_empty_downstream_consumer_rejected(self) -> None:
        with self.assertRaises(ModuleRegressionError):
            _entry("03", ["  "])

    def test_empty_command_rejected(self) -> None:
        with self.assertRaises(ModuleRegressionError):
            _entry("03", command="  ")


class PropagationTests(unittest.TestCase):

    def test_full_transitive_propagation(self) -> None:
        self.assertEqual(_ledger().required_for(("03",)), ("03", "05", "07"))

    def test_mid_module_propagation(self) -> None:
        self.assertEqual(_ledger().required_for(("05",)), ("05", "07"))

    def test_leaf_module_propagation(self) -> None:
        self.assertEqual(_ledger().required_for(("07",)), ("07",))

    def test_multiple_changed_union(self) -> None:
        self.assertEqual(_ledger().required_for(("03", "05")), ("03", "05", "07"))

    def test_unknown_changed_module_raises(self) -> None:
        with self.assertRaises(ModuleRegressionError):
            _ledger().required_for(("ZZ",))

    def test_invalid_changed_rejected(self) -> None:
        with self.assertRaises(ModuleRegressionError):
            _ledger().required_for("not-a-tuple")


class AuditTests(unittest.TestCase):

    def test_all_green_passes(self) -> None:
        r = run_audit(_ledger(), ("03",), {"03": 0, "05": 0, "07": 0})
        self.assertTrue(r.passed)
        self.assertEqual(r.failures, ())
        self.assertEqual(r.required, ("03", "05", "07"))
        self.assertEqual(r.run, ("03", "05", "07"))

    def test_downstream_red_fails(self) -> None:
        r = run_audit(_ledger(), ("03",), {"03": 0, "05": 0, "07": 1})
        self.assertFalse(r.passed)
        self.assertEqual(r.failures, ("07",))

    def test_missing_command_counts_as_failure(self) -> None:
        r = run_audit(_ledger(), ("03",), {"03": 0, "05": 0})
        self.assertFalse(r.passed)
        self.assertEqual(r.failures, ("07",))
        self.assertEqual(r.run, ("03", "05"))

    def test_unverified_edge_blocks_all_green(self) -> None:
        r = run_audit(_ledger(), ("03",), {"03": 0, "05": 0, "07": 0},
                      unverified_edges=(("03", "05"),))
        self.assertFalse(r.passed)
        self.assertEqual(r.unverified, ("05",))

    def test_unrelated_unverified_edge_does_not_block(self) -> None:
        r = run_audit(_ledger(), ("07",), {"07": 0},
                      unverified_edges=(("03", "05"),))
        self.assertTrue(r.passed)

    def test_invalid_inputs_rejected(self) -> None:
        with self.assertRaises(ModuleRegressionError):
            run_audit("not-a-ledger", ("03",), {})
        with self.assertRaises(ModuleRegressionError):
            run_audit(_ledger(), ("03",), "not-a-dict")
        with self.assertRaises(ModuleRegressionError):
            run_audit(_ledger(), ("03",), {}, unverified_edges=("bad",))


class LedgerBoundsTests(unittest.TestCase):

    def test_bounded_eviction(self) -> None:
        ledger = RegressionLedger(max_modules=2)
        for i in range(4):
            ledger.add(_entry(f"m{i}"))
        self.assertEqual(ledger.count, 2)
        self.assertEqual(sorted(m.name for m in ledger.modules), ["m2", "m3"])

    def test_invalid_max_modules_rejected(self) -> None:
        with self.assertRaises(ModuleRegressionError):
            RegressionLedger(max_modules=0)
        with self.assertRaises(ModuleRegressionError):
            RegressionLedger(max_modules=1000)


if __name__ == "__main__":
    unittest.main()
