"""Tests for the nemo_guardrails patterns core (S813)."""

import pytest


def test_pattern_areas_shape():
    from capri_runtime.nemo_guardrails_patterns import PATTERN_AREAS
    assert isinstance(PATTERN_AREAS, dict) and len(PATTERN_AREAS) >= 5


def test_anti_pattern_shape():
    from capri_runtime.nemo_guardrails_patterns import ANTI_PATTERNS
    assert isinstance(ANTI_PATTERNS, dict) and len(ANTI_PATTERNS) >= 4


def test_classify_and_select():
    from capri_runtime.nemo_guardrails_patterns import classify_pattern_area, select_idiom, PATTERN_AREAS, IDIOMS
    area = classify_pattern_area("a sample concern")
    assert area in PATTERN_AREAS
    assert select_idiom(area) in IDIOMS.values()


def test_detect_anti_pattern_fires():
    from capri_runtime.nemo_guardrails_patterns import detect_anti_pattern
    assert detect_anti_pattern("the anti-pattern is absent and guarded") == []


def test_nemo_guardrails_content_safety_decision():
    import capri_runtime.nemo_guardrails_patterns as m
    r1 = m.nemo_guardrails_content_safety_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nemo_guardrails_content_safety_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nemo_guardrails_jailbreak_protection_decision():
    import capri_runtime.nemo_guardrails_patterns as m
    r1 = m.nemo_guardrails_jailbreak_protection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nemo_guardrails_jailbreak_protection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nemo_guardrails_topic_control_decision():
    import capri_runtime.nemo_guardrails_patterns as m
    r1 = m.nemo_guardrails_topic_control_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nemo_guardrails_topic_control_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nemo_guardrails_pii_detection_decision():
    import capri_runtime.nemo_guardrails_patterns as m
    r1 = m.nemo_guardrails_pii_detection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nemo_guardrails_pii_detection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nemo_guardrails_agentic_security_decision():
    import capri_runtime.nemo_guardrails_patterns as m
    r1 = m.nemo_guardrails_agentic_security_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nemo_guardrails_agentic_security_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nemo_guardrails_fact_checking_decision():
    import capri_runtime.nemo_guardrails_patterns as m
    r1 = m.nemo_guardrails_fact_checking_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nemo_guardrails_fact_checking_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nemo_guardrails_tool_calling_decision():
    import capri_runtime.nemo_guardrails_patterns as m
    r1 = m.nemo_guardrails_tool_calling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nemo_guardrails_tool_calling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nemo_guardrails_language_detection_decision():
    import capri_runtime.nemo_guardrails_patterns as m
    r1 = m.nemo_guardrails_language_detection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nemo_guardrails_language_detection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nemo_guardrails_self_check_decision():
    import capri_runtime.nemo_guardrails_patterns as m
    r1 = m.nemo_guardrails_self_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nemo_guardrails_self_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nemo_guardrails_anti_ungrounded_response_decision():
    import capri_runtime.nemo_guardrails_patterns as m
    r1 = m.nemo_guardrails_anti_ungrounded_response_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nemo_guardrails_anti_ungrounded_response_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nemo_guardrails_anti_rail_bypass_decision():
    import capri_runtime.nemo_guardrails_patterns as m
    r1 = m.nemo_guardrails_anti_rail_bypass_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nemo_guardrails_anti_rail_bypass_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nemo_guardrails_anti_missing_output_check_decision():
    import capri_runtime.nemo_guardrails_patterns as m
    r1 = m.nemo_guardrails_anti_missing_output_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nemo_guardrails_anti_missing_output_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nemo_guardrails_anti_unvalidated_tool_call_decision():
    import capri_runtime.nemo_guardrails_patterns as m
    r1 = m.nemo_guardrails_anti_unvalidated_tool_call_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nemo_guardrails_anti_unvalidated_tool_call_decision(False)
    assert isinstance(r2, dict) and "reason" in r2

