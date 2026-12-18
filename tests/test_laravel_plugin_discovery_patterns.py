"""Tests for capri_runtime.laravel_plugin_discovery_patterns (S612)."""

import dataclasses

import pytest

from capri_runtime.laravel_plugin_discovery_patterns import (
    ANTI_PATTERNS,
    PATTERN_AREAS,
    LaravelPluginDiscoveryReview,
    classify_pattern_area,
    detect_anti_pattern,
    format_review,
    review_laravel_plugin_discovery_code,
    select_idiom,
    AREA_SEARCH,
    AREA_EVALUATION,
    AREA_COMPATIBILITY,
    AREA_HEALTH,
    AREA_VENDOR,
    AREA_SELECTION
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("search filters for the plugin", AREA_SEARCH),
        ("package evaluation of details", AREA_EVALUATION),
        ("compatibility check for laravel", AREA_COMPATIBILITY),
        ("health assessment of the package", AREA_HEALTH),
        ("vendor review of reputation", AREA_VENDOR),
        ("selection of the package", AREA_SELECTION),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_first_area():
    assert classify_pattern_area("unrelated") == AREA_SEARCH


@pytest.mark.parametrize("area", [AREA_SEARCH, AREA_EVALUATION, AREA_COMPATIBILITY, AREA_HEALTH, AREA_VENDOR, AREA_SELECTION])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_SEARCH)


@pytest.mark.parametrize("anti,code", [
    ("health_unchecked", "no health check so the health score ignored"),
        ("compatibility_ignored", "compatib ignored and compatib skipped entirely"),
        ("vendor_risk_ignored", "vendor risk ignored without any review"),
        ("stale_details", "stale detail because version history skipped"),
        ("generic_search_only", "unfiltered search only for the plugin query"),
        ("details_skipped", "details skipped and evaluate without details"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "health_unchecked": "check the health and review the health score",
                "compatibility_ignored": "verify compatib and check the version support",
                "vendor_risk_ignored": "review the vendor and check the reputation",
                "stale_details": "fetch the detail and check the last update",
                "generic_search_only": "apply filters and use the health filter",
                "details_skipped": "review the details and evaluate with details first",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_laravel_plugin_discovery_code("search filters for the plugin")
    assert isinstance(review, LaravelPluginDiscoveryReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_SEARCH


def test_format_review_contains_area_and_anti_patterns():
    review = review_laravel_plugin_discovery_code("health not checked and the health score ignored")
    out = format_review(review)
    assert "Laravel Plugin Discovery Review" in out
    assert review.area in out
    for anti in review.anti_patterns:
        assert anti in out


def test_laravel_plugin_discovery_patterns_search_filters_decision():
    import capri_runtime.laravel_plugin_discovery_patterns as m
    r1 = m.laravel_plugin_discovery_patterns_search_filters_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_plugin_discovery_patterns_search_filters_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_plugin_discovery_patterns_package_evaluation_decision():
    import capri_runtime.laravel_plugin_discovery_patterns as m
    r1 = m.laravel_plugin_discovery_patterns_package_evaluation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_plugin_discovery_patterns_package_evaluation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_plugin_discovery_patterns_compatibility_check_decision():
    import capri_runtime.laravel_plugin_discovery_patterns as m
    r1 = m.laravel_plugin_discovery_patterns_compatibility_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_plugin_discovery_patterns_compatibility_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_plugin_discovery_patterns_health_assessment_decision():
    import capri_runtime.laravel_plugin_discovery_patterns as m
    r1 = m.laravel_plugin_discovery_patterns_health_assessment_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_plugin_discovery_patterns_health_assessment_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_plugin_discovery_patterns_vendor_review_decision():
    import capri_runtime.laravel_plugin_discovery_patterns as m
    r1 = m.laravel_plugin_discovery_patterns_vendor_review_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_plugin_discovery_patterns_vendor_review_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_plugin_discovery_patterns_selection_decision():
    import capri_runtime.laravel_plugin_discovery_patterns as m
    r1 = m.laravel_plugin_discovery_patterns_selection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_plugin_discovery_patterns_selection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_plugin_discovery_patterns_anti_health_unchecked_decision():
    import capri_runtime.laravel_plugin_discovery_patterns as m
    r1 = m.laravel_plugin_discovery_patterns_anti_health_unchecked_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_plugin_discovery_patterns_anti_health_unchecked_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_plugin_discovery_patterns_anti_compatibility_ignored_decision():
    import capri_runtime.laravel_plugin_discovery_patterns as m
    r1 = m.laravel_plugin_discovery_patterns_anti_compatibility_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_plugin_discovery_patterns_anti_compatibility_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_plugin_discovery_patterns_anti_vendor_risk_ignored_decision():
    import capri_runtime.laravel_plugin_discovery_patterns as m
    r1 = m.laravel_plugin_discovery_patterns_anti_vendor_risk_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_plugin_discovery_patterns_anti_vendor_risk_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_plugin_discovery_patterns_anti_stale_details_decision():
    import capri_runtime.laravel_plugin_discovery_patterns as m
    r1 = m.laravel_plugin_discovery_patterns_anti_stale_details_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_plugin_discovery_patterns_anti_stale_details_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_plugin_discovery_patterns_anti_generic_search_only_decision():
    import capri_runtime.laravel_plugin_discovery_patterns as m
    r1 = m.laravel_plugin_discovery_patterns_anti_generic_search_only_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_plugin_discovery_patterns_anti_generic_search_only_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_plugin_discovery_patterns_anti_details_skipped_decision():
    import capri_runtime.laravel_plugin_discovery_patterns as m
    r1 = m.laravel_plugin_discovery_patterns_anti_details_skipped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_plugin_discovery_patterns_anti_details_skipped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
