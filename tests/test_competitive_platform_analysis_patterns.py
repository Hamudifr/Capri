"""Tests for capri_runtime.competitive_platform_analysis_patterns (S574)."""

import dataclasses

import pytest

from capri_runtime.competitive_platform_analysis_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_BRIEF, AREA_PRUNE, AREA_SELECT,
    AREA_SOURCES, AREA_TAXONOMY, AREA_TIERS,
    CompetitivePlatformAnalysisReview, classify_pattern_area, detect_anti_pattern,
    format_review, review_competitive_platform_analysis_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("positioning brief differentiator", AREA_BRIEF),
    ("set selection criteria", AREA_SELECT),
    ("player taxonomy axes", AREA_TAXONOMY),
    ("source mining profiling", AREA_SOURCES),
    ("tier assignment direct adjacent", AREA_TIERS),
    ("pruning filter defensible set", AREA_PRUNE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_brief():
    assert classify_pattern_area("unrelated") == AREA_BRIEF


@pytest.mark.parametrize("area", [AREA_BRIEF, AREA_PRUNE, AREA_SELECT, AREA_SOURCES, AREA_TAXONOMY, AREA_TIERS])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_BRIEF)


@pytest.mark.parametrize("anti,code", [
    ("no_positioning_brief", "competitor scope without brief"),
    ("exhaustive_census", "exhaustive census of competitors"),
    ("niche_buckets", "niche buckets instead of axes"),
    ("single_source_profiling", "single source profiling only"),
    ("tier_weights_ignored", "tier weights ignored"),
    ("no_pruning", "no pruning of set"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "no_positioning_brief": "positioning brief established first",
        "exhaustive_census": "defensible set pruned",
        "niche_buckets": "generic axes applied to taxonomy",
        "single_source_profiling": "multiple sources mined for profile",
        "tier_weights_ignored": "tier weighted by scoping consequence",
        "no_pruning": "score filter applied to prune",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_competitive_platform_analysis_code("positioning brief differentiator")
    assert isinstance(review, CompetitivePlatformAnalysisReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_PRUNE


def test_review_clean_code_no_anti_patterns():
    review = review_competitive_platform_analysis_code("positioning brief established first")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_competitive_platform_analysis_code("tier weights ignored")
    text = format_review(review)
    assert "Competitive Platform Analysis Review" in text
    assert review.area in text
    assert "tier_weights_ignored" in text
