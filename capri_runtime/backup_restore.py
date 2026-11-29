"""Backup strategy and isolated-restore acceptance (Notion skill S06).

Skill S06 ("Backup strategy and isolated restore acceptance", Reliability,
source-backed) prescribes validating a backup plan and confirming that an
isolated restore meets explicit recovery targets and exclusions — tested in
an isolated environment, never against production data.

This module turns that into a **declared-plan validator**: given a declared
backup configuration (sources, targets, retention, recovery-point objective,
and exclusions) and a declared restore result, it checks the plan is
coherent and the restore actually meets the declared recovery targets,
without touching any real data. It is a static, offline acceptance checker.

Checks:

* **Plan coherence** — at least one source and target; retention and RPO are
  positive; exclusions are well-formed.
* **Restore completeness** — the restored set covers every in-scope source
  (no source dropped).
* **Recovery-point acceptance** — the restore's recovery point is within the
  declared RPO of the backup time.
* **Exclusion enforcement** — no excluded item appears in the restored set.
* **Isolation** — the restore must be marked isolated (not a live/overwrite
  restore).

Deterministic, offline, stdlib-only. It validates a declaration; it does not
perform backups or restores.
"""
from __future__ import annotations

from dataclasses import dataclass

from capri_core.validation import contains_surrogate


class BackupRestoreError(ValueError):
    """Backup/restore input violates the bounded contract."""


def _text(value: object, field_name: str, maximum: int, *, empty: bool = False) -> str:
    if type(value) is not str or len(value) > maximum or (
        not empty and not value.strip()
    ):
        raise BackupRestoreError(f"{field_name} is invalid")
    if contains_surrogate(value):
        raise BackupRestoreError(f"{field_name} contains invalid Unicode")
    return value


@dataclass(frozen=True, slots=True)
class RestoreCheck:
    """One acceptance check result."""

    name: str
    passed: bool
    detail: str = ""

    def __post_init__(self) -> None:
        _text(self.name, "name", 64)
        if type(self.passed) is not bool:
            raise BackupRestoreError("passed must be a boolean")
        _text(self.detail, "detail", 2000, empty=True)


@dataclass(frozen=True, slots=True)
class BackupPlan:
    """A declared backup plan."""

    plan_id: str
    sources: tuple[str, ...]
    targets: tuple[str, ...]
    retention_days: int
    rpo_seconds: int
    exclusions: tuple[str, ...]

    def __post_init__(self) -> None:
        _text(self.plan_id, "plan_id", 128)
        if type(self.sources) is not tuple or not self.sources:
            raise BackupRestoreError("sources must be a non-empty tuple")
        if type(self.targets) is not tuple or not self.targets:
            raise BackupRestoreError("targets must be a non-empty tuple")
        if type(self.retention_days) is not int or self.retention_days < 0:
            raise BackupRestoreError("retention_days must be a non-negative integer")
        if type(self.rpo_seconds) is not int or self.rpo_seconds <= 0:
            raise BackupRestoreError("rpo_seconds must be a positive integer")
        if type(self.exclusions) is not tuple:
            raise BackupRestoreError("exclusions must be a tuple")
        for s in self.sources:
            _text(s, "source", 256)
        for t in self.targets:
            _text(t, "target", 256)
        for e in self.exclusions:
            _text(e, "exclusion", 256)


@dataclass(frozen=True, slots=True)
class RestoreResult:
    """A declared restore outcome to be validated against the plan."""

    restored_sources: tuple[str, ...]
    recovery_point_seconds: int
    isolated: bool

    def __post_init__(self) -> None:
        if type(self.restored_sources) is not tuple:
            raise BackupRestoreError("restored_sources must be a tuple")
        for s in self.restored_sources:
            _text(s, "restored_source", 256)
        if type(self.recovery_point_seconds) is not int or self.recovery_point_seconds < 0:
            raise BackupRestoreError("recovery_point_seconds must be a non-negative integer")
        if type(self.isolated) is not bool:
            raise BackupRestoreError("isolated must be a boolean")


@dataclass(frozen=True, slots=True)
class BackupAcceptance:
    """The outcome of validating a restore against a backup plan."""

    plan_id: str
    checks: tuple[RestoreCheck, ...]
    passed: bool

    def __post_init__(self) -> None:
        _text(self.plan_id, "plan_id", 128)
        if type(self.checks) is not tuple:
            raise BackupRestoreError("checks must be a tuple")
        if any(type(c) is not RestoreCheck for c in self.checks):
            raise BackupRestoreError("checks contain an invalid entry")
        if type(self.passed) is not bool:
            raise BackupRestoreError("passed must be a boolean")


def validate_restore(plan: BackupPlan, restore: RestoreResult) -> BackupAcceptance:
    """Validate a declared restore against a declared backup plan.

    Returns a :class:`BackupAcceptance` with per-check results. ``passed`` is
    True only if every check passes.
    """
    if type(plan) is not BackupPlan:
        raise BackupRestoreError("plan must be a BackupPlan")
    if type(restore) is not RestoreResult:
        raise BackupRestoreError("restore must be a RestoreResult")

    checks: list[RestoreCheck] = []

    # 1. Restore completeness: every in-scope source is restored.
    in_scope = tuple(s for s in plan.sources if s not in plan.exclusions)
    restored = set(restore.restored_sources)
    missing = [s for s in in_scope if s not in restored]
    checks.append(RestoreCheck(
        "completeness",
        not missing,
        "all in-scope sources restored" if not missing
        else f"missing sources: {', '.join(missing)}",
    ))

    # 2. Recovery-point acceptance: within RPO of the backup time (0).
    rpo_ok = restore.recovery_point_seconds <= plan.rpo_seconds
    checks.append(RestoreCheck(
        "recovery-point",
        rpo_ok,
        f"recovery point {restore.recovery_point_seconds}s within RPO "
        f"{plan.rpo_seconds}s" if rpo_ok
        else f"recovery point {restore.recovery_point_seconds}s exceeds RPO "
             f"{plan.rpo_seconds}s",
    ))

    # 3. Exclusion enforcement: no excluded item appears in the restore.
    excluded_present = [e for e in plan.exclusions if e in restored]
    checks.append(RestoreCheck(
        "exclusions",
        not excluded_present,
        "no excluded items restored" if not excluded_present
        else f"excluded items restored: {', '.join(excluded_present)}",
    ))

    # 4. Isolation: the restore must be isolated (not a live/overwrite restore).
    checks.append(RestoreCheck(
        "isolation",
        restore.isolated,
        "restore is isolated" if restore.isolated
        else "restore is NOT isolated (live/overwrite restore rejected)",
    ))

    passed = all(c.passed for c in checks)
    return BackupAcceptance(plan.plan_id, tuple(checks), passed)
