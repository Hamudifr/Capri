"""Tests for capri_runtime.database_migrations (S376)."""

import dataclasses

import pytest

from capri_runtime.database_migrations import (
    ANTI_PATTERNS,
    DDL,
    DML,
    EXPAND_CONTRACT_PHASES,
    MIXED,
    OTHER,
    SAFETY_CHECKS,
    classify_migration,
    classify_operation,
    detect_anti_pattern,
    evaluate_safety,
    format_report,
    plan_expand_contract,
    plan_migration,
)


class TestClassifyOperation:
    def test_ddl(self):
        assert classify_operation("ALTER TABLE users ADD COLUMN avatar_url TEXT") == DDL
        assert classify_operation("CREATE INDEX CONCURRENTLY idx_users_email ON users (email)") == DDL

    def test_dml(self):
        assert classify_operation("UPDATE users SET normalized_email = LOWER(email)") == DML
        assert classify_operation("INSERT INTO logs VALUES (1)") == DML

    def test_other(self):
        assert classify_operation("some comment") == OTHER


class TestClassifyMigration:
    def test_ddl_only(self):
        assert classify_migration(["ALTER TABLE users ADD COLUMN x INT"]) == DDL

    def test_dml_only(self):
        assert classify_migration(["UPDATE users SET x = 1"]) == DML

    def test_mixed(self):
        ops = ["ALTER TABLE t ADD COLUMN x INT", "UPDATE t SET x = 1"]
        assert classify_migration(ops) == MIXED


class TestEvaluateSafety:
    def test_all_pass(self):
        props = {key: True for key, _ in SAFETY_CHECKS}
        findings = evaluate_safety(props)
        assert len(findings) == len(SAFETY_CHECKS)
        assert all(f["status"] == "pass" for f in findings)

    def test_critical_fail(self):
        props = {"has_up_down": False, "separate_backfill": False, "rollback_planned": False}
        statuses = {f["check"]: f["status"] for f in evaluate_safety(props)}
        assert statuses["has_up_down"] == "fail"
        assert statuses["separate_backfill"] == "fail"
        assert statuses["rollback_planned"] == "fail"

    def test_non_critical_warn(self):
        props = {"concurrent_index": False}
        statuses = {f["check"]: f["status"] for f in evaluate_safety(props)}
        assert statuses["concurrent_index"] == "warn"


class TestPlanExpandContract:
    def test_dual_write_full(self):
        assert plan_expand_contract(True) == ["EXPAND", "MIGRATE", "CONTRACT"]

    def test_no_dual_write(self):
        assert plan_expand_contract(False) == ["EXPAND", "CONTRACT"]

    def test_constant(self):
        assert EXPAND_CONTRACT_PHASES == ["EXPAND", "MIGRATE", "CONTRACT"]


class TestDetectAntiPattern:
    def test_manual_sql(self):
        assert detect_anti_pattern("use manual sql in production") == ["manual_sql_in_production"]

    def test_not_null(self):
        assert detect_anti_pattern("ALTER TABLE users ADD COLUMN role TEXT NOT NULL") == ["not_null_without_default"]

    def test_clean(self):
        assert detect_anti_pattern("clean migration") == []


class TestPlanMigration:
    def test_plan(self):
        props = {key: True for key, _ in SAFETY_CHECKS}
        plan = plan_migration(
            ["ALTER TABLE users ADD COLUMN avatar_url TEXT"],
            props,
            description="add avatar column",
        )
        assert plan.kind == DDL
        assert plan.phases == ["EXPAND", "MIGRATE", "CONTRACT"]
        text = format_report(plan)
        assert "Database Migration Plan" in text
        assert "kind: ddl" in text
        assert "EXPAND -> MIGRATE -> CONTRACT" in text

    def test_anti_pattern_in_plan(self):
        props = {key: True for key, _ in SAFETY_CHECKS}
        plan = plan_migration(
            ["ALTER TABLE users ADD COLUMN x INT"], props, description="manual sql in production"
        )
        assert "manual_sql_in_production" in plan.anti_patterns


class TestConstants:
    def test_tables_populated(self):
        assert len(SAFETY_CHECKS) == 7
        assert len(ANTI_PATTERNS) == 6


class TestFrozen:
    def test_plan_frozen(self):
        props = {key: True for key, _ in SAFETY_CHECKS}
        plan = plan_migration(["ALTER TABLE t ADD COLUMN x INT"], props)
        with pytest.raises(dataclasses.FrozenInstanceError):
            plan.kind = "x"
