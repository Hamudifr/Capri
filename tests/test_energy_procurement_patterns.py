"""Tests for capri_runtime.energy_procurement_patterns (S588)."""

import dataclasses

import pytest

from capri_runtime.energy_procurement_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_DEMAND, AREA_HEDGING, AREA_LOAD_PROFILE,
    AREA_PPA, AREA_STRATEGY, AREA_TARIFF, EnergyProcurementReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_energy_procurement_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("profile facility load with interval data", AREA_LOAD_PROFILE),
    ("analyze tariff and bill components", AREA_TARIFF),
    ("choose fixed index or block strategy", AREA_STRATEGY),
    ("manage peak demand with batteries", AREA_DEMAND),
    ("evaluate solar PPA economics", AREA_PPA),
    ("build a layered hedge budget", AREA_HEDGING),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_load_profile():
    assert classify_pattern_area("unrelated") == AREA_LOAD_PROFILE


@pytest.mark.parametrize("area", [AREA_DEMAND, AREA_HEDGING, AREA_LOAD_PROFILE, AREA_PPA, AREA_STRATEGY, AREA_TARIFF])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_LOAD_PROFILE)


@pytest.mark.parametrize("anti,code", [
    ("single_rate_bundle", "bundle components into a single rate"),
    ("unhedged_index", "run full index load unhedged"),
    ("ratchet_ignored", "facility change without ratchet check"),
    ("ppa_without_basis", "accept PPA without basis data"),
    ("no_demand_mitigation", "demand charge with no mitigation"),
    ("layering_skipped", "lock all volume at once"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "single_rate_bundle": "bill components analyzed separately",
        "unhedged_index": "index load capped and hedged",
        "ratchet_ignored": "ratchet provision reviewed for the change",
        "ppa_without_basis": "basis data provided by the developer",
        "no_demand_mitigation": "demand charge mitigated with a plan",
        "layering_skipped": "layered procurement with tranches",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_energy_procurement_code("profile facility load with interval data")
    assert isinstance(review, EnergyProcurementReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_HEDGING


def test_review_clean_code_no_anti_patterns():
    review = review_energy_procurement_code("bill components analyzed separately")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_energy_procurement_code("lock all volume at once")
    text = format_review(review)
    assert "Energy Procurement Review" in text
    assert review.area in text
    assert "layering_skipped" in text


def test_energy_procurement_patterns_load_profiling_decision():
    import capri_runtime.energy_procurement_patterns as m
    r1 = m.energy_procurement_patterns_load_profiling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.energy_procurement_patterns_load_profiling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_energy_procurement_patterns_tariff_analysis_decision():
    import capri_runtime.energy_procurement_patterns as m
    r1 = m.energy_procurement_patterns_tariff_analysis_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.energy_procurement_patterns_tariff_analysis_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_energy_procurement_patterns_strategy_selection_decision():
    import capri_runtime.energy_procurement_patterns as m
    r1 = m.energy_procurement_patterns_strategy_selection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.energy_procurement_patterns_strategy_selection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_energy_procurement_patterns_demand_charge_management_decision():
    import capri_runtime.energy_procurement_patterns as m
    r1 = m.energy_procurement_patterns_demand_charge_management_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.energy_procurement_patterns_demand_charge_management_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_energy_procurement_patterns_ppa_evaluation_decision():
    import capri_runtime.energy_procurement_patterns as m
    r1 = m.energy_procurement_patterns_ppa_evaluation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.energy_procurement_patterns_ppa_evaluation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_energy_procurement_patterns_hedging_and_budget_decision():
    import capri_runtime.energy_procurement_patterns as m
    r1 = m.energy_procurement_patterns_hedging_and_budget_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.energy_procurement_patterns_hedging_and_budget_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_energy_procurement_patterns_anti_single_rate_bundle_decision():
    import capri_runtime.energy_procurement_patterns as m
    r1 = m.energy_procurement_patterns_anti_single_rate_bundle_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.energy_procurement_patterns_anti_single_rate_bundle_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_energy_procurement_patterns_anti_unhedged_index_decision():
    import capri_runtime.energy_procurement_patterns as m
    r1 = m.energy_procurement_patterns_anti_unhedged_index_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.energy_procurement_patterns_anti_unhedged_index_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_energy_procurement_patterns_anti_ratchet_ignored_decision():
    import capri_runtime.energy_procurement_patterns as m
    r1 = m.energy_procurement_patterns_anti_ratchet_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.energy_procurement_patterns_anti_ratchet_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_energy_procurement_patterns_anti_ppa_without_basis_decision():
    import capri_runtime.energy_procurement_patterns as m
    r1 = m.energy_procurement_patterns_anti_ppa_without_basis_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.energy_procurement_patterns_anti_ppa_without_basis_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_energy_procurement_patterns_anti_no_demand_mitigation_decision():
    import capri_runtime.energy_procurement_patterns as m
    r1 = m.energy_procurement_patterns_anti_no_demand_mitigation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.energy_procurement_patterns_anti_no_demand_mitigation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_energy_procurement_patterns_anti_layering_skipped_decision():
    import capri_runtime.energy_procurement_patterns as m
    r1 = m.energy_procurement_patterns_anti_layering_skipped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.energy_procurement_patterns_anti_layering_skipped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
