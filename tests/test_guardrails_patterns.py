"""Tests for the guardrails patterns core (S815)."""

import pytest


def test_pattern_areas_shape():
    from capri_runtime.guardrails_patterns import PATTERN_AREAS
    assert isinstance(PATTERN_AREAS, dict) and len(PATTERN_AREAS) >= 5


def test_anti_pattern_shape():
    from capri_runtime.guardrails_patterns import ANTI_PATTERNS
    assert isinstance(ANTI_PATTERNS, dict) and len(ANTI_PATTERNS) >= 4


def test_classify_and_select():
    from capri_runtime.guardrails_patterns import classify_pattern_area, select_idiom, PATTERN_AREAS, IDIOMS
    area = classify_pattern_area("a sample concern")
    assert area in PATTERN_AREAS
    assert select_idiom(area) in IDIOMS.values()


def test_detect_anti_pattern_fires():
    from capri_runtime.guardrails_patterns import detect_anti_pattern
    assert detect_anti_pattern("the anti-pattern is absent and guarded") == []


def test_detect_anti_pattern_functional():
    from capri_runtime.guardrails_patterns import detect_anti_pattern
    cases = {
        "validator_without_action": ("a validator without an action is registered", "a validator has an action bound"),
        "unvalidated_output": ("output without a validator is released", "output validated by a guard is released"),
        "reask_without_limit": ("reask without a limit spins forever", "reask bounded by num_reasks is safe"),
        "formatter_mismatch": ("a formatter mismatch breaks the schema", "the formatter matched the target type"),
        "silent_failure": ("a validation failure swallowed is bad", "the validation failure acted on is handled"),
        "untraced_guard": ("a guard without tracing is invisible", "a guard traced by the runner is visible"),
    }
    for name, (negative, guarded) in cases.items():
        assert name in detect_anti_pattern(negative), name
        assert name not in detect_anti_pattern(guarded), name


def test_guardrails_validators_decision():
    import capri_runtime.guardrails_patterns as m
    r1 = m.guardrails_validators_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.guardrails_validators_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_guardrails_actions_decision():
    import capri_runtime.guardrails_patterns as m
    r1 = m.guardrails_actions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.guardrails_actions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_guardrails_guards_decision():
    import capri_runtime.guardrails_patterns as m
    r1 = m.guardrails_guards_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.guardrails_guards_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_guardrails_formatters_decision():
    import capri_runtime.guardrails_patterns as m
    r1 = m.guardrails_formatters_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.guardrails_formatters_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_guardrails_structured_output_decision():
    import capri_runtime.guardrails_patterns as m
    r1 = m.guardrails_structured_output_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.guardrails_structured_output_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_guardrails_reask_decision():
    import capri_runtime.guardrails_patterns as m
    r1 = m.guardrails_reask_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.guardrails_reask_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_guardrails_tracing_decision():
    import capri_runtime.guardrails_patterns as m
    r1 = m.guardrails_tracing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.guardrails_tracing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_guardrails_anti_validator_without_action_decision():
    import capri_runtime.guardrails_patterns as m
    r1 = m.guardrails_anti_validator_without_action_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.guardrails_anti_validator_without_action_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_guardrails_anti_unvalidated_output_decision():
    import capri_runtime.guardrails_patterns as m
    r1 = m.guardrails_anti_unvalidated_output_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.guardrails_anti_unvalidated_output_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_guardrails_anti_reask_without_limit_decision():
    import capri_runtime.guardrails_patterns as m
    r1 = m.guardrails_anti_reask_without_limit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.guardrails_anti_reask_without_limit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_guardrails_anti_formatter_mismatch_decision():
    import capri_runtime.guardrails_patterns as m
    r1 = m.guardrails_anti_formatter_mismatch_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.guardrails_anti_formatter_mismatch_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_guardrails_anti_silent_failure_decision():
    import capri_runtime.guardrails_patterns as m
    r1 = m.guardrails_anti_silent_failure_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.guardrails_anti_silent_failure_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_guardrails_anti_untraced_guard_decision():
    import capri_runtime.guardrails_patterns as m
    r1 = m.guardrails_anti_untraced_guard_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.guardrails_anti_untraced_guard_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_and_format():
    from capri_runtime.guardrails_patterns import plan_validation, format_plan, PATTERN_AREAS
    plan = plan_validation("a validation guard", failure="recoverable", rule="range", target="json", policy="bounded")
    assert plan.area in PATTERN_AREAS
    assert isinstance(format_plan(plan), str) and "Guardrails Validation Plan" in format_plan(plan)
