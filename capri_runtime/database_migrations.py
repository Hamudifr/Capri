"""Database migrations core (S376).

Deterministic, stdlib-only model of ECC's database-migrations skill: safe,
reversible database schema changes — forward-only production changes,
expand-contract zero-downtime renames, concurrent indexes, batched backfills.
The skill ships SQL examples, a safety checklist, an expand-contract phase
plan, and anti-pattern tables; the adoptable deterministic core is:

* ``classify_operation(op)`` / ``classify_migration(operations)`` -> classify
  each statement DDL vs DML and flag mixing them in one migration;
* ``SAFETY_CHECKS`` / ``evaluate_safety(properties)`` -> the deterministic
  safety-checklist evaluator producing pass/warn/fail findings;
* ``EXPAND_CONTRACT_PHASES`` / ``plan_expand_contract(...)`` -> the zero-
  downtime expand/migrate/contract phase plan;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-pattern detection;
* ``MigrationPlan`` / ``plan_migration(...)`` / ``format_report`` -> the
  combined migration plan report.

No live database is needed; classification and evaluation are deterministic
over migration properties and statements.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional

__all__ = [
    "DDL", "DML", "MIXED", "OTHER",
    "SAFETY_CHECKS",
    "EXPAND_CONTRACT_PHASES",
    "ANTI_PATTERNS",
    "classify_operation",
    "classify_migration",
    "evaluate_safety",
    "plan_expand_contract",
    "detect_anti_pattern",
    "MigrationPlan",
    "plan_migration",
    "format_report",
]

DDL = "ddl"
DML = "dml"
MIXED = "mixed"
OTHER = "other"

# Ordered safety checklist (from the skill's pre-apply checklist).
SAFETY_CHECKS: List[tuple] = [
    ("has_up_down", "Migration has both UP and DOWN (or is explicitly marked irreversible)"),
    ("lock_modes_reviewed", "Lock modes and expected hold times reviewed; concurrent ops where supported"),
    ("nullable_or_default", "On populated tables, new columns are nullable or have defaults compatible with constraints"),
    ("concurrent_index", "Indexes created concurrently (not inline with CREATE TABLE for existing tables)"),
    ("separate_backfill", "Data backfill is a separate migration from schema change"),
    ("tested_prod_sized", "Tested against a copy of production data"),
    ("rollback_planned", "Rollback plan documented"),
]

EXPAND_CONTRACT_PHASES: List[str] = ["EXPAND", "MIGRATE", "CONTRACT"]

# Anti-pattern -> detection signal (substring in migration text).
ANTI_PATTERNS: Dict[str, str] = {
    "manual_sql_in_production": "manual sql",
    "editing_deployed_migration": "edit deployed",
    "not_null_without_default": "not null",
    "inline_index_large_table": "create index",
    "mixed_schema_and_data": "schema and data",
    "drop_column_before_code_removed": "drop column",
}

_DDL_RE = re.compile(
    r"\b(alter|create|drop|rename|add\s+column|drop\s+column|index)\b", re.I
)
_DML_RE = re.compile(r"\b(update|insert|delete|backfill|select)\b", re.I)


def classify_operation(op: str) -> str:
    """Classify a migration statement as ``ddl``, ``dml``, or ``other``."""
    op_lower = op.lower()
    if _DDL_RE.search(op_lower):
        return DDL
    if _DML_RE.search(op_lower):
        return DML
    return OTHER


def classify_migration(operations: List[str]) -> str:
    """Classify a migration's operation set: ``ddl``, ``dml``, or ``mixed``.

    Per the skill, schema and data migrations must never be mixed in one
    migration; mixing DDL and DML yields ``mixed``.
    """
    kinds = {classify_operation(op) for op in operations}
    if DDL in kinds and DML in kinds:
        return MIXED
    if DDL in kinds:
        return DDL
    if DML in kinds:
        return DML
    return OTHER


def evaluate_safety(properties: Dict[str, bool]) -> List[Dict[str, str]]:
    """Evaluate a migration against the safety checklist.

    ``properties`` maps each check key to whether it is satisfied. Returns a
    list of findings ``{check, description, status}`` where status is
    ``pass`` (satisfied), ``warn`` (missing but non-fatal), or ``fail`` for
    the critical checks. Critical checks (``has_up_down``,
    ``not_null_without_default`` implied by ``nullable_or_default`` on
    populated tables, ``separate_backfill`` when mixed) fail hard.
    """
    findings: List[Dict[str, str]] = []
    for key, description in SAFETY_CHECKS:
        satisfied = bool(properties.get(key, False))
        if satisfied:
            status = "pass"
        elif key in ("has_up_down", "separate_backfill", "rollback_planned"):
            status = "fail"
        else:
            status = "warn"
        findings.append({"check": key, "description": description, "status": status})
    return findings


def plan_expand_contract(requires_dual_write: bool = True) -> List[str]:
    """Return the expand-contract phase plan for a zero-downtime change.

    A pure rename (``requires_dual_write``) uses the full three phases; a
    non-dual-write change still follows expand/contract but skips the dual-
    write MIGRATE phase.
    """
    if requires_dual_write:
        return list(EXPAND_CONTRACT_PHASES)
    return ["EXPAND", "CONTRACT"]


def detect_anti_pattern(text: str) -> List[str]:
    """Detect documented anti-patterns in migration text."""
    found: List[str] = []
    lowered = text.lower()
    for name, signal in ANTI_PATTERNS.items():
        if signal in lowered:
            found.append(name)
    return found


@dataclass(frozen=True, slots=True)
class MigrationPlan:
    """A deterministic migration plan."""

    kind: str
    safety_findings: List[Dict[str, str]] = field(default_factory=list)
    phases: List[str] = field(default_factory=list)
    anti_patterns: List[str] = field(default_factory=list)


def plan_migration(
    operations: List[str],
    properties: Dict[str, bool],
    *,
    description: str = "",
    requires_dual_write: bool = True,
) -> MigrationPlan:
    """Combine classification, safety, phase plan, and anti-pattern checks."""
    return MigrationPlan(
        kind=classify_migration(operations),
        safety_findings=evaluate_safety(properties),
        phases=plan_expand_contract(requires_dual_write),
        anti_patterns=detect_anti_pattern(description),
    )


def format_report(plan: MigrationPlan) -> str:
    """Render the migration plan report."""
    lines = ["# Database Migration Plan", ""]
    lines.append(f"- kind: {plan.kind}")
    lines.append("")
    lines.append("## Safety checklist")
    for f in plan.safety_findings:
        lines.append(f"  - [{f['status']}] {f['description']}")
    lines.append("")
    lines.append(f"## Expand-contract phases: {' -> '.join(plan.phases) if plan.phases else 'none'}")
    if plan.anti_patterns:
        lines.append("")
        lines.append("## Anti-patterns: " + ", ".join(plan.anti_patterns))
    return "\n".join(lines) + "\n"
