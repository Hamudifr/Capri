"""Tests for the pydantic patterns core (S817)."""

import pytest


def test_pattern_areas_shape():
    from capri_runtime.pydantic_patterns import PATTERN_AREAS
    assert isinstance(PATTERN_AREAS, dict) and len(PATTERN_AREAS) >= 5


def test_anti_pattern_shape():
    from capri_runtime.pydantic_patterns import ANTI_PATTERNS
    assert isinstance(ANTI_PATTERNS, dict) and len(ANTI_PATTERNS) >= 4


def test_classify_and_select():
    from capri_runtime.pydantic_patterns import classify_pattern_area, select_idiom, PATTERN_AREAS, IDIOMS
    area = classify_pattern_area("a sample concern")
    assert area in PATTERN_AREAS
    assert select_idiom(area) in IDIOMS.values()


def test_detect_anti_pattern_fires():
    from capri_runtime.pydantic_patterns import detect_anti_pattern
    assert detect_anti_pattern("the anti-pattern is absent and guarded") == []


def test_detect_anti_pattern_functional():
    from capri_runtime.pydantic_patterns import detect_anti_pattern
    cases = {
        "model_without_validator": ("the model declares a model field without validation", "the model declares a field validated by a validator"),
        "mutable_default": ("the model uses a mutable default on a field", "the model uses a default_factory used for the field"),
        "unvalidated_input": ("the endpoint accepts input accepted without validation", "the endpoint ensures input validated on entry"),
        "loose_strict_mode": ("the model leaves strict mode off for numeric fields", "the model keeps strict mode on for numeric fields"),
        "schema_without_description": ("the schema declares a schema field without a description", "the schema declares a field with a description present"),
        "redundant_validator": ("the model adds a validator duplicates the type check", "the model adds a validator that adds behavior beyond the type"),
    }
    for name, (negative, guarded) in cases.items():
        assert name in detect_anti_pattern(negative), name
        assert name not in detect_anti_pattern(guarded), name


def test_pydantic_models_decision():
    import capri_runtime.pydantic_patterns as m
    r1 = m.pydantic_models_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pydantic_models_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pydantic_validation_decision():
    import capri_runtime.pydantic_patterns as m
    r1 = m.pydantic_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pydantic_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pydantic_serialization_decision():
    import capri_runtime.pydantic_patterns as m
    r1 = m.pydantic_serialization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pydantic_serialization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pydantic_schema_decision():
    import capri_runtime.pydantic_patterns as m
    r1 = m.pydantic_schema_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pydantic_schema_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pydantic_config_decision():
    import capri_runtime.pydantic_patterns as m
    r1 = m.pydantic_config_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pydantic_config_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pydantic_types_decision():
    import capri_runtime.pydantic_patterns as m
    r1 = m.pydantic_types_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pydantic_types_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pydantic_settings_decision():
    import capri_runtime.pydantic_patterns as m
    r1 = m.pydantic_settings_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pydantic_settings_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pydantic_anti_model_without_validator_decision():
    import capri_runtime.pydantic_patterns as m
    r1 = m.pydantic_anti_model_without_validator_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pydantic_anti_model_without_validator_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pydantic_anti_mutable_default_decision():
    import capri_runtime.pydantic_patterns as m
    r1 = m.pydantic_anti_mutable_default_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pydantic_anti_mutable_default_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pydantic_anti_unvalidated_input_decision():
    import capri_runtime.pydantic_patterns as m
    r1 = m.pydantic_anti_unvalidated_input_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pydantic_anti_unvalidated_input_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pydantic_anti_loose_strict_mode_decision():
    import capri_runtime.pydantic_patterns as m
    r1 = m.pydantic_anti_loose_strict_mode_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pydantic_anti_loose_strict_mode_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pydantic_anti_schema_without_description_decision():
    import capri_runtime.pydantic_patterns as m
    r1 = m.pydantic_anti_schema_without_description_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pydantic_anti_schema_without_description_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pydantic_anti_redundant_validator_decision():
    import capri_runtime.pydantic_patterns as m
    r1 = m.pydantic_anti_redundant_validator_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pydantic_anti_redundant_validator_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_and_format():
    from capri_runtime.pydantic_patterns import plan_validation, format_plan, PATTERN_AREAS
    plan = plan_validation("a validation concern", model="domain", validator="field", serializer="json", schema="output", config="strict", type_kind="constrained", settings="env")
    assert plan.area in PATTERN_AREAS
    assert isinstance(format_plan(plan), str) and "Pydantic Validation Plan" in format_plan(plan)
