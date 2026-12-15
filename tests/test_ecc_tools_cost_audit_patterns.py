"""Tests for capri_runtime.ecc_tools_cost_audit_patterns (S526)."""

import dataclasses

import pytest

from capri_runtime.ecc_tools_cost_audit_patterns import (
    AREA_TRACE, AREA_INPUT, AREA_WIDTH, AREA_FIX, AREA_DUP, AREA_PRIORITY,
    ANTI_PATTERNS, PATTERN_AREAS, EccToolsCostAuditReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_ecc_tools_cost_audit_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("full path trace webhook billed request", AREA_TRACE),
    ("input minimisation drop keys", AREA_INPUT),
    ("request width smallest request", AREA_WIDTH),
    ("fix selection cheapest accurate fix", AREA_FIX),
    ("duplicate handling noise", AREA_DUP),
    ("fix priority apply priority", AREA_PRIORITY),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_trace():
    assert classify_pattern_area("unrelated") == AREA_TRACE


@pytest.mark.parametrize("area", [AREA_TRACE, AREA_INPUT, AREA_WIDTH, AREA_FIX, AREA_DUP, AREA_PRIORITY])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_TRACE)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("full path trace, minimise input, smallest request, cheapest fix, priority") == []


def test_detect_blind_invocation():
    assert "blind_invocation" in detect_anti_pattern("invoke the hook blind and call the worker without a trace")


def test_detect_skip_tracing():
    assert "skip_tracing" in detect_anti_pattern("cost audit that skips tracing and trace is not needed")


def test_detect_cost_only_fix():
    assert "cost_only_fix" in detect_anti_pattern("choose a cost only fix regardless of the root cause")


def test_detect_ignore_duplicate():
    assert "ignore_duplicate" in detect_anti_pattern("duplicate and noise ignored, no duplicate check")


def test_detect_bypass_queue():
    assert "bypass_queue" in detect_anti_pattern("bypass the queue path and direct invocation through the queue")


def test_detect_omit_root_cause():
    assert "omit_root_cause" in detect_anti_pattern("fix plan that omits the root cause and ignores the root cause")


def test_detect_wrong_priority():
    assert "wrong_priority" in detect_anti_pattern("fix order with wrong priority and ignore the priority")


def test_detect_ignore_degradation():
    assert "ignore_degradation" in detect_anti_pattern("degradation accepted, ignore the degradation note")


def test_review_is_frozen_dataclass():
    review = review_ecc_tools_cost_audit_code("full path trace")
    assert isinstance(review, EccToolsCostAuditReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_TRACE
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_ecc_tools_cost_audit_code("cost audit that invokes the hook blind and skips tracing")
    assert "blind_invocation" in review.anti_patterns
    assert "skip_tracing" in review.anti_patterns


def test_format_review_renders():
    review = review_ecc_tools_cost_audit_code("full path trace")
    text = format_review(review)
    assert "ECC Tools Cost Audit" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_ecc_tools_cost_audit_code("cost audit that skips tracing")
    text = format_review(review)
    assert "skip_tracing" in text


def test_ecc_tools_cost_audit_patterns_full_path_trace_decision():
    import capri_runtime.ecc_tools_cost_audit_patterns as m
    r1 = m.ecc_tools_cost_audit_patterns_full_path_trace_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ecc_tools_cost_audit_patterns_full_path_trace_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ecc_tools_cost_audit_patterns_input_minimisation_decision():
    import capri_runtime.ecc_tools_cost_audit_patterns as m
    r1 = m.ecc_tools_cost_audit_patterns_input_minimisation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ecc_tools_cost_audit_patterns_input_minimisation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ecc_tools_cost_audit_patterns_request_width_decision():
    import capri_runtime.ecc_tools_cost_audit_patterns as m
    r1 = m.ecc_tools_cost_audit_patterns_request_width_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ecc_tools_cost_audit_patterns_request_width_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ecc_tools_cost_audit_patterns_fix_selection_decision():
    import capri_runtime.ecc_tools_cost_audit_patterns as m
    r1 = m.ecc_tools_cost_audit_patterns_fix_selection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ecc_tools_cost_audit_patterns_fix_selection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ecc_tools_cost_audit_patterns_duplicate_handling_decision():
    import capri_runtime.ecc_tools_cost_audit_patterns as m
    r1 = m.ecc_tools_cost_audit_patterns_duplicate_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ecc_tools_cost_audit_patterns_duplicate_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ecc_tools_cost_audit_patterns_fix_priority_decision():
    import capri_runtime.ecc_tools_cost_audit_patterns as m
    r1 = m.ecc_tools_cost_audit_patterns_fix_priority_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ecc_tools_cost_audit_patterns_fix_priority_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ecc_tools_cost_audit_patterns_anti_blind_invocation_decision():
    import capri_runtime.ecc_tools_cost_audit_patterns as m
    r1 = m.ecc_tools_cost_audit_patterns_anti_blind_invocation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ecc_tools_cost_audit_patterns_anti_blind_invocation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ecc_tools_cost_audit_patterns_anti_skip_tracing_decision():
    import capri_runtime.ecc_tools_cost_audit_patterns as m
    r1 = m.ecc_tools_cost_audit_patterns_anti_skip_tracing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ecc_tools_cost_audit_patterns_anti_skip_tracing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ecc_tools_cost_audit_patterns_anti_cost_only_fix_decision():
    import capri_runtime.ecc_tools_cost_audit_patterns as m
    r1 = m.ecc_tools_cost_audit_patterns_anti_cost_only_fix_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ecc_tools_cost_audit_patterns_anti_cost_only_fix_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ecc_tools_cost_audit_patterns_anti_ignore_duplicate_decision():
    import capri_runtime.ecc_tools_cost_audit_patterns as m
    r1 = m.ecc_tools_cost_audit_patterns_anti_ignore_duplicate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ecc_tools_cost_audit_patterns_anti_ignore_duplicate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ecc_tools_cost_audit_patterns_anti_bypass_queue_decision():
    import capri_runtime.ecc_tools_cost_audit_patterns as m
    r1 = m.ecc_tools_cost_audit_patterns_anti_bypass_queue_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ecc_tools_cost_audit_patterns_anti_bypass_queue_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ecc_tools_cost_audit_patterns_anti_omit_root_cause_decision():
    import capri_runtime.ecc_tools_cost_audit_patterns as m
    r1 = m.ecc_tools_cost_audit_patterns_anti_omit_root_cause_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ecc_tools_cost_audit_patterns_anti_omit_root_cause_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ecc_tools_cost_audit_patterns_anti_wrong_priority_decision():
    import capri_runtime.ecc_tools_cost_audit_patterns as m
    r1 = m.ecc_tools_cost_audit_patterns_anti_wrong_priority_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ecc_tools_cost_audit_patterns_anti_wrong_priority_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ecc_tools_cost_audit_patterns_anti_ignore_degradation_decision():
    import capri_runtime.ecc_tools_cost_audit_patterns as m
    r1 = m.ecc_tools_cost_audit_patterns_anti_ignore_degradation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ecc_tools_cost_audit_patterns_anti_ignore_degradation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
