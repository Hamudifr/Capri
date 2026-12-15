"""Tests for the duckdb patterns core (S818)."""

import pytest


def test_pattern_areas_shape():
    from capri_runtime.duckdb_patterns import PATTERN_AREAS
    assert isinstance(PATTERN_AREAS, dict) and len(PATTERN_AREAS) >= 5


def test_anti_pattern_shape():
    from capri_runtime.duckdb_patterns import ANTI_PATTERNS
    assert isinstance(ANTI_PATTERNS, dict) and len(ANTI_PATTERNS) >= 4


def test_classify_and_select():
    from capri_runtime.duckdb_patterns import classify_pattern_area, select_idiom, PATTERN_AREAS, IDIOMS
    area = classify_pattern_area("a sample concern")
    assert area in PATTERN_AREAS
    assert select_idiom(area) in IDIOMS.values()


def test_detect_anti_pattern_fires():
    from capri_runtime.duckdb_patterns import detect_anti_pattern
    assert detect_anti_pattern("the anti-pattern is absent and guarded") == []


def test_detect_anti_pattern_functional():
    from capri_runtime.duckdb_patterns import detect_anti_pattern
    cases = {
        "connection_leak": ("the app leaves a connection not closed after the query", "the app keeps the connection released after the query"),
        "unparameterized_sql": ("the code builds sql built by concatenating values inline", "the code keeps the sql parameterized with bound parameters"),
        "unbounded_result": ("the query runs a result fetched without a bound", "the query keeps the result bounded to a page"),
        "sql_injection_via_concat": ("the app splices user input concatenated into sql text", "the app binds user input parameterized for the query"),
        "missing_transaction": ("the code runs a multi-statement write not wrapped in a transaction", "the code keeps every write wrapped in a transaction"),
        "unoptimized_join": ("the query uses an unoptimized join across the two tables", "the query keeps the join optimized with a tuned plan"),
    }
    for name, (negative, guarded) in cases.items():
        assert name in detect_anti_pattern(negative), name
        assert name not in detect_anti_pattern(guarded), name


def test_duckdb_connections_decision():
    import capri_runtime.duckdb_patterns as m
    r1 = m.duckdb_connections_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.duckdb_connections_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_duckdb_sql_decision():
    import capri_runtime.duckdb_patterns as m
    r1 = m.duckdb_sql_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.duckdb_sql_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_duckdb_prepared_decision():
    import capri_runtime.duckdb_patterns as m
    r1 = m.duckdb_prepared_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.duckdb_prepared_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_duckdb_results_decision():
    import capri_runtime.duckdb_patterns as m
    r1 = m.duckdb_results_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.duckdb_results_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_duckdb_extensions_decision():
    import capri_runtime.duckdb_patterns as m
    r1 = m.duckdb_extensions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.duckdb_extensions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_duckdb_schema_decision():
    import capri_runtime.duckdb_patterns as m
    r1 = m.duckdb_schema_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.duckdb_schema_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_duckdb_integration_decision():
    import capri_runtime.duckdb_patterns as m
    r1 = m.duckdb_integration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.duckdb_integration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_duckdb_anti_connection_leak_decision():
    import capri_runtime.duckdb_patterns as m
    r1 = m.duckdb_anti_connection_leak_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.duckdb_anti_connection_leak_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_duckdb_anti_unparameterized_sql_decision():
    import capri_runtime.duckdb_patterns as m
    r1 = m.duckdb_anti_unparameterized_sql_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.duckdb_anti_unparameterized_sql_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_duckdb_anti_unbounded_result_decision():
    import capri_runtime.duckdb_patterns as m
    r1 = m.duckdb_anti_unbounded_result_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.duckdb_anti_unbounded_result_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_duckdb_anti_sql_injection_via_concat_decision():
    import capri_runtime.duckdb_patterns as m
    r1 = m.duckdb_anti_sql_injection_via_concat_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.duckdb_anti_sql_injection_via_concat_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_duckdb_anti_missing_transaction_decision():
    import capri_runtime.duckdb_patterns as m
    r1 = m.duckdb_anti_missing_transaction_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.duckdb_anti_missing_transaction_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_duckdb_anti_unoptimized_join_decision():
    import capri_runtime.duckdb_patterns as m
    r1 = m.duckdb_anti_unoptimized_join_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.duckdb_anti_unoptimized_join_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_and_format():
    from capri_runtime.duckdb_patterns import plan_analytics, format_plan, PATTERN_AREAS
    plan = plan_analytics("an analytics concern", connection="memory", sql="select", prepared="reused", result="fetchall", extension="required", schema="versioned", integration="arrow")
    assert plan.area in PATTERN_AREAS
    assert isinstance(format_plan(plan), str) and "duckdb Analytics Plan" in format_plan(plan)
