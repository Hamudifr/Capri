"""Tests for capri_runtime.google_workspace_ops_patterns (S529)."""

import dataclasses

import pytest

from capri_runtime.google_workspace_ops_patterns import (
    AREA_FIND, AREA_INSPECT, AREA_UNDERSTAND, AREA_EDIT, AREA_CLEAN, AREA_SCOPE,
    ANTI_PATTERNS, PATTERN_AREAS, GoogleWorkspaceOpsReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_google_workspace_ops_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("find drive search scope", AREA_FIND),
    ("inspect file.get owner sharing", AREA_INSPECT),
    ("understand read the whole content", AREA_UNDERSTAND),
    ("edit safe tools confirm", AREA_EDIT),
    ("clean stale archive", AREA_CLEAN),
    ("scope target item set", AREA_SCOPE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_find():
    assert classify_pattern_area("unrelated") == AREA_FIND


@pytest.mark.parametrize("area", [AREA_FIND, AREA_INSPECT, AREA_UNDERSTAND, AREA_EDIT, AREA_CLEAN, AREA_SCOPE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_FIND)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("drive search scope, inspect with file.get, read the whole doc, confirm edits") == []


def test_detect_edits_without_confirm():
    assert "edits_without_confirm" in detect_anti_pattern("edit and apply without confirmation, no confirm on the edit")


def test_detect_no_read_before_edit():
    assert "no_read_before_edit" in detect_anti_pattern("edit without reading and skip reading the doc")


def test_detect_title_only_analysis():
    assert "title_only_analysis" in detect_anti_pattern("analyze from the title only and names only")


def test_detect_raw_api_edits():
    assert "raw_api_edits" in detect_anti_pattern("edit through a raw API and direct API write")


def test_detect_missing_confirmation():
    assert "missing_confirmation" in detect_anti_pattern("delete and archive with missing confirmation, no confirm")


def test_detect_missing_dedup():
    assert "missing_dedup" in detect_anti_pattern("dedup with missing dedup and ignore the duplicate")


def test_detect_missing_cleanup():
    assert "missing_cleanup" in detect_anti_pattern("clean stale content with missing cleanup and stale left")


def test_detect_overreach():
    assert "overreach" in detect_anti_pattern("batch actions with overreach and too many items beyond scope")


def test_review_is_frozen_dataclass():
    review = review_google_workspace_ops_code("drive search scope")
    assert isinstance(review, GoogleWorkspaceOpsReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_FIND
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_google_workspace_ops_code("edit without reading and title only analysis")
    assert "no_read_before_edit" in review.anti_patterns
    assert "title_only_analysis" in review.anti_patterns


def test_format_review_renders():
    review = review_google_workspace_ops_code("drive search scope")
    text = format_review(review)
    assert "Google Workspace Ops" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_google_workspace_ops_code("batch actions with overreach")
    text = format_review(review)
    assert "overreach" in text


def test_google_workspace_ops_patterns_find_decision():
    import capri_runtime.google_workspace_ops_patterns as m
    r1 = m.google_workspace_ops_patterns_find_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.google_workspace_ops_patterns_find_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_google_workspace_ops_patterns_inspect_decision():
    import capri_runtime.google_workspace_ops_patterns as m
    r1 = m.google_workspace_ops_patterns_inspect_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.google_workspace_ops_patterns_inspect_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_google_workspace_ops_patterns_understand_decision():
    import capri_runtime.google_workspace_ops_patterns as m
    r1 = m.google_workspace_ops_patterns_understand_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.google_workspace_ops_patterns_understand_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_google_workspace_ops_patterns_edit_decision():
    import capri_runtime.google_workspace_ops_patterns as m
    r1 = m.google_workspace_ops_patterns_edit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.google_workspace_ops_patterns_edit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_google_workspace_ops_patterns_clean_decision():
    import capri_runtime.google_workspace_ops_patterns as m
    r1 = m.google_workspace_ops_patterns_clean_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.google_workspace_ops_patterns_clean_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_google_workspace_ops_patterns_scope_decision():
    import capri_runtime.google_workspace_ops_patterns as m
    r1 = m.google_workspace_ops_patterns_scope_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.google_workspace_ops_patterns_scope_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_google_workspace_ops_patterns_anti_edits_without_confirm_decision():
    import capri_runtime.google_workspace_ops_patterns as m
    r1 = m.google_workspace_ops_patterns_anti_edits_without_confirm_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.google_workspace_ops_patterns_anti_edits_without_confirm_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_google_workspace_ops_patterns_anti_no_read_before_edit_decision():
    import capri_runtime.google_workspace_ops_patterns as m
    r1 = m.google_workspace_ops_patterns_anti_no_read_before_edit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.google_workspace_ops_patterns_anti_no_read_before_edit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_google_workspace_ops_patterns_anti_title_only_analysis_decision():
    import capri_runtime.google_workspace_ops_patterns as m
    r1 = m.google_workspace_ops_patterns_anti_title_only_analysis_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.google_workspace_ops_patterns_anti_title_only_analysis_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_google_workspace_ops_patterns_anti_raw_api_edits_decision():
    import capri_runtime.google_workspace_ops_patterns as m
    r1 = m.google_workspace_ops_patterns_anti_raw_api_edits_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.google_workspace_ops_patterns_anti_raw_api_edits_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_google_workspace_ops_patterns_anti_missing_confirmation_decision():
    import capri_runtime.google_workspace_ops_patterns as m
    r1 = m.google_workspace_ops_patterns_anti_missing_confirmation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.google_workspace_ops_patterns_anti_missing_confirmation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_google_workspace_ops_patterns_anti_missing_dedup_decision():
    import capri_runtime.google_workspace_ops_patterns as m
    r1 = m.google_workspace_ops_patterns_anti_missing_dedup_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.google_workspace_ops_patterns_anti_missing_dedup_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_google_workspace_ops_patterns_anti_missing_cleanup_decision():
    import capri_runtime.google_workspace_ops_patterns as m
    r1 = m.google_workspace_ops_patterns_anti_missing_cleanup_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.google_workspace_ops_patterns_anti_missing_cleanup_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_google_workspace_ops_patterns_anti_overreach_decision():
    import capri_runtime.google_workspace_ops_patterns as m
    r1 = m.google_workspace_ops_patterns_anti_overreach_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.google_workspace_ops_patterns_anti_overreach_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
