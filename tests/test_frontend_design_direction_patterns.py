"""Tests for capri_runtime.frontend_design_direction_patterns (S598)."""

import dataclasses

import pytest

from capri_runtime.frontend_design_direction_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_ANTI, AREA_DIRECTION, AREA_EVIDENCE,
    AREA_GATE, AREA_STATES, AREA_BUILD, FrontendDesignDirectionReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_frontend_design_direction_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("discover the design direction", AREA_DIRECTION),
    ("collect evidence screenshots and tokens", AREA_EVIDENCE),
    ("content states for loading and empty", AREA_STATES),
    ("build the page from the token palette", AREA_BUILD),
    ("avoid slop patterns in the work", AREA_ANTI),
    ("validation gate before delivery", AREA_GATE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_direction():
    assert classify_pattern_area("unrelated") == AREA_DIRECTION


@pytest.mark.parametrize("area", [AREA_ANTI, AREA_DIRECTION, AREA_EVIDENCE, AREA_GATE, AREA_STATES, AREA_BUILD])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_DIRECTION)


@pytest.mark.parametrize("anti,code", [
    ("purple_gradient_default", "purple gradient as the default"),
    ("card_in_card", "card inside card nested pattern"),
    ("single_style_everywhere", "single style applied everywhere"),
    ("product_hidden", "direction excludes real product"),
    ("dependency_flourish", "sections depend on flourish library"),
    ("features_described", "features described not built"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "purple_gradient_default": "gradient chosen from real source",
        "card_in_card": "cards on flat section spacing",
        "single_style_everywhere": "controls varied by surface",
        "product_hidden": "product chrome included in the direction",
        "dependency_flourish": "sections built without flourish dependencies",
        "features_described": "page produced with implementation",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_frontend_design_direction_code("discover the design direction")
    assert isinstance(review, FrontendDesignDirectionReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_GATE


def test_review_clean_code_no_anti_patterns():
    review = review_frontend_design_direction_code("gradient chosen from real source")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_frontend_design_direction_code("features described not built")
    text = format_review(review)
    assert "Frontend Design Direction Review" in text
    assert review.area in text
    assert "features_described" in text


def test_frontend_design_direction_patterns_direction_selection_decision():
    import capri_runtime.frontend_design_direction_patterns as m
    r1 = m.frontend_design_direction_patterns_direction_selection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_design_direction_patterns_direction_selection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_design_direction_patterns_evidence_contract_decision():
    import capri_runtime.frontend_design_direction_patterns as m
    r1 = m.frontend_design_direction_patterns_evidence_contract_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_design_direction_patterns_evidence_contract_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_design_direction_patterns_content_states_decision():
    import capri_runtime.frontend_design_direction_patterns as m
    r1 = m.frontend_design_direction_patterns_content_states_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_design_direction_patterns_content_states_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_design_direction_patterns_build_from_contract_decision():
    import capri_runtime.frontend_design_direction_patterns as m
    r1 = m.frontend_design_direction_patterns_build_from_contract_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_design_direction_patterns_build_from_contract_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_design_direction_patterns_anti_pattern_avoidance_decision():
    import capri_runtime.frontend_design_direction_patterns as m
    r1 = m.frontend_design_direction_patterns_anti_pattern_avoidance_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_design_direction_patterns_anti_pattern_avoidance_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_design_direction_patterns_finish_gate_decision():
    import capri_runtime.frontend_design_direction_patterns as m
    r1 = m.frontend_design_direction_patterns_finish_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_design_direction_patterns_finish_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_design_direction_patterns_anti_purple_gradient_default_decision():
    import capri_runtime.frontend_design_direction_patterns as m
    r1 = m.frontend_design_direction_patterns_anti_purple_gradient_default_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_design_direction_patterns_anti_purple_gradient_default_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_design_direction_patterns_anti_card_in_card_decision():
    import capri_runtime.frontend_design_direction_patterns as m
    r1 = m.frontend_design_direction_patterns_anti_card_in_card_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_design_direction_patterns_anti_card_in_card_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_design_direction_patterns_anti_single_style_everywhere_decision():
    import capri_runtime.frontend_design_direction_patterns as m
    r1 = m.frontend_design_direction_patterns_anti_single_style_everywhere_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_design_direction_patterns_anti_single_style_everywhere_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_design_direction_patterns_anti_product_hidden_decision():
    import capri_runtime.frontend_design_direction_patterns as m
    r1 = m.frontend_design_direction_patterns_anti_product_hidden_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_design_direction_patterns_anti_product_hidden_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_design_direction_patterns_anti_dependency_flourish_decision():
    import capri_runtime.frontend_design_direction_patterns as m
    r1 = m.frontend_design_direction_patterns_anti_dependency_flourish_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_design_direction_patterns_anti_dependency_flourish_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_design_direction_patterns_anti_features_described_decision():
    import capri_runtime.frontend_design_direction_patterns as m
    r1 = m.frontend_design_direction_patterns_anti_features_described_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_design_direction_patterns_anti_features_described_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
