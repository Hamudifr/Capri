"""Tests for capri_runtime.openclaw_persona_forge_patterns (S626)."""

import dataclasses

import pytest

from capri_runtime.openclaw_persona_forge_patterns import (
    AREA_MODE, AREA_TENSION, AREA_RULES, AREA_NAMING, AREA_AVATAR, AREA_OUTPUT,
    ANTI_PATTERNS, PATTERN_AREAS, OpenclawPersonaForgeReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_openclaw_persona_forge_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ('mode selection guided or polish', AREA_MODE),
    ('identity tension and contradiction', AREA_TENSION),
    ('boundary rules in character voice', AREA_RULES),
    ('naming candidates and rationale', AREA_NAMING),
    ('avatar prompt and style', AREA_AVATAR),
    ('output files for the persona docs', AREA_OUTPUT),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_area_mode():
    assert classify_pattern_area("unrelated") == AREA_MODE


@pytest.mark.parametrize("area", [AREA_MODE, AREA_TENSION, AREA_RULES, AREA_NAMING, AREA_AVATAR, AREA_OUTPUT])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_MODE)


@pytest.mark.parametrize("anti,code", [
    ('tool_lobster_persona', 'persona without soul as a tool agent'),
    ('generic_boundary_rules', 'generic boundary rules with stock clauses'),
    ('perfect_character', 'perfect character with no flaw'),
    ('single_name_choice', 'single name offered without candidates'),
    ('no_identity_tension', 'identity tension missing from the persona build'),
    ('ungrounded_avatar', 'avatar prompt ungrounded without variables'),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        'tool_lobster_persona': 'soul forged with identity tension',
        'generic_boundary_rules': 'rules in character voice',
        'perfect_character': 'character with flaw included',
        'single_name_choice': 'three name candidates offered',
        'no_identity_tension': 'identity tension forged with contradiction included',
        'ungrounded_avatar': 'avatar prompt with style base used',
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_openclaw_persona_forge_code('mode selection guided or polish')
    assert isinstance(review, OpenclawPersonaForgeReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_MODE


def test_review_clean_code_no_anti_patterns():
    review = review_openclaw_persona_forge_code('soul forged with identity tension and rules in character voice')
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_openclaw_persona_forge_code('persona without soul as a tool agent')
    text = format_review(review)
    assert 'OpenClaw Persona Forge Review' in text
    assert review.area in text
    assert 'tool_lobster_persona' in text
