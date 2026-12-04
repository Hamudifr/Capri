"""Tests for capri_runtime.brownfield_retrospective_patterns (S568)."""

import dataclasses

import pytest

from capri_runtime.brownfield_retrospective_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_AUDIT, AREA_ENTRY, AREA_EXECUTION,
    AREA_GAPS, AREA_REDESIGN, AREA_RECON,
    BrownfieldRetrospectiveReview, classify_pattern_area, detect_anti_pattern,
    format_review, review_brownfield_retrospective_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("entry point slice perimeter", AREA_ENTRY),
    ("present state audit baseline", AREA_AUDIT),
    ("backward reconstruction decision inventory", AREA_RECON),
    ("gap register four axis", AREA_GAPS),
    ("redesign target design adr", AREA_REDESIGN),
    ("forward execution pipeline", AREA_EXECUTION),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_entry():
    assert classify_pattern_area("unrelated") == AREA_ENTRY


@pytest.mark.parametrize("area", [AREA_AUDIT, AREA_ENTRY, AREA_EXECUTION, AREA_GAPS, AREA_REDESIGN, AREA_RECON])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_ENTRY)


@pytest.mark.parametrize("anti,code", [
    ("whole_repo_onboarding", "whole repo onboarding first"),
    ("fixes_during_baseline", "fix during baseline"),
    ("decisions_backfilled_silently", "decision backfilled no record"),
    ("gaps_without_evidence", "gap without evidence"),
    ("wontfix_without_reason", "wont fix without reason"),
    ("register_not_updated", "register not updated"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "whole_repo_onboarding": "slice first then audit",
        "fixes_during_baseline": "fixes held for register",
        "decisions_backfilled_silently": "reconstructed marked as proposed",
        "gaps_without_evidence": "gap evidence pointer recorded",
        "wontfix_without_reason": "wont fix reason logged",
        "register_not_updated": "register updated with status",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_brownfield_retrospective_code("entry point slice perimeter")
    assert isinstance(review, BrownfieldRetrospectiveReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_REDESIGN


def test_review_clean_code_no_anti_patterns():
    review = review_brownfield_retrospective_code("slice first then audit")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_brownfield_retrospective_code("gap without evidence")
    text = format_review(review)
    assert "Brownfield Retrospective Review" in text
    assert review.area in text
    assert "gaps_without_evidence" in text


def test_brownfield_retrospective_patterns_entry_point_decision():
    import capri_runtime.brownfield_retrospective_patterns as m
    r1 = m.brownfield_retrospective_patterns_entry_point_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brownfield_retrospective_patterns_entry_point_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brownfield_retrospective_patterns_present_state_audit_decision():
    import capri_runtime.brownfield_retrospective_patterns as m
    r1 = m.brownfield_retrospective_patterns_present_state_audit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brownfield_retrospective_patterns_present_state_audit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brownfield_retrospective_patterns_backward_reconstruction_decision():
    import capri_runtime.brownfield_retrospective_patterns as m
    r1 = m.brownfield_retrospective_patterns_backward_reconstruction_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brownfield_retrospective_patterns_backward_reconstruction_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brownfield_retrospective_patterns_gap_analysis_decision():
    import capri_runtime.brownfield_retrospective_patterns as m
    r1 = m.brownfield_retrospective_patterns_gap_analysis_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brownfield_retrospective_patterns_gap_analysis_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brownfield_retrospective_patterns_redesign_rethink_decision():
    import capri_runtime.brownfield_retrospective_patterns as m
    r1 = m.brownfield_retrospective_patterns_redesign_rethink_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brownfield_retrospective_patterns_redesign_rethink_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brownfield_retrospective_patterns_forward_execution_decision():
    import capri_runtime.brownfield_retrospective_patterns as m
    r1 = m.brownfield_retrospective_patterns_forward_execution_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brownfield_retrospective_patterns_forward_execution_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brownfield_retrospective_patterns_anti_whole_repo_onboarding_decision():
    import capri_runtime.brownfield_retrospective_patterns as m
    r1 = m.brownfield_retrospective_patterns_anti_whole_repo_onboarding_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brownfield_retrospective_patterns_anti_whole_repo_onboarding_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brownfield_retrospective_patterns_anti_fixes_during_baseline_decision():
    import capri_runtime.brownfield_retrospective_patterns as m
    r1 = m.brownfield_retrospective_patterns_anti_fixes_during_baseline_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brownfield_retrospective_patterns_anti_fixes_during_baseline_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brownfield_retrospective_patterns_anti_decisions_backfilled_silently_decision():
    import capri_runtime.brownfield_retrospective_patterns as m
    r1 = m.brownfield_retrospective_patterns_anti_decisions_backfilled_silently_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brownfield_retrospective_patterns_anti_decisions_backfilled_silently_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brownfield_retrospective_patterns_anti_gaps_without_evidence_decision():
    import capri_runtime.brownfield_retrospective_patterns as m
    r1 = m.brownfield_retrospective_patterns_anti_gaps_without_evidence_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brownfield_retrospective_patterns_anti_gaps_without_evidence_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brownfield_retrospective_patterns_anti_wontfix_without_reason_decision():
    import capri_runtime.brownfield_retrospective_patterns as m
    r1 = m.brownfield_retrospective_patterns_anti_wontfix_without_reason_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brownfield_retrospective_patterns_anti_wontfix_without_reason_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brownfield_retrospective_patterns_anti_register_not_updated_decision():
    import capri_runtime.brownfield_retrospective_patterns as m
    r1 = m.brownfield_retrospective_patterns_anti_register_not_updated_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brownfield_retrospective_patterns_anti_register_not_updated_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
