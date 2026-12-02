"""Tests for capri_runtime.ecc_contribution_review_patterns (S497)."""

import dataclasses

import pytest

from capri_runtime.ecc_contribution_review_patterns import (
    AREA_PACKET, AREA_SUMMARY, AREA_EVIDENCE, AREA_GATE, AREA_OUTPUT, AREA_SOURCE,
    ANTI_PATTERNS, PATTERN_AREAS, EccContributionReviewReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_ecc_contribution_review_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("packet", AREA_PACKET),
    ("summary", AREA_SUMMARY),
    ("evidence", AREA_EVIDENCE),
    ("reviewer gate", AREA_GATE),
    ("output", AREA_OUTPUT),
    ("source", AREA_SOURCE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_packet():
    assert classify_pattern_area("unrelated") == AREA_PACKET


@pytest.mark.parametrize("area", [AREA_PACKET, AREA_SUMMARY, AREA_EVIDENCE, AREA_GATE, AREA_OUTPUT, AREA_SOURCE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_rewrite_instead_of_packet():
    code = "rewrite the contribution code instead\n"
    assert "rewrite_instead_of_packet" in detect_anti_pattern(code)


def test_detect_self_approval():
    code = "approve the contribution immediately\n"
    assert "self_approval" in detect_anti_pattern(code)


def test_detect_stale_packet():
    code = "the contribution packet is stale and outdated\n"
    assert "stale_packet" in detect_anti_pattern(code)


def test_detect_no_reviewer_gate():
    code = "deliver the contribution review unchecked\n"
    assert "no_reviewer_gate" in detect_anti_pattern(code)


def test_detect_untrusted_copy():
    code = "hand-copy the contribution packet data manually\n"
    assert "untrusted_copy" in detect_anti_pattern(code)


def test_detect_manual_compile():
    code = "compile the contribution packet by hand\n"
    assert "manual_compile" in detect_anti_pattern(code)


def test_detect_scope_drift():
    code = "the contribution review drifts out of scope\n"
    assert "scope_drift" in detect_anti_pattern(code)


def test_detect_unverified_claim():
    code = "the packet summary asserts a claim with no backing\n"
    assert "unverified_claim" in detect_anti_pattern(code)


def test_detect_clean():
    code = "compile the packet via the script; list evidence; present to a reviewer\n"
    assert detect_anti_pattern(code) == []


def test_review_is_frozen_dataclass():
    review = review_ecc_contribution_review_code("reviewer gate")
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"
    assert review.area == AREA_GATE
    assert review.anti_patterns == ()


def test_format_review_renders_fields():
    review = review_ecc_contribution_review_code("packet")
    text = format_review(review)
    assert "# ECC Contribution Review Review" in text
    assert "area: packet" in text
    assert "idiom:" in text
