"""Tests for capri_runtime.agent_introspection_debugging_patterns (S473)."""

import dataclasses

import pytest

from capri_runtime.agent_introspection_debugging_patterns import (
    AREA_CAPTURE, AREA_DIAGNOSIS, AREA_RECOVERY, AREA_REPORT, AREA_HEURISTICS, AREA_OUTPUT,
    ANTI_PATTERNS, PATTERN_AREAS, AgentIntrospectionDebuggingReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_agent_introspection_debugging_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("failure capture", AREA_CAPTURE),
    ("root cause diagnosis", AREA_DIAGNOSIS),
    ("contained recovery", AREA_RECOVERY),
    ("introspection report", AREA_REPORT),
    ("recovery heuristics", AREA_HEURISTICS),
    ("output standard", AREA_OUTPUT),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_capture():
    assert classify_pattern_area("unrelated") == AREA_CAPTURE


@pytest.mark.parametrize("area", [AREA_CAPTURE, AREA_DIAGNOSIS, AREA_RECOVERY, AREA_REPORT, AREA_HEURISTICS, AREA_OUTPUT])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_blind_retry():
    code = "retry the same action again with different wording\n"
    assert "blind_retry" in detect_anti_pattern(code)


def test_detect_no_failure_capture():
    code = "debug the failure and fix it immediately\n"
    assert "no_failure_capture" in detect_anti_pattern(code)


def test_detect_speculative_recovery():
    code = "auto-reset agent state to heal the failure\n"
    assert "speculative_recovery" in detect_anti_pattern(code)


def test_detect_no_introspection_report():
    code = "agent fixed the failure and is done\n"
    assert "no_introspection_report" in detect_anti_pattern(code)


def test_detect_clean():
    code = (
        "capture error and last tool call; match to known pattern; "
        "smallest safe action; introspection report with hypothesis and evidence\n"
    )
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_agent_introspection_debugging_code("retry the same action again")
    assert isinstance(review, AgentIntrospectionDebuggingReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# Agent Introspection Debugging Review" in out


def test_review_dataclass_is_frozen():
    review = review_agent_introspection_debugging_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_agent_introspection_debugging_patterns_failure_capture_decision():
    import capri_runtime.agent_introspection_debugging_patterns as m
    r1 = m.agent_introspection_debugging_patterns_failure_capture_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_introspection_debugging_patterns_failure_capture_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_introspection_debugging_patterns_root_cause_diagnosis_decision():
    import capri_runtime.agent_introspection_debugging_patterns as m
    r1 = m.agent_introspection_debugging_patterns_root_cause_diagnosis_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_introspection_debugging_patterns_root_cause_diagnosis_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_introspection_debugging_patterns_contained_recovery_decision():
    import capri_runtime.agent_introspection_debugging_patterns as m
    r1 = m.agent_introspection_debugging_patterns_contained_recovery_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_introspection_debugging_patterns_contained_recovery_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_introspection_debugging_patterns_introspection_report_decision():
    import capri_runtime.agent_introspection_debugging_patterns as m
    r1 = m.agent_introspection_debugging_patterns_introspection_report_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_introspection_debugging_patterns_introspection_report_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_introspection_debugging_patterns_recovery_heuristics_decision():
    import capri_runtime.agent_introspection_debugging_patterns as m
    r1 = m.agent_introspection_debugging_patterns_recovery_heuristics_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_introspection_debugging_patterns_recovery_heuristics_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_introspection_debugging_patterns_output_standard_decision():
    import capri_runtime.agent_introspection_debugging_patterns as m
    r1 = m.agent_introspection_debugging_patterns_output_standard_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_introspection_debugging_patterns_output_standard_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_introspection_debugging_patterns_anti_blind_retry_decision():
    import capri_runtime.agent_introspection_debugging_patterns as m
    r1 = m.agent_introspection_debugging_patterns_anti_blind_retry_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_introspection_debugging_patterns_anti_blind_retry_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_introspection_debugging_patterns_anti_no_failure_capture_decision():
    import capri_runtime.agent_introspection_debugging_patterns as m
    r1 = m.agent_introspection_debugging_patterns_anti_no_failure_capture_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_introspection_debugging_patterns_anti_no_failure_capture_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_introspection_debugging_patterns_anti_no_pattern_match_decision():
    import capri_runtime.agent_introspection_debugging_patterns as m
    r1 = m.agent_introspection_debugging_patterns_anti_no_pattern_match_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_introspection_debugging_patterns_anti_no_pattern_match_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_introspection_debugging_patterns_anti_speculative_recovery_decision():
    import capri_runtime.agent_introspection_debugging_patterns as m
    r1 = m.agent_introspection_debugging_patterns_anti_speculative_recovery_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_introspection_debugging_patterns_anti_speculative_recovery_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_introspection_debugging_patterns_anti_no_introspection_report_decision():
    import capri_runtime.agent_introspection_debugging_patterns as m
    r1 = m.agent_introspection_debugging_patterns_anti_no_introspection_report_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_introspection_debugging_patterns_anti_no_introspection_report_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_introspection_debugging_patterns_anti_no_evidence_standard_decision():
    import capri_runtime.agent_introspection_debugging_patterns as m
    r1 = m.agent_introspection_debugging_patterns_anti_no_evidence_standard_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_introspection_debugging_patterns_anti_no_evidence_standard_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
