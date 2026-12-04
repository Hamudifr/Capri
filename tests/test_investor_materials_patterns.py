"""Tests for capri_runtime.investor_materials_patterns (S605)."""

import dataclasses

import pytest

from capri_runtime.investor_materials_patterns import (
    ANTI_PATTERNS,
    PATTERN_AREAS,
    InvestorMaterialsReview,
    classify_pattern_area,
    detect_anti_pattern,
    format_review,
    review_investor_materials_code,
    select_idiom,
    AREA_FACTS,
    AREA_ASSUMPTIONS,
    AREA_ASSET,
    AREA_DRAFT,
    AREA_CHECK,
    AREA_GATE
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("facts inventory of traction", AREA_FACTS),
        ("assumptions check for projections", AREA_ASSUMPTIONS),
        ("asset selection for the deck", AREA_ASSET),
        ("drafting the pitch content", AREA_DRAFT),
        ("cross-check the numbers", AREA_CHECK),
        ("delivery gate for the materials", AREA_GATE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_first_area():
    assert classify_pattern_area("unrelated") == AREA_FACTS


@pytest.mark.parametrize("area", [AREA_FACTS, AREA_ASSUMPTIONS, AREA_ASSET, AREA_DRAFT, AREA_CHECK, AREA_GATE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_FACTS)


@pytest.mark.parametrize("anti,code", [
    ("unverifiable_claims", "metric unverified so the claim without proof stands"),
        ("fuzzy_sizing", "fuzzy market sizing with a top down guess"),
        ("inconsistent_roles", "team shows inconsistent roles with a role mismatch"),
        ("revenue_math_broken", "revenue math not sum and layers don't add"),
        ("inflated_certainty", "inflated certainty where the assumption is fragile"),
        ("source_of_truth_missing", "no source of truth so conflicts ignored"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "unverifiable_claims": "verify the claim and attach the proof",
                "fuzzy_sizing": "state the assumptions so the sizing is grounded",
                "inconsistent_roles": "align the roles and keep titles consistent",
                "revenue_math_broken": "verify the math and confirm layers sum",
                "inflated_certainty": "bound the certainty and flag the assumption",
                "source_of_truth_missing": "confirm a single source of truth before drafting",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_investor_materials_code("facts inventory of traction")
    assert isinstance(review, InvestorMaterialsReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_FACTS


def test_format_review_contains_area_and_anti_patterns():
    review = review_investor_materials_code("metric unverified so the claim without proof stands")
    out = format_review(review)
    assert "Investor Materials Review" in out
    assert review.area in out
    for anti in review.anti_patterns:
        assert anti in out


def test_investor_materials_patterns_facts_inventory_decision():
    import capri_runtime.investor_materials_patterns as m
    r1 = m.investor_materials_patterns_facts_inventory_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.investor_materials_patterns_facts_inventory_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_investor_materials_patterns_assumptions_check_decision():
    import capri_runtime.investor_materials_patterns as m
    r1 = m.investor_materials_patterns_assumptions_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.investor_materials_patterns_assumptions_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_investor_materials_patterns_asset_selection_decision():
    import capri_runtime.investor_materials_patterns as m
    r1 = m.investor_materials_patterns_asset_selection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.investor_materials_patterns_asset_selection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_investor_materials_patterns_drafting_decision():
    import capri_runtime.investor_materials_patterns as m
    r1 = m.investor_materials_patterns_drafting_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.investor_materials_patterns_drafting_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_investor_materials_patterns_cross_check_decision():
    import capri_runtime.investor_materials_patterns as m
    r1 = m.investor_materials_patterns_cross_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.investor_materials_patterns_cross_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_investor_materials_patterns_delivery_gate_decision():
    import capri_runtime.investor_materials_patterns as m
    r1 = m.investor_materials_patterns_delivery_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.investor_materials_patterns_delivery_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_investor_materials_patterns_anti_unverifiable_claims_decision():
    import capri_runtime.investor_materials_patterns as m
    r1 = m.investor_materials_patterns_anti_unverifiable_claims_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.investor_materials_patterns_anti_unverifiable_claims_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_investor_materials_patterns_anti_fuzzy_sizing_decision():
    import capri_runtime.investor_materials_patterns as m
    r1 = m.investor_materials_patterns_anti_fuzzy_sizing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.investor_materials_patterns_anti_fuzzy_sizing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_investor_materials_patterns_anti_inconsistent_roles_decision():
    import capri_runtime.investor_materials_patterns as m
    r1 = m.investor_materials_patterns_anti_inconsistent_roles_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.investor_materials_patterns_anti_inconsistent_roles_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_investor_materials_patterns_anti_revenue_math_broken_decision():
    import capri_runtime.investor_materials_patterns as m
    r1 = m.investor_materials_patterns_anti_revenue_math_broken_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.investor_materials_patterns_anti_revenue_math_broken_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_investor_materials_patterns_anti_inflated_certainty_decision():
    import capri_runtime.investor_materials_patterns as m
    r1 = m.investor_materials_patterns_anti_inflated_certainty_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.investor_materials_patterns_anti_inflated_certainty_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_investor_materials_patterns_anti_source_of_truth_missing_decision():
    import capri_runtime.investor_materials_patterns as m
    r1 = m.investor_materials_patterns_anti_source_of_truth_missing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.investor_materials_patterns_anti_source_of_truth_missing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
