"""Tests for capri_runtime.conventional_commit_review_patterns (S457)."""

import dataclasses

import pytest

from capri_runtime.conventional_commit_review_patterns import (
    AREA_BODY, AREA_BREAKING, AREA_REF, AREA_SCOPE, AREA_SUBJECT, AREA_TYPE,
    ANTI_PATTERNS, PATTERN_AREAS, ConventionalCommitReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_conventional_commit_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("commit type", AREA_TYPE),
    ("scope brackets", AREA_SCOPE),
    ("imperative subject", AREA_SUBJECT),
    ("wrapped body", AREA_BODY),
    ("breaking change marker", AREA_BREAKING),
    ("issue reference #", AREA_REF),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_type():
    assert classify_pattern_area("unrelated") == AREA_TYPE


@pytest.mark.parametrize("area", [AREA_TYPE, AREA_SCOPE, AREA_SUBJECT, AREA_BODY, AREA_BREAKING, AREA_REF])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_missing_type():
    code = "Updated the login flow\n"
    assert "missing_type" in detect_anti_pattern(code)


def test_detect_past_tense_subject():
    code = "fix: added a null check\n"
    assert "past_tense_subject" in detect_anti_pattern(code)


def test_detect_capitalized_subject():
    code = "feat: A new endpoint\n"
    assert "capitalized_subject" in detect_anti_pattern(code)


def test_detect_missing_issue_ref():
    code = "fix: correct timeout\n\nCloses the issue\n"
    assert "missing_issue_ref" in detect_anti_pattern(code)


def test_detect_missing_breaking_marker():
    code = "feat(api): change response shape\n\nThis removes a field for consumers.\n"
    assert "missing_breaking_marker" in detect_anti_pattern(code)


def test_detect_message_too_long():
    code = "fix: " + "x" * 500
    assert "message_too_long" in detect_anti_pattern(code)


def test_detect_clean():
    code = "feat(api): add rate limiting\n\nIntroduce token buckets.\n"
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_conventional_commit_code("fix: a lowercase subject")
    assert isinstance(review, ConventionalCommitReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# Conventional Commit Review" in out


def test_review_dataclass_is_frozen():
    review = review_conventional_commit_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_conventional_commit_review_patterns_type_decision():
    import capri_runtime.conventional_commit_review_patterns as m
    r1 = m.conventional_commit_review_patterns_type_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.conventional_commit_review_patterns_type_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_conventional_commit_review_patterns_scope_decision():
    import capri_runtime.conventional_commit_review_patterns as m
    r1 = m.conventional_commit_review_patterns_scope_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.conventional_commit_review_patterns_scope_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_conventional_commit_review_patterns_subject_decision():
    import capri_runtime.conventional_commit_review_patterns as m
    r1 = m.conventional_commit_review_patterns_subject_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.conventional_commit_review_patterns_subject_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_conventional_commit_review_patterns_body_decision():
    import capri_runtime.conventional_commit_review_patterns as m
    r1 = m.conventional_commit_review_patterns_body_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.conventional_commit_review_patterns_body_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_conventional_commit_review_patterns_breaking_decision():
    import capri_runtime.conventional_commit_review_patterns as m
    r1 = m.conventional_commit_review_patterns_breaking_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.conventional_commit_review_patterns_breaking_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_conventional_commit_review_patterns_issue_ref_decision():
    import capri_runtime.conventional_commit_review_patterns as m
    r1 = m.conventional_commit_review_patterns_issue_ref_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.conventional_commit_review_patterns_issue_ref_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_conventional_commit_review_patterns_anti_missing_type_decision():
    import capri_runtime.conventional_commit_review_patterns as m
    r1 = m.conventional_commit_review_patterns_anti_missing_type_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.conventional_commit_review_patterns_anti_missing_type_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_conventional_commit_review_patterns_anti_capitalized_subject_decision():
    import capri_runtime.conventional_commit_review_patterns as m
    r1 = m.conventional_commit_review_patterns_anti_capitalized_subject_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.conventional_commit_review_patterns_anti_capitalized_subject_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_conventional_commit_review_patterns_anti_past_tense_subject_decision():
    import capri_runtime.conventional_commit_review_patterns as m
    r1 = m.conventional_commit_review_patterns_anti_past_tense_subject_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.conventional_commit_review_patterns_anti_past_tense_subject_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_conventional_commit_review_patterns_anti_body_not_wrapped_decision():
    import capri_runtime.conventional_commit_review_patterns as m
    r1 = m.conventional_commit_review_patterns_anti_body_not_wrapped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.conventional_commit_review_patterns_anti_body_not_wrapped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_conventional_commit_review_patterns_anti_missing_issue_ref_decision():
    import capri_runtime.conventional_commit_review_patterns as m
    r1 = m.conventional_commit_review_patterns_anti_missing_issue_ref_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.conventional_commit_review_patterns_anti_missing_issue_ref_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_conventional_commit_review_patterns_anti_body_not_separated_decision():
    import capri_runtime.conventional_commit_review_patterns as m
    r1 = m.conventional_commit_review_patterns_anti_body_not_separated_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.conventional_commit_review_patterns_anti_body_not_separated_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_conventional_commit_review_patterns_anti_missing_breaking_marker_decision():
    import capri_runtime.conventional_commit_review_patterns as m
    r1 = m.conventional_commit_review_patterns_anti_missing_breaking_marker_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.conventional_commit_review_patterns_anti_missing_breaking_marker_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_conventional_commit_review_patterns_anti_message_too_long_decision():
    import capri_runtime.conventional_commit_review_patterns as m
    r1 = m.conventional_commit_review_patterns_anti_message_too_long_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.conventional_commit_review_patterns_anti_message_too_long_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
