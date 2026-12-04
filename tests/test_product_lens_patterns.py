"""Tests for capri_runtime.product_lens_patterns (S630)."""

import dataclasses

import pytest

from capri_runtime.product_lens_patterns import (
    AREA_DIAGNOSTIC, AREA_FOUNDER, AREA_JOURNEY, AREA_PRIORITIZE, AREA_GATE, AREA_HANDOFF,
    ANTI_PATTERNS, PATTERN_AREAS, ProductLensReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_product_lens_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ('product diagnostic and brief', AREA_DIAGNOSTIC),
    ('founder review and pmf signals', AREA_FOUNDER),
    ('user journey audit', AREA_JOURNEY),
    ('feature prioritization with ice', AREA_PRIORITIZE),
    ('go no go gate', AREA_GATE),
    ('handoff to product capability', AREA_HANDOFF),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_area_diagnostic():
    assert classify_pattern_area("unrelated") == AREA_DIAGNOSTIC


@pytest.mark.parametrize("area", [AREA_DIAGNOSTIC, AREA_FOUNDER, AREA_JOURNEY, AREA_PRIORITIZE, AREA_GATE, AREA_HANDOFF])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_DIAGNOSTIC)


@pytest.mark.parametrize("anti,code", [
    ('spec_instead_of_diagnosis', 'implementation spec instead of diagnosis'),
    ('vague_idea_without_brief', 'vague idea without a brief'),
    ('unmeasured_journey', 'onboarding friction not documented'),
    ('priority_by_vibe', 'priority by vibe without ice'),
    ('no_go_go_recommendation', 'decision not made, no go no go call'),
    ('founder_theater', 'founder theater with no actionable next step'),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        'spec_instead_of_diagnosis': 'diagnosis completed and brief produced',
        'vague_idea_without_brief': 'idea converted through a brief produced',
        'unmeasured_journey': 'journey measured and time to value scored',
        'priority_by_vibe': 'features scored by ice',
        'no_go_go_recommendation': 'go no go recommendation included',
        'founder_theater': 'review with a specific next step',
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_product_lens_code('product diagnostic and brief')
    assert isinstance(review, ProductLensReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_DIAGNOSTIC


def test_review_clean_code_no_anti_patterns():
    review = review_product_lens_code('diagnosis completed with brief produced and ice scored')
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_product_lens_code('implementation spec instead of diagnosis')
    text = format_review(review)
    assert 'Product Lens Review' in text
    assert review.area in text
    assert 'spec_instead_of_diagnosis' in text


def test_product_lens_patterns_product_diagnostic_decision():
    import capri_runtime.product_lens_patterns as m
    r1 = m.product_lens_patterns_product_diagnostic_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.product_lens_patterns_product_diagnostic_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_product_lens_patterns_founder_review_decision():
    import capri_runtime.product_lens_patterns as m
    r1 = m.product_lens_patterns_founder_review_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.product_lens_patterns_founder_review_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_product_lens_patterns_journey_audit_decision():
    import capri_runtime.product_lens_patterns as m
    r1 = m.product_lens_patterns_journey_audit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.product_lens_patterns_journey_audit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_product_lens_patterns_feature_prioritization_decision():
    import capri_runtime.product_lens_patterns as m
    r1 = m.product_lens_patterns_feature_prioritization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.product_lens_patterns_feature_prioritization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_product_lens_patterns_go_no_go_decision():
    import capri_runtime.product_lens_patterns as m
    r1 = m.product_lens_patterns_go_no_go_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.product_lens_patterns_go_no_go_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_product_lens_patterns_handoff_decision():
    import capri_runtime.product_lens_patterns as m
    r1 = m.product_lens_patterns_handoff_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.product_lens_patterns_handoff_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_product_lens_patterns_anti_spec_instead_of_diagnosis_decision():
    import capri_runtime.product_lens_patterns as m
    r1 = m.product_lens_patterns_anti_spec_instead_of_diagnosis_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.product_lens_patterns_anti_spec_instead_of_diagnosis_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_product_lens_patterns_anti_vague_idea_without_brief_decision():
    import capri_runtime.product_lens_patterns as m
    r1 = m.product_lens_patterns_anti_vague_idea_without_brief_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.product_lens_patterns_anti_vague_idea_without_brief_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_product_lens_patterns_anti_unmeasured_journey_decision():
    import capri_runtime.product_lens_patterns as m
    r1 = m.product_lens_patterns_anti_unmeasured_journey_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.product_lens_patterns_anti_unmeasured_journey_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_product_lens_patterns_anti_priority_by_vibe_decision():
    import capri_runtime.product_lens_patterns as m
    r1 = m.product_lens_patterns_anti_priority_by_vibe_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.product_lens_patterns_anti_priority_by_vibe_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_product_lens_patterns_anti_no_go_go_recommendation_decision():
    import capri_runtime.product_lens_patterns as m
    r1 = m.product_lens_patterns_anti_no_go_go_recommendation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.product_lens_patterns_anti_no_go_go_recommendation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_product_lens_patterns_anti_founder_theater_decision():
    import capri_runtime.product_lens_patterns as m
    r1 = m.product_lens_patterns_anti_founder_theater_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.product_lens_patterns_anti_founder_theater_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
