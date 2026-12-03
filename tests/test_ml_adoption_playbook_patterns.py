"""Tests for capri_runtime.ml_adoption_playbook_patterns (S623)."""

import dataclasses

import pytest

from capri_runtime.ml_adoption_playbook_patterns import (
    AREA_FRAMING, AREA_DATA, AREA_ARCH, AREA_MODEL, AREA_HANDOFF, AREA_WORKFLOW,
    ANTI_PATTERNS, PATTERN_AREAS, MlAdoptionPlaybookReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_ml_adoption_playbook_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ('framing the metric and mistake budget', AREA_FRAMING),
    ('data split and leakage contract', AREA_DATA),
    ('decoupling architecture and api boundary', AREA_ARCH),
    ('model training and baseline reproducibility', AREA_MODEL),
    ('mlops handoff and experiment tracking', AREA_HANDOFF),
    ('agent workflow clarify order and draft', AREA_WORKFLOW),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_area_framing():
    assert classify_pattern_area("unrelated") == AREA_FRAMING


@pytest.mark.parametrize("area", [AREA_FRAMING, AREA_DATA, AREA_ARCH, AREA_MODEL, AREA_HANDOFF, AREA_WORKFLOW])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_FRAMING)


@pytest.mark.parametrize("anti,code", [
    ('heuristic_skipped', 'heuristic skipped, simple solution ignored'),
    ('leakage_unchecked', 'leakage not checked in the data split'),
    ('tight_coupling', 'tightly coupled inference embedded in business logic'),
    ('pseudocode_only', 'pseudocode only as the scaffold'),
    ('no_evaluation_script', 'model accepted without any eval baseline'),
    ('skip_clarification', 'skip clarifying questions in phase 1'),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        'heuristic_skipped': 'heuristic checked and rule based tried',
        'leakage_unchecked': 'leakage prevented with split checked',
        'tight_coupling': 'decoupled with api boundary',
        'pseudocode_only': 'runnable code that runs and is tested',
        'no_evaluation_script': 'evaluation script with baseline comparison',
        'skip_clarification': 'clarifying questions asked and phase 1 completed',
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_ml_adoption_playbook_code('framing the metric and mistake budget')
    assert isinstance(review, MlAdoptionPlaybookReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_FRAMING


def test_review_clean_code_no_anti_patterns():
    review = review_ml_adoption_playbook_code('heuristic checked with leakage prevented and decoupled api boundary')
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_ml_adoption_playbook_code('heuristic skipped, simple solution ignored')
    text = format_review(review)
    assert 'ML Adoption Playbook Review' in text
    assert review.area in text
    assert 'heuristic_skipped' in text
