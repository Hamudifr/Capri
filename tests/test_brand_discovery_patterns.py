"""Tests for capri_runtime.brand_discovery_patterns (S566)."""

import dataclasses

import pytest

from capri_runtime.brand_discovery_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_AUDIENCE, AREA_NARRATIVE, AREA_PERSONALITY,
    AREA_POSITIONING, AREA_PURPOSE, AREA_SYNTHESIS, AREA_TENSION, AREA_VOICE,
    BrandDiscoveryReview, classify_pattern_area, detect_anti_pattern, format_review,
    review_brand_discovery_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 8
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("purpose why golden circle", AREA_PURPOSE),
    ("positioning moore template", AREA_POSITIONING),
    ("audience niche icp", AREA_AUDIENCE),
    ("personality archetype", AREA_PERSONALITY),
    ("voice tone guidelines", AREA_VOICE),
    ("narrative story trueline", AREA_NARRATIVE),
    ("founder tension studio brand", AREA_TENSION),
    ("master brandbook synthesis", AREA_SYNTHESIS),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_purpose():
    assert classify_pattern_area("unrelated") == AREA_PURPOSE


@pytest.mark.parametrize("area", [AREA_AUDIENCE, AREA_NARRATIVE, AREA_PERSONALITY, AREA_POSITIONING, AREA_PURPOSE, AREA_SYNTHESIS, AREA_TENSION, AREA_VOICE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_PURPOSE)


@pytest.mark.parametrize("anti,code", [
    ("question_list", "present list questions at once"),
    ("silent_topic_switch", "switch topic no close"),
    ("no_laddering", "no laddering for why"),
    ("no_five_whys", "five whys skipped"),
    ("thin_answer_accepted", "thin answer accepted"),
    ("no_checkpoint", "no checkpoint state written"),
    ("synthesis_skipped", "synthesis skipped"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "question_list": "one question at a time",
        "silent_topic_switch": "thread closed before move",
        "no_laddering": "laddering applied for core value",
        "no_five_whys": "five whys applied to belief",
        "thin_answer_accepted": "concrete example requested for vague answer",
        "no_checkpoint": "checkpoint saved to state",
        "synthesis_skipped": "brandbook written from synthesis",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_brand_discovery_code("purpose why golden circle")
    assert isinstance(review, BrandDiscoveryReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_SYNTHESIS


def test_review_clean_code_no_anti_patterns():
    review = review_brand_discovery_code("one question at a time")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_brand_discovery_code("five whys skipped")
    text = format_review(review)
    assert "Brand Discovery Review" in text
    assert review.area in text
    assert "no_five_whys" in text


def test_brand_discovery_patterns_purpose_why_decision():
    import capri_runtime.brand_discovery_patterns as m
    r1 = m.brand_discovery_patterns_purpose_why_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brand_discovery_patterns_purpose_why_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brand_discovery_patterns_positioning_decision():
    import capri_runtime.brand_discovery_patterns as m
    r1 = m.brand_discovery_patterns_positioning_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brand_discovery_patterns_positioning_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brand_discovery_patterns_audience_niche_decision():
    import capri_runtime.brand_discovery_patterns as m
    r1 = m.brand_discovery_patterns_audience_niche_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brand_discovery_patterns_audience_niche_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brand_discovery_patterns_personality_archetype_decision():
    import capri_runtime.brand_discovery_patterns as m
    r1 = m.brand_discovery_patterns_personality_archetype_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brand_discovery_patterns_personality_archetype_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brand_discovery_patterns_voice_tone_decision():
    import capri_runtime.brand_discovery_patterns as m
    r1 = m.brand_discovery_patterns_voice_tone_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brand_discovery_patterns_voice_tone_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brand_discovery_patterns_narrative_story_decision():
    import capri_runtime.brand_discovery_patterns as m
    r1 = m.brand_discovery_patterns_narrative_story_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brand_discovery_patterns_narrative_story_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brand_discovery_patterns_founder_tension_decision():
    import capri_runtime.brand_discovery_patterns as m
    r1 = m.brand_discovery_patterns_founder_tension_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brand_discovery_patterns_founder_tension_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brand_discovery_patterns_master_synthesis_decision():
    import capri_runtime.brand_discovery_patterns as m
    r1 = m.brand_discovery_patterns_master_synthesis_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brand_discovery_patterns_master_synthesis_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brand_discovery_patterns_anti_question_list_decision():
    import capri_runtime.brand_discovery_patterns as m
    r1 = m.brand_discovery_patterns_anti_question_list_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brand_discovery_patterns_anti_question_list_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brand_discovery_patterns_anti_silent_topic_switch_decision():
    import capri_runtime.brand_discovery_patterns as m
    r1 = m.brand_discovery_patterns_anti_silent_topic_switch_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brand_discovery_patterns_anti_silent_topic_switch_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brand_discovery_patterns_anti_no_laddering_decision():
    import capri_runtime.brand_discovery_patterns as m
    r1 = m.brand_discovery_patterns_anti_no_laddering_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brand_discovery_patterns_anti_no_laddering_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brand_discovery_patterns_anti_no_five_whys_decision():
    import capri_runtime.brand_discovery_patterns as m
    r1 = m.brand_discovery_patterns_anti_no_five_whys_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brand_discovery_patterns_anti_no_five_whys_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brand_discovery_patterns_anti_thin_answer_accepted_decision():
    import capri_runtime.brand_discovery_patterns as m
    r1 = m.brand_discovery_patterns_anti_thin_answer_accepted_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brand_discovery_patterns_anti_thin_answer_accepted_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brand_discovery_patterns_anti_no_checkpoint_decision():
    import capri_runtime.brand_discovery_patterns as m
    r1 = m.brand_discovery_patterns_anti_no_checkpoint_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brand_discovery_patterns_anti_no_checkpoint_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_brand_discovery_patterns_anti_synthesis_skipped_decision():
    import capri_runtime.brand_discovery_patterns as m
    r1 = m.brand_discovery_patterns_anti_synthesis_skipped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brand_discovery_patterns_anti_synthesis_skipped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
