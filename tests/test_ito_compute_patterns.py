"""Tests for capri_runtime.ito_compute_patterns (S609)."""

import dataclasses

import pytest

from capri_runtime.ito_compute_patterns import (
    ANTI_PATTERNS,
    PATTERN_AREAS,
    ItoComputeReview,
    classify_pattern_area,
    detect_anti_pattern,
    format_review,
    review_ito_compute_code,
    select_idiom,
    AREA_INSTALL,
    AREA_LOGIN,
    AREA_AUTH,
    AREA_RFQ,
    AREA_STATUS,
    AREA_NODES
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("cli install of the package", AREA_INSTALL),
        ("device login for the session", AREA_LOGIN),
        ("auth validation of credentials", AREA_AUTH),
        ("rfq submission and buyer approval", AREA_RFQ),
        ("status check for the ticket", AREA_STATUS),
        ("node qualification for evals", AREA_NODES),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_first_area():
    assert classify_pattern_area("unrelated") == AREA_INSTALL


@pytest.mark.parametrize("area", [AREA_INSTALL, AREA_LOGIN, AREA_AUTH, AREA_RFQ, AREA_STATUS, AREA_NODES])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_INSTALL)


@pytest.mark.parametrize("anti,code", [
    ("unverified_package", "npx ito installs an unverified package"),
        ("key_in_args", "the key in arguments and the token in a tracked file"),
        ("authority_missing", "rfq without buyer authority and find without approval"),
        ("topology_derived", "topology derived so the count guessed"),
        ("accept_unauthorized", "accept without approval and quote accepted unchecked"),
        ("token_deleted_manually", "token deleted manually as a delete token substitute"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "unverified_package": "build the canonical repo install from the repository",
                "key_in_args": "keep the key never in args and load it from env",
                "authority_missing": "obtain buyer authority and confirm explicit authority first",
                "topology_derived": "validate the count and check the topology",
                "accept_unauthorized": "confirm buyer approval before accepting the quote",
                "token_deleted_manually": "run ecc ito logout and retry the revocation",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_ito_compute_code("cli install of the package")
    assert isinstance(review, ItoComputeReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_INSTALL


def test_format_review_contains_area_and_anti_patterns():
    review = review_ito_compute_code("npx ito installs an unverified package")
    out = format_review(review)
    assert "Itô Compute Review" in out
    assert review.area in out
    for anti in review.anti_patterns:
        assert anti in out
