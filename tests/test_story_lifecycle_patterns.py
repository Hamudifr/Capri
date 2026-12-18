"""Tests for capri_runtime.story_lifecycle_patterns (S639)."""

import dataclasses

import pytest

from capri_runtime.story_lifecycle_patterns import (
    AREA_STAGES, AREA_DRAFT, AREA_STYLEFRAME, AREA_POC, AREA_PILOT, AREA_GATES,
    ANTI_PATTERNS, PATTERN_AREAS, StoryLifecycleReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_story_lifecycle_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ('stage sequence and workflow order', AREA_STAGES),
    ('first draft and narrative', AREA_DRAFT),
    ('styleframe design and typography', AREA_STYLEFRAME),
    ('proof of concept and poc', AREA_POC),
    ('complete pilot deliverable', AREA_PILOT),
    ('verification gate and lore runtime binding', AREA_GATES),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_area_stages():
    assert classify_pattern_area("unrelated") == AREA_STAGES


@pytest.mark.parametrize("area", [AREA_STAGES, AREA_DRAFT, AREA_STYLEFRAME, AREA_POC, AREA_PILOT, AREA_GATES])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_STAGES)


@pytest.mark.parametrize("anti,code", [
    ('pilot_from_draft', 'pilot produced from the first draft'),
    ('styleframes_skipped', 'styleframes skipped, typography defined mid animation'),
    ('poc_skipped', 'proof of concept skipped before production'),
    ('scope_creep', 'scope creep with sequence out of order'),
    ('lore_runtime_missing', 'lore runtime missing, continuity binding skipped'),
    ('unverified_advance', 'advance without verification at the gate'),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        'pilot_from_draft': 'pilot produced after a proof of concept',
        'styleframes_skipped': 'styleframes designed with typography defined first',
        'poc_skipped': 'proof of concept produced before production',
        'scope_creep': 'scope reviewed and bounded',
        'lore_runtime_missing': 'lore runtime bound with world state reused',
        'unverified_advance': 'gate passed with verification done',
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_story_lifecycle_code('stage sequence and workflow order')
    assert isinstance(review, StoryLifecycleReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_STAGES


def test_review_clean_code_no_anti_patterns():
    review = review_story_lifecycle_code('pilot after proof of concept with verification passed')
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_story_lifecycle_code('pilot produced from the first draft')
    text = format_review(review)
    assert 'Story Lifecycle Review' in text
    assert review.area in text
    assert 'pilot_from_draft' in text


def test_story_lifecycle_patterns_stage_sequence_decision():
    import capri_runtime.story_lifecycle_patterns as m
    r1 = m.story_lifecycle_patterns_stage_sequence_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.story_lifecycle_patterns_stage_sequence_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_story_lifecycle_patterns_first_draft_decision():
    import capri_runtime.story_lifecycle_patterns as m
    r1 = m.story_lifecycle_patterns_first_draft_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.story_lifecycle_patterns_first_draft_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_story_lifecycle_patterns_styleframe_design_decision():
    import capri_runtime.story_lifecycle_patterns as m
    r1 = m.story_lifecycle_patterns_styleframe_design_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.story_lifecycle_patterns_styleframe_design_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_story_lifecycle_patterns_proof_of_concept_decision():
    import capri_runtime.story_lifecycle_patterns as m
    r1 = m.story_lifecycle_patterns_proof_of_concept_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.story_lifecycle_patterns_proof_of_concept_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_story_lifecycle_patterns_complete_pilot_decision():
    import capri_runtime.story_lifecycle_patterns as m
    r1 = m.story_lifecycle_patterns_complete_pilot_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.story_lifecycle_patterns_complete_pilot_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_story_lifecycle_patterns_stage_gates_lore_decision():
    import capri_runtime.story_lifecycle_patterns as m
    r1 = m.story_lifecycle_patterns_stage_gates_lore_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.story_lifecycle_patterns_stage_gates_lore_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_story_lifecycle_patterns_anti_pilot_from_draft_decision():
    import capri_runtime.story_lifecycle_patterns as m
    r1 = m.story_lifecycle_patterns_anti_pilot_from_draft_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.story_lifecycle_patterns_anti_pilot_from_draft_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_story_lifecycle_patterns_anti_styleframes_skipped_decision():
    import capri_runtime.story_lifecycle_patterns as m
    r1 = m.story_lifecycle_patterns_anti_styleframes_skipped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.story_lifecycle_patterns_anti_styleframes_skipped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_story_lifecycle_patterns_anti_poc_skipped_decision():
    import capri_runtime.story_lifecycle_patterns as m
    r1 = m.story_lifecycle_patterns_anti_poc_skipped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.story_lifecycle_patterns_anti_poc_skipped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_story_lifecycle_patterns_anti_scope_creep_decision():
    import capri_runtime.story_lifecycle_patterns as m
    r1 = m.story_lifecycle_patterns_anti_scope_creep_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.story_lifecycle_patterns_anti_scope_creep_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_story_lifecycle_patterns_anti_lore_runtime_missing_decision():
    import capri_runtime.story_lifecycle_patterns as m
    r1 = m.story_lifecycle_patterns_anti_lore_runtime_missing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.story_lifecycle_patterns_anti_lore_runtime_missing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_story_lifecycle_patterns_anti_unverified_advance_decision():
    import capri_runtime.story_lifecycle_patterns as m
    r1 = m.story_lifecycle_patterns_anti_unverified_advance_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.story_lifecycle_patterns_anti_unverified_advance_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
