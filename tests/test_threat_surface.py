"""Tests for S102 — threat surface management."""

from __future__ import annotations

import unittest

from capri_runtime.threat_surface import (
    Asset,
    AssetInventory,
    AssetExposure,
    ExposureAssessor,
    RemediationAction,
    TSMError,
    ThreatSurfaceManager,
)


class TestAssets(unittest.TestCase):
    def test_invalid_kind(self) -> None:
        with self.assertRaises(TSMError):
            Asset("a1", kind="radio")

    def test_inventory_merge(self) -> None:
        inventory = AssetInventory()
        inventory.add(Asset("a1", "host"))
        other = AssetInventory()
        other.add(Asset("a1", "host"))
        other.add(Asset("a2", "endpoint"))
        added = inventory.merge(other)
        self.assertEqual(added, 1)
        self.assertEqual(inventory.size(), 2)

    def test_by_kind(self) -> None:
        inventory = AssetInventory()
        inventory.add(Asset("a1", "host"))
        inventory.add(Asset("a2", "endpoint"))
        self.assertEqual(len(inventory.by_kind("host")), 1)


class TestExposure(unittest.TestCase):
    def test_score_and_level(self) -> None:
        assessor = ExposureAssessor()
        exposure: AssetExposure = assessor.assess(
            Asset("a1", "host", port=443, vulnerabilities=3))
        self.assertEqual(exposure.score, 55.0)  # 25 (port) + 30 (vulns)
        self.assertEqual(exposure.level, "high")

    def test_minimal_exposure(self) -> None:
        assessor = ExposureAssessor()
        exposure = assessor.assess(Asset("a1", "host"))
        self.assertEqual(exposure.score, 0.0)
        self.assertEqual(exposure.level, "low")

    def test_critical_bonus(self) -> None:
        assessor = ExposureAssessor()
        exposure = assessor.assess(Asset("a1", "host", port=80,
                                         critical=True))
        self.assertEqual(exposure.score, 35.0)  # 25 + 10


class TestSurfaceManager(unittest.TestCase):
    def _manager(self) -> ThreatSurfaceManager:
        manager = ThreatSurfaceManager()
        manager.discover(Asset("web1", "host", port=443,
                               vulnerabilities=2))
        manager.discover(Asset("db1", "host", port=3306,
                               vulnerabilities=1, critical=True))
        manager.discover(Asset("cdn1", "endpoint"))
        return manager

    def test_total_exposure(self) -> None:
        manager = self._manager()
        # web1: 25+30=55; db1: 25+30+10=65; cdn1: 0.
        self.assertEqual(manager.total_exposure(), 120.0)

    def test_top_exposed(self) -> None:
        manager = self._manager()
        top = manager.top_exposed(2)
        self.assertEqual([e.asset.asset_id for e in top],
                         ["db1", "web1"])

    def test_remediation_reduces_surface(self) -> None:
        manager = self._manager()
        before = manager.total_exposure()
        reduction = manager.apply_remediation([
            RemediationAction("db1", "retire", "decommission db",
                              reduction=65.0),
        ])
        self.assertEqual(reduction.before_score, before)
        self.assertEqual(reduction.after_score, 55.0)
        self.assertEqual(manager.surface_delta(), 65.0)

    def test_remediation_unknown_asset(self) -> None:
        manager = self._manager()
        reduction = manager.apply_remediation([
            RemediationAction("ghost", "retire"),
        ])
        self.assertEqual(reduction.after_score, reduction.before_score)


if __name__ == "__main__":
    unittest.main()
