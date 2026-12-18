"""Tests for capri_runtime.defi_amm_security_patterns (S583)."""

import dataclasses

import pytest

from capri_runtime.defi_amm_security_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_ADMIN, AREA_DONATION, AREA_ORACLE,
    AREA_REENTRANCY, AREA_RESERVE_MATH, AREA_SLIPPAGE, DefiAmmSecurityReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_defi_amm_security_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("review withdraw for reentrancy", AREA_REENTRANCY),
    ("check deposit share math for donation attacks", AREA_DONATION),
    ("verify oracle TWAP price source", AREA_ORACLE),
    ("add slippage protection to the swap", AREA_SLIPPAGE),
    ("check reserve math for overflow", AREA_RESERVE_MATH),
    ("gate admin setter with onlyOwner", AREA_ADMIN),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_reentrancy():
    assert classify_pattern_area("unrelated") == AREA_REENTRANCY


@pytest.mark.parametrize("area", [AREA_ADMIN, AREA_DONATION, AREA_ORACLE, AREA_REENTRANCY, AREA_RESERVE_MATH, AREA_SLIPPAGE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_REENTRANCY)


@pytest.mark.parametrize("anti,code", [
    ("cei_violation", "transfer before state update in withdraw"),
    ("raw_balanceof_math", "share math computed from raw balanceOf"),
    ("spot_oracle", "spot price used without TWAP"),
    ("no_slippage_guard", "swap executed without amountOutMin"),
    ("naive_reserve_math", "overflow prone raw math in reserve calculations"),
    ("uncontrolled_admin", "admin setter exposed without access control"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "cei_violation": "state updated before transfer with nonReentrant applied",
        "raw_balanceof_math": "internal total assets tracked and actual tokens measured",
        "spot_oracle": "TWAP used for the oracle read",
        "no_slippage_guard": "amountOutMin and deadline enforced on swap",
        "naive_reserve_math": "mulDiv safe math primitive used",
        "uncontrolled_admin": "admin paths access controlled with onlyOwner",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_defi_amm_security_code("review withdraw for reentrancy")
    assert isinstance(review, DefiAmmSecurityReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_ADMIN


def test_review_clean_code_no_anti_patterns():
    review = review_defi_amm_security_code("state updated before transfer with nonReentrant applied")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_defi_amm_security_code("swap executed without amountOutMin")
    text = format_review(review)
    assert "DeFi AMM Security Review" in text
    assert review.area in text
    assert "no_slippage_guard" in text


def test_defi_amm_security_patterns_reentrancy_decision():
    import capri_runtime.defi_amm_security_patterns as m
    r1 = m.defi_amm_security_patterns_reentrancy_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.defi_amm_security_patterns_reentrancy_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_defi_amm_security_patterns_donation_inflation_decision():
    import capri_runtime.defi_amm_security_patterns as m
    r1 = m.defi_amm_security_patterns_donation_inflation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.defi_amm_security_patterns_donation_inflation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_defi_amm_security_patterns_oracle_manipulation_decision():
    import capri_runtime.defi_amm_security_patterns as m
    r1 = m.defi_amm_security_patterns_oracle_manipulation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.defi_amm_security_patterns_oracle_manipulation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_defi_amm_security_patterns_slippage_protection_decision():
    import capri_runtime.defi_amm_security_patterns as m
    r1 = m.defi_amm_security_patterns_slippage_protection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.defi_amm_security_patterns_slippage_protection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_defi_amm_security_patterns_reserve_math_decision():
    import capri_runtime.defi_amm_security_patterns as m
    r1 = m.defi_amm_security_patterns_reserve_math_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.defi_amm_security_patterns_reserve_math_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_defi_amm_security_patterns_admin_controls_decision():
    import capri_runtime.defi_amm_security_patterns as m
    r1 = m.defi_amm_security_patterns_admin_controls_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.defi_amm_security_patterns_admin_controls_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_defi_amm_security_patterns_anti_cei_violation_decision():
    import capri_runtime.defi_amm_security_patterns as m
    r1 = m.defi_amm_security_patterns_anti_cei_violation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.defi_amm_security_patterns_anti_cei_violation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_defi_amm_security_patterns_anti_raw_balanceof_math_decision():
    import capri_runtime.defi_amm_security_patterns as m
    r1 = m.defi_amm_security_patterns_anti_raw_balanceof_math_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.defi_amm_security_patterns_anti_raw_balanceof_math_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_defi_amm_security_patterns_anti_spot_oracle_decision():
    import capri_runtime.defi_amm_security_patterns as m
    r1 = m.defi_amm_security_patterns_anti_spot_oracle_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.defi_amm_security_patterns_anti_spot_oracle_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_defi_amm_security_patterns_anti_no_slippage_guard_decision():
    import capri_runtime.defi_amm_security_patterns as m
    r1 = m.defi_amm_security_patterns_anti_no_slippage_guard_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.defi_amm_security_patterns_anti_no_slippage_guard_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_defi_amm_security_patterns_anti_naive_reserve_math_decision():
    import capri_runtime.defi_amm_security_patterns as m
    r1 = m.defi_amm_security_patterns_anti_naive_reserve_math_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.defi_amm_security_patterns_anti_naive_reserve_math_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_defi_amm_security_patterns_anti_uncontrolled_admin_decision():
    import capri_runtime.defi_amm_security_patterns as m
    r1 = m.defi_amm_security_patterns_anti_uncontrolled_admin_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.defi_amm_security_patterns_anti_uncontrolled_admin_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
