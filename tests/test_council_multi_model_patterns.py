"""Tests for capri_runtime.council_multi_model_patterns (S521)."""

import dataclasses

import pytest

from capri_runtime.council_multi_model_patterns import (
    AREA_TRIGGER, AREA_CONSENT, AREA_PACKET, AREA_ADAPTER, AREA_LABEL, AREA_FALLBACK,
    ANTI_PATTERNS, PATTERN_AREAS, CouncilMultiModelReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_council_multi_model_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("activation council draft consequential", AREA_TRIGGER),
    ("transfer consent explicit agreement", AREA_CONSENT),
    ("review packet untrusted blocks", AREA_PACKET),
    ("bounded adapter codex cli temp dir", AREA_ADAPTER),
    ("provider label cross provider", AREA_LABEL),
    ("external review absent fallback", AREA_FALLBACK),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_trigger():
    assert classify_pattern_area("unrelated") == AREA_TRIGGER


@pytest.mark.parametrize("area", [AREA_TRIGGER, AREA_CONSENT, AREA_PACKET, AREA_ADAPTER, AREA_LABEL, AREA_FALLBACK])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_TRIGGER)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("codex critique with explicit consent, untrusted block, provider labeled") == []


def test_detect_skipped_consent():
    assert "skipped_consent" in detect_anti_pattern("send the codex packet skip consent without asking")


def test_detect_untrusted_blocks():
    assert "untrusted_blocks" in detect_anti_pattern("draft and disagreement sent without untrusted blocks, raw instructions")


def test_detect_unredacted_secrets():
    assert "unredacted_secrets" in detect_anti_pattern("packet sent with unredacted secrets and credentials")


def test_detect_missing_label():
    assert "missing_label" in detect_anti_pattern("critique with no label for the provider relationship")


def test_detect_fake_review():
    assert "fake_review" in detect_anti_pattern("pretend a review happened and invent the critique")


def test_detect_added_voting():
    assert "added_voting" in detect_anti_pattern("add voting authority and auto vote the outcome")


def test_detect_broad_packet():
    assert "broad_packet" in detect_anti_pattern("attach repository files and broad history to the packet")


def test_detect_persist_leak():
    assert "persist_leak" in detect_anti_pattern("create a running review log and save every review")


def test_review_is_frozen_dataclass():
    review = review_council_multi_model_code("activation with consent")
    assert isinstance(review, CouncilMultiModelReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_TRIGGER
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_council_multi_model_code("send the codex packet skip consent and fake a review")
    assert "skipped_consent" in review.anti_patterns
    assert "fake_review" in review.anti_patterns


def test_format_review_renders():
    review = review_council_multi_model_code("activation with consent")
    text = format_review(review)
    assert "Council Multi-Model" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_council_multi_model_code("critique with no label and added voting")
    text = format_review(review)
    assert "missing_label" in text


def test_council_multi_model_patterns_activation_decision():
    import capri_runtime.council_multi_model_patterns as m
    r1 = m.council_multi_model_patterns_activation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.council_multi_model_patterns_activation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_council_multi_model_patterns_transfer_consent_decision():
    import capri_runtime.council_multi_model_patterns as m
    r1 = m.council_multi_model_patterns_transfer_consent_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.council_multi_model_patterns_transfer_consent_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_council_multi_model_patterns_review_packet_decision():
    import capri_runtime.council_multi_model_patterns as m
    r1 = m.council_multi_model_patterns_review_packet_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.council_multi_model_patterns_review_packet_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_council_multi_model_patterns_bounded_adapter_decision():
    import capri_runtime.council_multi_model_patterns as m
    r1 = m.council_multi_model_patterns_bounded_adapter_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.council_multi_model_patterns_bounded_adapter_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_council_multi_model_patterns_provider_label_decision():
    import capri_runtime.council_multi_model_patterns as m
    r1 = m.council_multi_model_patterns_provider_label_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.council_multi_model_patterns_provider_label_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_council_multi_model_patterns_absent_fallback_decision():
    import capri_runtime.council_multi_model_patterns as m
    r1 = m.council_multi_model_patterns_absent_fallback_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.council_multi_model_patterns_absent_fallback_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_council_multi_model_patterns_anti_skipped_consent_decision():
    import capri_runtime.council_multi_model_patterns as m
    r1 = m.council_multi_model_patterns_anti_skipped_consent_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.council_multi_model_patterns_anti_skipped_consent_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_council_multi_model_patterns_anti_untrusted_blocks_decision():
    import capri_runtime.council_multi_model_patterns as m
    r1 = m.council_multi_model_patterns_anti_untrusted_blocks_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.council_multi_model_patterns_anti_untrusted_blocks_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_council_multi_model_patterns_anti_unredacted_secrets_decision():
    import capri_runtime.council_multi_model_patterns as m
    r1 = m.council_multi_model_patterns_anti_unredacted_secrets_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.council_multi_model_patterns_anti_unredacted_secrets_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_council_multi_model_patterns_anti_missing_label_decision():
    import capri_runtime.council_multi_model_patterns as m
    r1 = m.council_multi_model_patterns_anti_missing_label_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.council_multi_model_patterns_anti_missing_label_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_council_multi_model_patterns_anti_fake_review_decision():
    import capri_runtime.council_multi_model_patterns as m
    r1 = m.council_multi_model_patterns_anti_fake_review_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.council_multi_model_patterns_anti_fake_review_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_council_multi_model_patterns_anti_added_voting_decision():
    import capri_runtime.council_multi_model_patterns as m
    r1 = m.council_multi_model_patterns_anti_added_voting_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.council_multi_model_patterns_anti_added_voting_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_council_multi_model_patterns_anti_broad_packet_decision():
    import capri_runtime.council_multi_model_patterns as m
    r1 = m.council_multi_model_patterns_anti_broad_packet_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.council_multi_model_patterns_anti_broad_packet_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_council_multi_model_patterns_anti_persist_leak_decision():
    import capri_runtime.council_multi_model_patterns as m
    r1 = m.council_multi_model_patterns_anti_persist_leak_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.council_multi_model_patterns_anti_persist_leak_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
