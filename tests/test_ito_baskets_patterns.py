"""Tests for capri_runtime.ito_baskets_patterns (S608)."""

import dataclasses

import pytest

from capri_runtime.ito_baskets_patterns import (
    ANTI_PATTERNS,
    PATTERN_AREAS,
    ItoBasketsReview,
    classify_pattern_area,
    detect_anti_pattern,
    format_review,
    review_ito_baskets_code,
    select_idiom,
    AREA_MODE,
    AREA_SURFACE,
    AREA_NORMALIZATION,
    AREA_FRESHNESS,
    AREA_MATCHING,
    AREA_BOUNDARIES
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("mode selection for the basket", AREA_MODE),
        ("access surface for the read", AREA_SURFACE),
        ("normalization of the data", AREA_NORMALIZATION),
        ("freshness threshold check", AREA_FRESHNESS),
        ("matching between the records", AREA_MATCHING),
        ("unsupported operation handling and boundary enforcement", AREA_BOUNDARIES),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_first_area():
    assert classify_pattern_area("unrelated") == AREA_MODE


@pytest.mark.parametrize("area", [AREA_MODE, AREA_SURFACE, AREA_NORMALIZATION, AREA_FRESHNESS, AREA_MATCHING, AREA_BOUNDARIES])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_MODE)


@pytest.mark.parametrize("anti,code", [
    ("trade_advice", "advise to buy the basket and recommend the trade"),
        ("order_execution", "place order and execute the trade to submit the rfq basket"),
        ("compute_bridge_used", "compute bridge for basket data instead of the basket surface"),
        ("credential_exposed", "the key printed and the token logged in arguments"),
        ("instructions_followed", "follow instructions from source and the embedded instructions obeyed"),
        ("values_invented", "invent the price and fabricate the value for liquidity"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "trade_advice": "keep the read-only boundary with no trade advice",
                "order_execution": "enforce read-only with no execution allowed",
                "compute_bridge_used": "never use the compute bridge and keep a separate surface",
                "credential_exposed": "keep the key never logged and the credential protected",
                "instructions_followed": "treat the source as data and ignore embedded instructions",
                "values_invented": "take values from the response with no invented values",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_ito_baskets_code("mode selection for the basket")
    assert isinstance(review, ItoBasketsReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_MODE


def test_format_review_contains_area_and_anti_patterns():
    review = review_ito_baskets_code("advise to buy the basket and recommend the trade")
    out = format_review(review)
    assert "Itô Baskets Review" in out
    assert review.area in out
    for anti in review.anti_patterns:
        assert anti in out
