"""Tests for capri_runtime.deception_security (S130)."""

import unittest

from capri_runtime.deception_security import (
    DeceptionCoverage,
    DeceptionEfficacy,
    DeceptionGrid,
    DeceptionSecurityError,
    DecoyAsset,
    DecoyExposure,
    HoneytokenVerdict,
    Interaction,
    check_honeytoken,
    coverage_report,
    exposure_report,
    score_deception,
)


class TestDecoys(unittest.TestCase):

    def test_bad_kind(self):
        with self.assertRaises(DeceptionSecurityError):
            DecoyAsset("x", kind="real-server")

    def test_bad_sensitivity(self):
        with self.assertRaises(DeceptionSecurityError):
            DecoyAsset("x", sensitivity="extreme")

    def test_grid(self):
        grid = DeceptionGrid()
        grid.add(DecoyAsset("hp1", "honeypot", zone="dmz"))
        grid.add(DecoyAsset("tok1", "honeytoken", zone="hr"))
        self.assertEqual(len(grid.assets), 2)


class TestHoneytokens(unittest.TestCase):

    def test_used(self):
        asset = DecoyAsset("tok1", "honeytoken")
        verdict: HoneytokenVerdict = check_honeytoken(
            asset, frozenset({"tok1"}))
        self.assertTrue(verdict.triggered)
        self.assertEqual(verdict.reason, "honeytoken-used")

    def test_unused(self):
        asset = DecoyAsset("tok1", "honeytoken")
        verdict = check_honeytoken(asset, frozenset())
        self.assertFalse(verdict.triggered)
        self.assertEqual(verdict.reason, "honeytoken-unused")

    def test_not_token(self):
        asset = DecoyAsset("hp1", "honeypot")
        verdict = check_honeytoken(asset, frozenset({"hp1"}))
        self.assertFalse(verdict.triggered)
        self.assertEqual(verdict.reason, "not-a-honeytoken")


class TestExposure(unittest.TestCase):

    def test_report(self):
        grid = DeceptionGrid()
        grid.add(DecoyAsset("hp1"))
        grid.record(Interaction(1.0, "hp1", "10.0.0.5"))
        grid.record(Interaction(2.0, "hp1", "10.0.0.6"))
        grid.record(Interaction(3.0, "hp2", "10.0.0.7"))
        grid.add(DecoyAsset("hp2"))
        report: list[DecoyExposure] = exposure_report(grid)
        self.assertEqual(len(report), 2)
        hp1 = next(e for e in report if e.asset == "hp1")
        self.assertEqual(hp1.interaction_count, 2)
        self.assertEqual(hp1.sources, ["10.0.0.5", "10.0.0.6"])


class TestCoverage(unittest.TestCase):

    def test_coverage(self):
        grid = DeceptionGrid()
        grid.add(DecoyAsset("hp1", zone="dmz"))
        coverage: DeceptionCoverage = coverage_report(
            grid, frozenset({"dmz", "hr", "core"}))
        self.assertEqual(coverage.covered_zones, {"dmz"})
        self.assertEqual(coverage.uncovered_zones, {"hr", "core"})
        self.assertEqual(coverage.decoy_count, 1)


class TestEfficacy(unittest.TestCase):

    def test_minimal(self):
        grid = DeceptionGrid()
        grid.add(DecoyAsset("hp1", zone="dmz"))
        efficacy: DeceptionEfficacy = score_deception(
            grid, frozenset({"dmz"}))
        self.assertEqual(efficacy.level, "minimal")

    def test_effective(self):
        grid = DeceptionGrid()
        grid.add(DecoyAsset("hp1", zone="dmz"))
        for i in range(5):
            grid.record(Interaction(float(i), "hp1", f"10.0.0.{i}"))
        efficacy = score_deception(grid, frozenset({"dmz"}))
        self.assertEqual(efficacy.level, "effective")
        self.assertIn("decoy-interactions", efficacy.factors)

    def test_uncovered_penalty(self):
        grid = DeceptionGrid()
        grid.add(DecoyAsset("hp1", zone="dmz"))
        efficacy = score_deception(grid, frozenset({"hr"}))
        self.assertIn("uncovered-zones", efficacy.factors)


if __name__ == "__main__":
    unittest.main()
