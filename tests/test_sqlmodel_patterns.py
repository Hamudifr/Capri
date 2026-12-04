"""Tests for the sqlmodel patterns core (S819)."""

import pytest


def test_pattern_areas_shape():
    from capri_runtime.sqlmodel_patterns import PATTERN_AREAS
    assert isinstance(PATTERN_AREAS, dict) and len(PATTERN_AREAS) >= 5


def test_anti_pattern_shape():
    from capri_runtime.sqlmodel_patterns import ANTI_PATTERNS
    assert isinstance(ANTI_PATTERNS, dict) and len(ANTI_PATTERNS) >= 4


def test_classify_and_select():
    from capri_runtime.sqlmodel_patterns import classify_pattern_area, select_idiom, PATTERN_AREAS, IDIOMS
    area = classify_pattern_area("a sample concern")
    assert area in PATTERN_AREAS
    assert select_idiom(area) in IDIOMS.values()


def test_detect_anti_pattern_fires():
    from capri_runtime.sqlmodel_patterns import detect_anti_pattern
    assert detect_anti_pattern("the anti-pattern is absent and guarded") == []


def test_detect_anti_pattern_functional():
    from capri_runtime.sqlmodel_patterns import detect_anti_pattern
    cases = {
        "missing_pk": ("the schema has a model defined without a primary key for the table", "the schema keeps a model with a primary key on the table"),
        "unvalidated_field": ("the model exposes a field without validation on insert", "the model ensures a field with validation on insert"),
        "relationship_without_fk": ("the model defines a relationship without a foreign key to the parent", "the model defines a relationship with a foreign key to the parent"),
        "session_scope_leak": ("the code uses a session used beyond its intended scope across requests", "the code keeps the session scoped to its operation per request"),
        "unbounded_query": ("the code runs a query executed without a bound on the table", "the code keeps the query bounded to a page on the table"),
        "redundant_validator": ("the model defines a redundant validator on the field", "the model adds a non-redundant validator on the field"),
    }
    for name, (negative, guarded) in cases.items():
        assert name in detect_anti_pattern(negative), name
        assert name not in detect_anti_pattern(guarded), name


def test_sqlmodel_models_decision():
    import capri_runtime.sqlmodel_patterns as m
    r1 = m.sqlmodel_models_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.sqlmodel_models_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_sqlmodel_fields_decision():
    import capri_runtime.sqlmodel_patterns as m
    r1 = m.sqlmodel_fields_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.sqlmodel_fields_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_sqlmodel_relationships_decision():
    import capri_runtime.sqlmodel_patterns as m
    r1 = m.sqlmodel_relationships_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.sqlmodel_relationships_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_sqlmodel_sessions_decision():
    import capri_runtime.sqlmodel_patterns as m
    r1 = m.sqlmodel_sessions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.sqlmodel_sessions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_sqlmodel_queries_decision():
    import capri_runtime.sqlmodel_patterns as m
    r1 = m.sqlmodel_queries_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.sqlmodel_queries_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_sqlmodel_validation_decision():
    import capri_runtime.sqlmodel_patterns as m
    r1 = m.sqlmodel_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.sqlmodel_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_sqlmodel_engine_decision():
    import capri_runtime.sqlmodel_patterns as m
    r1 = m.sqlmodel_engine_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.sqlmodel_engine_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_sqlmodel_anti_missing_pk_decision():
    import capri_runtime.sqlmodel_patterns as m
    r1 = m.sqlmodel_anti_missing_pk_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.sqlmodel_anti_missing_pk_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_sqlmodel_anti_unvalidated_field_decision():
    import capri_runtime.sqlmodel_patterns as m
    r1 = m.sqlmodel_anti_unvalidated_field_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.sqlmodel_anti_unvalidated_field_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_sqlmodel_anti_relationship_without_fk_decision():
    import capri_runtime.sqlmodel_patterns as m
    r1 = m.sqlmodel_anti_relationship_without_fk_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.sqlmodel_anti_relationship_without_fk_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_sqlmodel_anti_session_scope_leak_decision():
    import capri_runtime.sqlmodel_patterns as m
    r1 = m.sqlmodel_anti_session_scope_leak_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.sqlmodel_anti_session_scope_leak_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_sqlmodel_anti_unbounded_query_decision():
    import capri_runtime.sqlmodel_patterns as m
    r1 = m.sqlmodel_anti_unbounded_query_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.sqlmodel_anti_unbounded_query_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_sqlmodel_anti_redundant_validator_decision():
    import capri_runtime.sqlmodel_patterns as m
    r1 = m.sqlmodel_anti_redundant_validator_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.sqlmodel_anti_redundant_validator_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_and_format():
    from capri_runtime.sqlmodel_patterns import plan_orm, format_plan, PATTERN_AREAS
    plan = plan_orm("an orm concern", model="table", field="nullable", relation="many_to_one", session="scoped", query="select", validation="field", engine="sqlite")
    assert plan.area in PATTERN_AREAS
    assert isinstance(format_plan(plan), str) and "sqlmodel ORM Plan" in format_plan(plan)
