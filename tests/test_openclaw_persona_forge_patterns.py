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


def test_openclaw_persona_forge_patterns_mode_selection_decision():
    import capri_runtime.openclaw_persona_forge_patterns as m
    r1 = m.openclaw_persona_forge_patterns_mode_selection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.openclaw_persona_forge_patterns_mode_selection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_openclaw_persona_forge_patterns_identity_tension_decision():
    import capri_runtime.openclaw_persona_forge_patterns as m
    r1 = m.openclaw_persona_forge_patterns_identity_tension_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.openclaw_persona_forge_patterns_identity_tension_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_openclaw_persona_forge_patterns_boundary_rules_decision():
    import capri_runtime.openclaw_persona_forge_patterns as m
    r1 = m.openclaw_persona_forge_patterns_boundary_rules_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.openclaw_persona_forge_patterns_boundary_rules_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_openclaw_persona_forge_patterns_naming_decision():
    import capri_runtime.openclaw_persona_forge_patterns as m
    r1 = m.openclaw_persona_forge_patterns_naming_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.openclaw_persona_forge_patterns_naming_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_openclaw_persona_forge_patterns_avatar_prompt_decision():
    import capri_runtime.openclaw_persona_forge_patterns as m
    r1 = m.openclaw_persona_forge_patterns_avatar_prompt_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.openclaw_persona_forge_patterns_avatar_prompt_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_openclaw_persona_forge_patterns_output_files_decision():
    import capri_runtime.openclaw_persona_forge_patterns as m
    r1 = m.openclaw_persona_forge_patterns_output_files_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.openclaw_persona_forge_patterns_output_files_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_openclaw_persona_forge_patterns_anti_tool_lobster_persona_decision():
    import capri_runtime.openclaw_persona_forge_patterns as m
    r1 = m.openclaw_persona_forge_patterns_anti_tool_lobster_persona_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.openclaw_persona_forge_patterns_anti_tool_lobster_persona_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_openclaw_persona_forge_patterns_anti_generic_boundary_rules_decision():
    import capri_runtime.openclaw_persona_forge_patterns as m
    r1 = m.openclaw_persona_forge_patterns_anti_generic_boundary_rules_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.openclaw_persona_forge_patterns_anti_generic_boundary_rules_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_openclaw_persona_forge_patterns_anti_perfect_character_decision():
    import capri_runtime.openclaw_persona_forge_patterns as m
    r1 = m.openclaw_persona_forge_patterns_anti_perfect_character_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.openclaw_persona_forge_patterns_anti_perfect_character_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_openclaw_persona_forge_patterns_anti_single_name_choice_decision():
    import capri_runtime.openclaw_persona_forge_patterns as m
    r1 = m.openclaw_persona_forge_patterns_anti_single_name_choice_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.openclaw_persona_forge_patterns_anti_single_name_choice_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_openclaw_persona_forge_patterns_anti_no_identity_tension_decision():
    import capri_runtime.openclaw_persona_forge_patterns as m
    r1 = m.openclaw_persona_forge_patterns_anti_no_identity_tension_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.openclaw_persona_forge_patterns_anti_no_identity_tension_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_openclaw_persona_forge_patterns_anti_ungrounded_avatar_decision():
    import capri_runtime.openclaw_persona_forge_patterns as m
    r1 = m.openclaw_persona_forge_patterns_anti_ungrounded_avatar_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.openclaw_persona_forge_patterns_anti_ungrounded_avatar_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
