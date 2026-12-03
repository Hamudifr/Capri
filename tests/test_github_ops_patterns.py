"""Tests for capri_runtime.github_ops_patterns (S528)."""

import dataclasses

import pytest

from capri_runtime.github_ops_patterns import (
    AREA_TRIAGE, AREA_HYGIENE, AREA_CI, AREA_RELEASE, AREA_SECURITY, AREA_ATTRIBUTION,
    ANTI_PATTERNS, PATTERN_AREAS, GitHubOpsReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_github_ops_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("triage label queue actionable items", AREA_TRIAGE),
    ("hygiene merged branches rebase pr", AREA_HYGIENE),
    ("ci health required checks approvals", AREA_CI),
    ("releases mainline tag checklist", AREA_RELEASE),
    ("security dependabot findings protections", AREA_SECURITY),
    ("attribution robot identity trigger", AREA_ATTRIBUTION),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_triage():
    assert classify_pattern_area("unrelated") == AREA_TRIAGE


@pytest.mark.parametrize("area", [AREA_TRIAGE, AREA_HYGIENE, AREA_CI, AREA_RELEASE, AREA_SECURITY, AREA_ATTRIBUTION])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_TRIAGE)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("gh triage with a label queue, merged branches deleted, CI required checks") == []


def test_detect_markdown_rendered():
    assert "markdown_rendered" in detect_anti_pattern("gh CLI output rendered as markdown, rendered as md")


def test_detect_blind_marking():
    assert "blind_marking" in detect_anti_pattern("mark and label without reading the issue first")


def test_detect_scripted_comment():
    assert "scripted_comment" in detect_anti_pattern("post a scripted comment and a template without content")


def test_detect_unsanitized_output():
    assert "unsanitized_output" in detect_anti_pattern("gh output inserted with unsanitized and no escape")


def test_detect_disabled_permissions():
    assert "disabled_permissions" in detect_anti_pattern("security turn off the protection and disable the permission")


def test_detect_missing_destructive():
    assert "missing_destructive" in detect_anti_pattern("delete and merge with no destructive check and skip it")


def test_detect_broken_pagination():
    assert "broken_pagination" in detect_anti_pattern("gh list with broken pagination and first page only")


def test_detect_missing_attribution():
    assert "missing_attribution" in detect_anti_pattern("robot action with no attribution and no identity")


def test_review_is_frozen_dataclass():
    review = review_github_ops_code("triage with a label queue")
    assert isinstance(review, GitHubOpsReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_TRIAGE
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_github_ops_code("mark blind without reading the issue and disable the protection")
    assert "blind_marking" in review.anti_patterns
    assert "disabled_permissions" in review.anti_patterns


def test_format_review_renders():
    review = review_github_ops_code("triage with a label queue")
    text = format_review(review)
    assert "GitHub Ops" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_github_ops_code("delete with no destructive check")
    text = format_review(review)
    assert "missing_destructive" in text
