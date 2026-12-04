"""Tests for capri_runtime.brand_voice_patterns (S567)."""

import dataclasses

import pytest

from capri_runtime.brand_voice_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_BAN, AREA_COLLECT, AREA_EXTRACT,
    AREA_PROFILE, AREA_REUSE, AREA_SOURCE,
    BrandVoiceReview, classify_pattern_area, detect_anti_pattern, format_review,
    review_brand_voice_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("source priority material", AREA_SOURCE),
    ("collect sample workflow", AREA_COLLECT),
    ("extract rhythm sentence", AREA_EXTRACT),
    ("voice profile output contract", AREA_PROFILE),
    ("hard ban delete", AREA_BAN),
    ("downstream reuse session", AREA_REUSE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_source():
    assert classify_pattern_area("unrelated") == AREA_SOURCE


@pytest.mark.parametrize("area", [AREA_BAN, AREA_COLLECT, AREA_EXTRACT, AREA_PROFILE, AREA_REUSE, AREA_SOURCE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_SOURCE)


@pytest.mark.parametrize("anti,code", [
    ("generic_exemplars", "generic exemplar source used"),
    ("profile_not_reused", "profile not reused downstream"),
    ("banned_tropes_kept", "excited to share kept in profile"),
    ("profile_too_long", "profile too long for context"),
    ("voice_rederived", "voice rederived every time"),
    ("repo_fingerprint", "repo tracked voice fingerprint committed"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "generic_exemplars": "real source material used",
        "profile_not_reused": "profile reused downstream",
        "banned_tropes_kept": "excited to share deleted and rewritten",
        "profile_too_long": "profile short and compact",
        "voice_rederived": "profile reused for voice",
        "repo_fingerprint": "voice fingerprint in workspace location",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_brand_voice_code("source priority material")
    assert isinstance(review, BrandVoiceReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_BAN


def test_review_clean_code_no_anti_patterns():
    review = review_brand_voice_code("real source material used")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_brand_voice_code("profile too long for context")
    text = format_review(review)
    assert "Brand Voice Review" in text
    assert review.area in text
    assert "profile_too_long" in text


def test_brand_voice_patterns_source_priority_decision():
    import capri_runtime.brand_voice_patterns as m
    r1 = m.brand_voice_patterns_source_priority_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brand_voice_patterns_source_priority_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brand_voice_patterns_collection_workflow_decision():
    import capri_runtime.brand_voice_patterns as m
    r1 = m.brand_voice_patterns_collection_workflow_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brand_voice_patterns_collection_workflow_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brand_voice_patterns_profile_extraction_decision():
    import capri_runtime.brand_voice_patterns as m
    r1 = m.brand_voice_patterns_profile_extraction_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brand_voice_patterns_profile_extraction_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brand_voice_patterns_voice_profile_decision():
    import capri_runtime.brand_voice_patterns as m
    r1 = m.brand_voice_patterns_voice_profile_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brand_voice_patterns_voice_profile_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brand_voice_patterns_hard_bans_decision():
    import capri_runtime.brand_voice_patterns as m
    r1 = m.brand_voice_patterns_hard_bans_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brand_voice_patterns_hard_bans_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brand_voice_patterns_downstream_reuse_decision():
    import capri_runtime.brand_voice_patterns as m
    r1 = m.brand_voice_patterns_downstream_reuse_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brand_voice_patterns_downstream_reuse_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brand_voice_patterns_anti_generic_exemplars_decision():
    import capri_runtime.brand_voice_patterns as m
    r1 = m.brand_voice_patterns_anti_generic_exemplars_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brand_voice_patterns_anti_generic_exemplars_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brand_voice_patterns_anti_profile_not_reused_decision():
    import capri_runtime.brand_voice_patterns as m
    r1 = m.brand_voice_patterns_anti_profile_not_reused_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brand_voice_patterns_anti_profile_not_reused_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brand_voice_patterns_anti_banned_tropes_kept_decision():
    import capri_runtime.brand_voice_patterns as m
    r1 = m.brand_voice_patterns_anti_banned_tropes_kept_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brand_voice_patterns_anti_banned_tropes_kept_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brand_voice_patterns_anti_profile_too_long_decision():
    import capri_runtime.brand_voice_patterns as m
    r1 = m.brand_voice_patterns_anti_profile_too_long_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brand_voice_patterns_anti_profile_too_long_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brand_voice_patterns_anti_voice_rederived_decision():
    import capri_runtime.brand_voice_patterns as m
    r1 = m.brand_voice_patterns_anti_voice_rederived_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brand_voice_patterns_anti_voice_rederived_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brand_voice_patterns_anti_repo_fingerprint_decision():
    import capri_runtime.brand_voice_patterns as m
    r1 = m.brand_voice_patterns_anti_repo_fingerprint_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brand_voice_patterns_anti_repo_fingerprint_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
