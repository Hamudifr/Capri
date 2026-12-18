"""Tests for S71 — compliance frameworks."""

from __future__ import annotations

import unittest

from capri_runtime.compliance import (
    ComplianceError,
    Control,
    ControlCatalog,
    FrameworkMap,
    FRAMEWORKS,
    analyze_gaps,
    coverage_by_family,
)


def _catalog() -> ControlCatalog:
    catalog = ControlCatalog()
    catalog.add(Control("AC-1", "AC", "access control policy", "implemented"))
    catalog.add(Control("AC-2", "AC", "account management", "implemented"))
    catalog.add(Control("AU-2", "AU", "audit logging", "partial"))
    catalog.add(Control("AU-3", "AU", "audit review", "missing"))
    catalog.add(Control("SC-1", "SC", "communications protection", "implemented"))
    return catalog


class TestControlCatalog(unittest.TestCase):
    def test_coverage_ratio(self) -> None:
        catalog = _catalog()
        # 3 implemented (1.0) + 1 partial (0.5) + 1 missing (0) = 3.5 / 5
        self.assertAlmostEqual(catalog.coverage_ratio(), 0.7)

    def test_gaps(self) -> None:
        catalog = _catalog()
        gap_ids = {c.control_id for c in catalog.gaps()}
        self.assertEqual(gap_ids, {"AU-2", "AU-3"})

    def test_implemented(self) -> None:
        catalog = _catalog()
        self.assertEqual(len(catalog.implemented()), 3)

    def test_invalid_status(self) -> None:
        with self.assertRaises(ComplianceError):
            Control("X-1", "X", "desc", "bogus")


class TestFrameworkMap(unittest.TestCase):
    def test_mapping(self) -> None:
        map_ = FrameworkMap()
        map_.add_mapping("AC-1", "ISO-27001", "A.9.1")
        self.assertEqual(map_.map("AC-1", "ISO-27001"), "A.9.1")

    def test_unmapped(self) -> None:
        map_ = FrameworkMap()
        self.assertIsNone(map_.map("AC-1", "ISO-27001"))

    def test_frameworks_defined(self) -> None:
        self.assertIn("NIST-800-53", FRAMEWORKS)
        self.assertIn("ISO-27001", FRAMEWORKS)
        self.assertIn("SOC2", FRAMEWORKS)


class TestGapAnalysis(unittest.TestCase):
    def test_report(self) -> None:
        catalog = _catalog()
        report = analyze_gaps(catalog, "NIST-800-53")
        self.assertEqual(report.gap_ids(), ["AU-2", "AU-3"])
        self.assertEqual(report.status(), "partial")

    def test_prioritized_gaps(self) -> None:
        catalog = _catalog()
        report = analyze_gaps(catalog, "NIST-800-53")
        ordered = [c.status for c in report.prioritized_gaps()]
        self.assertEqual(ordered[0], "missing")  # missing first

    def test_compliant(self) -> None:
        catalog = ControlCatalog()
        catalog.add(Control("AC-1", "AC", "policy", "implemented"))
        catalog.add(Control("AC-2", "AC", "accounts", "implemented"))
        report = analyze_gaps(catalog, "NIST-800-53")
        self.assertEqual(report.status(), "compliant")

    def test_unknown_framework(self) -> None:
        with self.assertRaises(ComplianceError):
            analyze_gaps(_catalog(), "NOPE")


class TestFamilyCoverage(unittest.TestCase):
    def test_family_ratios(self) -> None:
        catalog = _catalog()
        families = coverage_by_family(catalog)
        self.assertAlmostEqual(families["AC"], 1.0)
        self.assertAlmostEqual(families["AU"], 0.25)


if __name__ == "__main__":
    unittest.main()
