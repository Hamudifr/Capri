"""Tests for the sqlalchemy patterns core (S817)."""

import pytest


def test_pattern_areas_shape():
    from capri_runtime.sqlalchemy_patterns import PATTERN_AREAS
    assert isinstance(PATTERN_AREAS, dict) and len(PATTERN_AREAS) >= 5


def test_anti_pattern_shape():
    from capri_runtime.sqlalchemy_patterns import ANTI_PATTERNS
    assert isinstance(ANTI_PATTERNS, dict) and len(ANTI_PATTERNS) >= 4


def test_classify_and_select():
    from capri_runtime.sqlalchemy_patterns import classify_pattern_area, select_idiom, PATTERN_AREAS, IDIOMS
    area = classify_pattern_area("a sample concern")
    assert area in PATTERN_AREAS
    assert select_idiom(area) in IDIOMS.values()


def test_detect_anti_pattern_fires():
    from capri_runtime.sqlalchemy_patterns import detect_anti_pattern
    assert detect_anti_pattern("the anti-pattern is absent and guarded") == []


def test_detect_anti_pattern_functional():
    from capri_runtime.sqlalchemy_patterns import detect_anti_pattern
    cases = {
        "session_scope_leak": ("the code leaves a session not scoped and leaks across requests", "the code keeps the session scoped to a unit of work"),
        "n_plus_one_loading": ("the list view triggers an n+1 loading pattern per row", "the list view keeps eager loading applied to relations"),
        "raw_sql_in_orm": ("the module writes raw sql in orm code", "the module uses an orm query used for the select"),
        "unmanaged_transaction": ("the code runs a transaction not committed and loses writes", "the code ensures the transaction committed on success"),
        "unbounded_query": ("the code runs a query without a limit and fetches everything", "the code keeps the query limited to a page"),
        "orphaned_relation": ("the model defines a relation without a foreign key", "the model defines a relation with a foreign key set"),
    }
    for name, (negative, guarded) in cases.items():
        assert name in detect_anti_pattern(negative), name
        assert name not in detect_anti_pattern(guarded), name


def test_sqlalchemy_declarative_models_decision():
    import capri_runtime.sqlalchemy_patterns as m
    r1 = m.sqlalchemy_declarative_models_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.sqlalchemy_declarative_models_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_sqlalchemy_session_decision():
    import capri_runtime.sqlalchemy_patterns as m
    r1 = m.sqlalchemy_session_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.sqlalchemy_session_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_sqlalchemy_queries_decision():
    import capri_runtime.sqlalchemy_patterns as m
    r1 = m.sqlalchemy_queries_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.sqlalchemy_queries_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_sqlalchemy_core_sql_decision():
    import capri_runtime.sqlalchemy_patterns as m
    r1 = m.sqlalchemy_core_sql_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.sqlalchemy_core_sql_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_sqlalchemy_schema_decision():
    import capri_runtime.sqlalchemy_patterns as m
    r1 = m.sqlalchemy_schema_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.sqlalchemy_schema_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_sqlalchemy_eager_loading_decision():
    import capri_runtime.sqlalchemy_patterns as m
    r1 = m.sqlalchemy_eager_loading_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.sqlalchemy_eager_loading_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_sqlalchemy_migrations_decision():
    import capri_runtime.sqlalchemy_patterns as m
    r1 = m.sqlalchemy_migrations_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.sqlalchemy_migrations_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_sqlalchemy_anti_session_scope_leak_decision():
    import capri_runtime.sqlalchemy_patterns as m
    r1 = m.sqlalchemy_anti_session_scope_leak_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.sqlalchemy_anti_session_scope_leak_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_sqlalchemy_anti_n_plus_one_loading_decision():
    import capri_runtime.sqlalchemy_patterns as m
    r1 = m.sqlalchemy_anti_n_plus_one_loading_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.sqlalchemy_anti_n_plus_one_loading_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_sqlalchemy_anti_raw_sql_in_orm_decision():
    import capri_runtime.sqlalchemy_patterns as m
    r1 = m.sqlalchemy_anti_raw_sql_in_orm_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.sqlalchemy_anti_raw_sql_in_orm_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_sqlalchemy_anti_unmanaged_transaction_decision():
    import capri_runtime.sqlalchemy_patterns as m
    r1 = m.sqlalchemy_anti_unmanaged_transaction_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.sqlalchemy_anti_unmanaged_transaction_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_sqlalchemy_anti_unbounded_query_decision():
    import capri_runtime.sqlalchemy_patterns as m
    r1 = m.sqlalchemy_anti_unbounded_query_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.sqlalchemy_anti_unbounded_query_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_sqlalchemy_anti_orphaned_relation_decision():
    import capri_runtime.sqlalchemy_patterns as m
    r1 = m.sqlalchemy_anti_orphaned_relation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.sqlalchemy_anti_orphaned_relation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_and_format():
    from capri_runtime.sqlalchemy_patterns import plan_persistence, format_plan, PATTERN_AREAS
    plan = plan_persistence("a persistence layer", model="entity", session="scoped", query="select", core="engine", schema="table", loading="selectin", migration="autogenerate")
    assert plan.area in PATTERN_AREAS
    assert isinstance(format_plan(plan), str) and "SQLAlchemy Persistence Plan" in format_plan(plan)
