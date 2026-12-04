"""Tests for capri_runtime.ecc_recipes_patterns (S499)."""

import dataclasses

import pytest

from capri_runtime.ecc_recipes_patterns import (
    AREA_FAMILY, AREA_ORDER, AREA_STOP, AREA_MATCH, AREA_CATALOG, AREA_ADVISOR,
    ANTI_PATTERNS, PATTERN_AREAS, EccRecipesReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_ecc_recipes_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("family classification", AREA_FAMILY),
    ("run order", AREA_ORDER),
    ("stop condition", AREA_STOP),
    ("match mode", AREA_MATCH),
    ("catalog mode", AREA_CATALOG),
    ("advisory", AREA_ADVISOR),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_family():
    assert classify_pattern_area("unrelated") == AREA_FAMILY


@pytest.mark.parametrize("area", [AREA_FAMILY, AREA_ORDER, AREA_STOP, AREA_MATCH, AREA_CATALOG, AREA_ADVISOR])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_executing_recipes():
    code = "execute the matched command group now\n"
    assert "executing_recipes" in detect_anti_pattern(code)


def test_detect_stale_table():
    code = "the hardcoded family table is stale\n"
    assert "stale_table" in detect_anti_pattern(code)


def test_detect_no_stop_condition():
    code = "the run-order never stops\n"
    assert "no_stop_condition" in detect_anti_pattern(code)


def test_detect_wrong_family():
    code = "the recipe matches the wrong family\n"
    assert "wrong_family" in detect_anti_pattern(code)


def test_detect_no_catalog():
    code = "catalog mode for the recipe lists nothing\n"
    assert "no_catalog" in detect_anti_pattern(code)


def test_detect_no_warning():
    code = "the autonomous loop recipe runs unbounded\n"
    assert "no_warning" in detect_anti_pattern(code)


def test_detect_no_singleton_map():
    code = "singleton commands are ignored\n"
    assert "no_singleton_map" in detect_anti_pattern(code)


def test_detect_order_without_rationale():
    code = "the run-order is unjustified\n"
    assert "order_without_rationale" in detect_anti_pattern(code)


def test_detect_clean():
    code = "print the family table; give run-order with stop-when and rationale\n"
    assert detect_anti_pattern(code) == []


def test_review_is_frozen_dataclass():
    review = review_ecc_recipes_code("catalog mode")
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"
    assert review.area == AREA_CATALOG
    assert review.anti_patterns == ()


def test_format_review_renders_fields():
    review = review_ecc_recipes_code("stop condition")
    text = format_review(review)
    assert "# ECC Recipes Review" in text
    assert f"area: {AREA_STOP}" in text
    assert "idiom:" in text


def test_ecc_recipes_patterns_family_classification_decision():
    import capri_runtime.ecc_recipes_patterns as m
    r1 = m.ecc_recipes_patterns_family_classification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ecc_recipes_patterns_family_classification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ecc_recipes_patterns_run_order_decision():
    import capri_runtime.ecc_recipes_patterns as m
    r1 = m.ecc_recipes_patterns_run_order_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ecc_recipes_patterns_run_order_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ecc_recipes_patterns_stop_condition_decision():
    import capri_runtime.ecc_recipes_patterns as m
    r1 = m.ecc_recipes_patterns_stop_condition_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ecc_recipes_patterns_stop_condition_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ecc_recipes_patterns_match_mode_decision():
    import capri_runtime.ecc_recipes_patterns as m
    r1 = m.ecc_recipes_patterns_match_mode_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ecc_recipes_patterns_match_mode_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ecc_recipes_patterns_catalog_mode_decision():
    import capri_runtime.ecc_recipes_patterns as m
    r1 = m.ecc_recipes_patterns_catalog_mode_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ecc_recipes_patterns_catalog_mode_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ecc_recipes_patterns_advisory_boundary_decision():
    import capri_runtime.ecc_recipes_patterns as m
    r1 = m.ecc_recipes_patterns_advisory_boundary_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ecc_recipes_patterns_advisory_boundary_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ecc_recipes_patterns_anti_executing_recipes_decision():
    import capri_runtime.ecc_recipes_patterns as m
    r1 = m.ecc_recipes_patterns_anti_executing_recipes_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ecc_recipes_patterns_anti_executing_recipes_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ecc_recipes_patterns_anti_stale_table_decision():
    import capri_runtime.ecc_recipes_patterns as m
    r1 = m.ecc_recipes_patterns_anti_stale_table_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ecc_recipes_patterns_anti_stale_table_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ecc_recipes_patterns_anti_no_stop_condition_decision():
    import capri_runtime.ecc_recipes_patterns as m
    r1 = m.ecc_recipes_patterns_anti_no_stop_condition_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ecc_recipes_patterns_anti_no_stop_condition_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ecc_recipes_patterns_anti_wrong_family_decision():
    import capri_runtime.ecc_recipes_patterns as m
    r1 = m.ecc_recipes_patterns_anti_wrong_family_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ecc_recipes_patterns_anti_wrong_family_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ecc_recipes_patterns_anti_no_catalog_decision():
    import capri_runtime.ecc_recipes_patterns as m
    r1 = m.ecc_recipes_patterns_anti_no_catalog_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ecc_recipes_patterns_anti_no_catalog_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ecc_recipes_patterns_anti_no_warning_decision():
    import capri_runtime.ecc_recipes_patterns as m
    r1 = m.ecc_recipes_patterns_anti_no_warning_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ecc_recipes_patterns_anti_no_warning_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ecc_recipes_patterns_anti_no_singleton_map_decision():
    import capri_runtime.ecc_recipes_patterns as m
    r1 = m.ecc_recipes_patterns_anti_no_singleton_map_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ecc_recipes_patterns_anti_no_singleton_map_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ecc_recipes_patterns_anti_order_without_rationale_decision():
    import capri_runtime.ecc_recipes_patterns as m
    r1 = m.ecc_recipes_patterns_anti_order_without_rationale_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ecc_recipes_patterns_anti_order_without_rationale_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
