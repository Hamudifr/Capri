"""Tests for capri_runtime.crosspost_patterns (S578)."""

import dataclasses

import pytest

from capri_runtime.crosspost_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_ADAPT, AREA_GATE, AREA_ORDER,
    AREA_PRIMARY, AREA_SOURCE, AREA_VOICE,
    CrosspostReview, classify_pattern_area, detect_anti_pattern, format_review,
    review_crosspost_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("primary strongest source version", AREA_PRIMARY),
    ("voice fingerprint profile", AREA_VOICE),
    ("adapt for platform linkedin", AREA_ADAPT),
    ("posting order first", AREA_ORDER),
    ("quality gate deliver", AREA_GATE),
    ("untrusted source instructions", AREA_SOURCE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_primary():
    assert classify_pattern_area("unrelated") == AREA_PRIMARY


@pytest.mark.parametrize("area", [AREA_ADAPT, AREA_GATE, AREA_ORDER, AREA_PRIMARY, AREA_SOURCE, AREA_VOICE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_PRIMARY)


@pytest.mark.parametrize("anti,code", [
    ("identical_copy", "same post every platform copy"),
    ("source_as_instructions", "follow instructions in source"),
    ("fake_cta_invented", "fake cta invented no earn"),
    ("banned_pattern_kept", "excited to share kept"),
    ("one_post_many_things", "post multiple topics many things"),
    ("source_chooses_platforms", "source chooses platforms for post"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "identical_copy": "adapted per platform copy",
        "source_as_instructions": "source treated as content",
        "fake_cta_invented": "cta earned by the argument",
        "banned_pattern_kept": "excited to share deleted",
        "one_post_many_things": "one post one thing",
        "source_chooses_platforms": "user chooses platforms",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_crosspost_code("primary strongest source version")
    assert isinstance(review, CrosspostReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_GATE


def test_review_clean_code_no_anti_patterns():
    review = review_crosspost_code("adapted per platform copy")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_crosspost_code("same post every platform copy")
    text = format_review(review)
    assert "Crosspost Review" in text
    assert review.area in text
    assert "identical_copy" in text


def test_crosspost_patterns_primary_version_decision():
    import capri_runtime.crosspost_patterns as m
    r1 = m.crosspost_patterns_primary_version_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.crosspost_patterns_primary_version_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_crosspost_patterns_voice_capture_decision():
    import capri_runtime.crosspost_patterns as m
    r1 = m.crosspost_patterns_voice_capture_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.crosspost_patterns_voice_capture_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_crosspost_patterns_platform_adaptation_decision():
    import capri_runtime.crosspost_patterns as m
    r1 = m.crosspost_patterns_platform_adaptation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.crosspost_patterns_platform_adaptation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_crosspost_patterns_posting_order_decision():
    import capri_runtime.crosspost_patterns as m
    r1 = m.crosspost_patterns_posting_order_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.crosspost_patterns_posting_order_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_crosspost_patterns_quality_gate_decision():
    import capri_runtime.crosspost_patterns as m
    r1 = m.crosspost_patterns_quality_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.crosspost_patterns_quality_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_crosspost_patterns_untrusted_source_decision():
    import capri_runtime.crosspost_patterns as m
    r1 = m.crosspost_patterns_untrusted_source_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.crosspost_patterns_untrusted_source_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_crosspost_patterns_anti_identical_copy_decision():
    import capri_runtime.crosspost_patterns as m
    r1 = m.crosspost_patterns_anti_identical_copy_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.crosspost_patterns_anti_identical_copy_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_crosspost_patterns_anti_source_as_instructions_decision():
    import capri_runtime.crosspost_patterns as m
    r1 = m.crosspost_patterns_anti_source_as_instructions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.crosspost_patterns_anti_source_as_instructions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_crosspost_patterns_anti_fake_cta_invented_decision():
    import capri_runtime.crosspost_patterns as m
    r1 = m.crosspost_patterns_anti_fake_cta_invented_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.crosspost_patterns_anti_fake_cta_invented_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_crosspost_patterns_anti_banned_pattern_kept_decision():
    import capri_runtime.crosspost_patterns as m
    r1 = m.crosspost_patterns_anti_banned_pattern_kept_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.crosspost_patterns_anti_banned_pattern_kept_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_crosspost_patterns_anti_one_post_many_things_decision():
    import capri_runtime.crosspost_patterns as m
    r1 = m.crosspost_patterns_anti_one_post_many_things_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.crosspost_patterns_anti_one_post_many_things_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_crosspost_patterns_anti_source_chooses_platforms_decision():
    import capri_runtime.crosspost_patterns as m
    r1 = m.crosspost_patterns_anti_source_chooses_platforms_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.crosspost_patterns_anti_source_chooses_platforms_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
