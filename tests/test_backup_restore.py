"""Tests for the backup/restore acceptance validator (Notion skill S06)."""
from __future__ import annotations

import unittest

from capri_runtime.backup_restore import (
    BackupPlan,
    BackupRestoreError,
    RestoreCheck,
    RestoreResult,
    validate_restore,
)


def _plan(**overrides):
    base = dict(
        plan_id="plan-1",
        sources=("db-main", "config"),
        targets=("backup-bucket",),
        retention_days=30,
        rpo_seconds=3600,
        exclusions=("cache",),
    )
    base.update(overrides)
    return BackupPlan(**base)


class PlanValidationTests(unittest.TestCase):
    def test_valid_plan(self) -> None:
        plan = _plan()
        self.assertEqual(plan.sources, ("db-main", "config"))

    def test_missing_sources_rejected(self) -> None:
        with self.assertRaises(BackupRestoreError):
            _plan(sources=())

    def test_missing_targets_rejected(self) -> None:
        with self.assertRaises(BackupRestoreError):
            _plan(targets=())

    def test_bad_retention_rejected(self) -> None:
        with self.assertRaises(BackupRestoreError):
            _plan(retention_days=-1)

    def test_bad_rpo_rejected(self) -> None:
        with self.assertRaises(BackupRestoreError):
            _plan(rpo_seconds=0)

    def test_bad_exclusion_rejected(self) -> None:
        with self.assertRaises(BackupRestoreError):
            _plan(exclusions=("bad\ud800",))


class RestoreAcceptanceTests(unittest.TestCase):
    def test_full_acceptance(self) -> None:
        plan = _plan()
        restore = RestoreResult(
            restored_sources=("db-main", "config"),
            recovery_point_seconds=600,
            isolated=True,
        )
        acceptance = validate_restore(plan, restore)
        self.assertTrue(acceptance.passed)
        self.assertEqual(len(acceptance.checks), 4)

    def test_incomplete_restore_fails(self) -> None:
        plan = _plan()
        restore = RestoreResult(
            restored_sources=("db-main",),  # config missing
            recovery_point_seconds=600,
            isolated=True,
        )
        acceptance = validate_restore(plan, restore)
        self.assertFalse(acceptance.passed)
        self.assertFalse(next(c for c in acceptance.checks if c.name == "completeness").passed)

    def test_rpo_breach_fails(self) -> None:
        plan = _plan(rpo_seconds=3600)
        restore = RestoreResult(
            restored_sources=("db-main", "config"),
            recovery_point_seconds=9000,  # exceeds RPO
            isolated=True,
        )
        acceptance = validate_restore(plan, restore)
        self.assertFalse(acceptance.passed)
        self.assertFalse(next(c for c in acceptance.checks if c.name == "recovery-point").passed)

    def test_excluded_item_restored_fails(self) -> None:
        plan = _plan()
        restore = RestoreResult(
            restored_sources=("db-main", "config", "cache"),  # cache excluded
            recovery_point_seconds=600,
            isolated=True,
        )
        acceptance = validate_restore(plan, restore)
        self.assertFalse(acceptance.passed)
        self.assertFalse(next(c for c in acceptance.checks if c.name == "exclusions").passed)

    def test_non_isolated_restore_fails(self) -> None:
        plan = _plan()
        restore = RestoreResult(
            restored_sources=("db-main", "config"),
            recovery_point_seconds=600,
            isolated=False,
        )
        acceptance = validate_restore(plan, restore)
        self.assertFalse(acceptance.passed)
        self.assertFalse(next(c for c in acceptance.checks if c.name == "isolation").passed)

    def test_exclusion_skips_source_from_completeness(self) -> None:
        # An excluded source need not be restored for completeness.
        plan = _plan(sources=("db-main", "cache"), exclusions=("cache",))
        restore = RestoreResult(
            restored_sources=("db-main",),
            recovery_point_seconds=600,
            isolated=True,
        )
        acceptance = validate_restore(plan, restore)
        self.assertTrue(acceptance.passed)

    def test_wrong_types_rejected(self) -> None:
        plan = _plan()
        with self.assertRaises(BackupRestoreError):
            validate_restore("not-a-plan", RestoreResult(("db-main",), 600, True))  # type: ignore[arg-type]
        with self.assertRaises(BackupRestoreError):
            validate_restore(plan, "not-a-restore")  # type: ignore[arg-type]

    def test_restore_result_validation(self) -> None:
        with self.assertRaises(BackupRestoreError):
            RestoreResult(("db-main",), -1, True)
        with self.assertRaises(BackupRestoreError):
            RestoreResult(("db-main",), 600, "yes")  # type: ignore[arg-type]

    def test_check_name_validated(self) -> None:
        with self.assertRaises(BackupRestoreError):
            RestoreCheck("", True)

    def test_acceptance_id(self) -> None:
        plan = _plan()
        restore = RestoreResult(("db-main", "config"), 600, True)
        acceptance = validate_restore(plan, restore)
        self.assertEqual(acceptance.plan_id, "plan-1")


if __name__ == "__main__":
    unittest.main()
