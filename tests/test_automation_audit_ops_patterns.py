"""Tests for capri_runtime.automation_audit_ops_patterns (S524)."""

import dataclasses

import pytest

from capri_runtime.automation_audit_ops_patterns import (
    AREA_SCORE, AREA_CLASSIFY, AREA_ACTION, AREA_HOTSPOTS, AREA_LOOP, AREA_RECORDS,
    ANTI_PATTERNS, PATTERN_AREAS, AutomationAuditOpsReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_automation_audit_ops_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("score each automation five dimensions", AREA_SCORE),
    ("classify keep merge cut fix next", AREA_CLASSIFY),
    ("resolve hotspots high effort", AREA_ACTION),
    ("hotspots silent failures", AREA_HOTSPOTS),
    ("retrieval loop session logs", AREA_LOOP),
    ("records one change record", AREA_RECORDS),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_score():
    assert classify_pattern_area("unrelated") == AREA_SCORE


@pytest.mark.parametrize("area", [AREA_SCORE, AREA_CLASSIFY, AREA_ACTION, AREA_HOTSPOTS, AREA_LOOP, AREA_RECORDS])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_SCORE)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("score each automation, classify keep merge cut, fix next, retrieval loop") == []


def test_detect_score_without_classify():
    assert "score_without_classify" in detect_anti_pattern("score the automation and skip classify entirely")


def test_detect_unactionable():
    assert "unactionable" in detect_anti_pattern("recommendation with no action and a vague recommendation")


def test_detect_no_failure_handling():
    assert "no_failure_handling" in detect_anti_pattern("hook script that fails silently, no failure handling")


def test_detect_every_three():
    assert "every_three" in detect_anti_pattern("scored every score is three, always three")


def test_detect_skip_findings():
    assert "skip_findings" in detect_anti_pattern("audit where we skip the finding and omit the finding")


def test_detect_ignore_evidence():
    assert "ignore_evidence" in detect_anti_pattern("score with no evidence base, ignore the evidence")


def test_detect_no_retrieval():
    assert "no_retrieval" in detect_anti_pattern("audit with no retrieval, skip the config read and session logs")


def test_detect_double_record():
    assert "double_record" in detect_anti_pattern("two records for one fix, double the record")


def test_review_is_frozen_dataclass():
    review = review_automation_audit_ops_code("score each automation")
    assert isinstance(review, AutomationAuditOpsReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_SCORE
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_automation_audit_ops_code("score with no evidence base and skip the finding")
    assert "ignore_evidence" in review.anti_patterns
    assert "skip_findings" in review.anti_patterns


def test_format_review_renders():
    review = review_automation_audit_ops_code("score each automation")
    text = format_review(review)
    assert "Automation Audit Ops" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_automation_audit_ops_code("score with no evidence base")
    text = format_review(review)
    assert "ignore_evidence" in text


def test_automation_audit_ops_patterns_score_decision():
    import capri_runtime.automation_audit_ops_patterns as m
    r1 = m.automation_audit_ops_patterns_score_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.automation_audit_ops_patterns_score_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_automation_audit_ops_patterns_classify_actions_decision():
    import capri_runtime.automation_audit_ops_patterns as m
    r1 = m.automation_audit_ops_patterns_classify_actions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.automation_audit_ops_patterns_classify_actions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_automation_audit_ops_patterns_resolve_hotspots_decision():
    import capri_runtime.automation_audit_ops_patterns as m
    r1 = m.automation_audit_ops_patterns_resolve_hotspots_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.automation_audit_ops_patterns_resolve_hotspots_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_automation_audit_ops_patterns_hotspots_decision():
    import capri_runtime.automation_audit_ops_patterns as m
    r1 = m.automation_audit_ops_patterns_hotspots_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.automation_audit_ops_patterns_hotspots_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_automation_audit_ops_patterns_retrieval_loop_decision():
    import capri_runtime.automation_audit_ops_patterns as m
    r1 = m.automation_audit_ops_patterns_retrieval_loop_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.automation_audit_ops_patterns_retrieval_loop_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_automation_audit_ops_patterns_records_decision():
    import capri_runtime.automation_audit_ops_patterns as m
    r1 = m.automation_audit_ops_patterns_records_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.automation_audit_ops_patterns_records_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_automation_audit_ops_patterns_anti_score_without_classify_decision():
    import capri_runtime.automation_audit_ops_patterns as m
    r1 = m.automation_audit_ops_patterns_anti_score_without_classify_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.automation_audit_ops_patterns_anti_score_without_classify_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_automation_audit_ops_patterns_anti_unactionable_decision():
    import capri_runtime.automation_audit_ops_patterns as m
    r1 = m.automation_audit_ops_patterns_anti_unactionable_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.automation_audit_ops_patterns_anti_unactionable_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_automation_audit_ops_patterns_anti_no_failure_handling_decision():
    import capri_runtime.automation_audit_ops_patterns as m
    r1 = m.automation_audit_ops_patterns_anti_no_failure_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.automation_audit_ops_patterns_anti_no_failure_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_automation_audit_ops_patterns_anti_every_three_decision():
    import capri_runtime.automation_audit_ops_patterns as m
    r1 = m.automation_audit_ops_patterns_anti_every_three_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.automation_audit_ops_patterns_anti_every_three_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_automation_audit_ops_patterns_anti_skip_findings_decision():
    import capri_runtime.automation_audit_ops_patterns as m
    r1 = m.automation_audit_ops_patterns_anti_skip_findings_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.automation_audit_ops_patterns_anti_skip_findings_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_automation_audit_ops_patterns_anti_ignore_evidence_decision():
    import capri_runtime.automation_audit_ops_patterns as m
    r1 = m.automation_audit_ops_patterns_anti_ignore_evidence_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.automation_audit_ops_patterns_anti_ignore_evidence_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_automation_audit_ops_patterns_anti_no_retrieval_decision():
    import capri_runtime.automation_audit_ops_patterns as m
    r1 = m.automation_audit_ops_patterns_anti_no_retrieval_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.automation_audit_ops_patterns_anti_no_retrieval_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_automation_audit_ops_patterns_anti_double_record_decision():
    import capri_runtime.automation_audit_ops_patterns as m
    r1 = m.automation_audit_ops_patterns_anti_double_record_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.automation_audit_ops_patterns_anti_double_record_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
