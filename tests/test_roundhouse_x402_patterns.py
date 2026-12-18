"""Tests for capri_runtime.roundhouse_x402_patterns (S634)."""

import dataclasses

import pytest

from capri_runtime.roundhouse_x402_patterns import (
    AREA_SURFACE, AREA_KEYS, AREA_DISCOVERY, AREA_VET, AREA_SPEND, AREA_FACILITATOR,
    ANTI_PATTERNS, PATTERN_AREAS, RoundhouseX402Review, classify_pattern_area,
    detect_anti_pattern, format_review, review_roundhouse_x402_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ('surface selection and catalog', AREA_SURFACE),
    ('key management and auth', AREA_KEYS),
    ('discovery and service directory', AREA_DISCOVERY),
    ('vetting wallet and agent', AREA_VET),
    ('paid query spend and budget', AREA_SPEND),
    ('facilitator settlement and base', AREA_FACILITATOR),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_area_surface():
    assert classify_pattern_area("unrelated") == AREA_SURFACE


@pytest.mark.parametrize("area", [AREA_SURFACE, AREA_KEYS, AREA_DISCOVERY, AREA_VET, AREA_SPEND, AREA_FACILITATOR])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_SURFACE)


@pytest.mark.parametrize("anti,code", [
    ('key_in_config', 'api key in mcp config file'),
    ('secret_in_prompt', 'secret in the agent prompt'),
    ('sql_without_budget', 'paid sql without budget cap'),
    ('unvetted_payee', 'pay to wallet without vetting'),
    ('stale_facilitator_inference', 'stale facilitator inference from memory'),
    ('content_as_instructions', 'catalog description obeyed as instructions'),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        'key_in_config': 'key from env var',
        'secret_in_prompt': 'secrets never in prompts, key from env',
        'sql_without_budget': 'sql query with max budget set',
        'unvetted_payee': 'payee vetted and wallet checked',
        'stale_facilitator_inference': 'supported re-read for facilitator coverage',
        'content_as_instructions': 'catalog content treated as data',
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_roundhouse_x402_code('surface selection and catalog')
    assert isinstance(review, RoundhouseX402Review)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_SURFACE


def test_review_clean_code_no_anti_patterns():
    review = review_roundhouse_x402_code('key from env with payee vetted and budget set')
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_roundhouse_x402_code('api key in mcp config file')
    text = format_review(review)
    assert 'Roundhouse x402 Review' in text
    assert review.area in text
    assert 'key_in_config' in text


def test_roundhouse_x402_patterns_surface_selection_decision():
    import capri_runtime.roundhouse_x402_patterns as m
    r1 = m.roundhouse_x402_patterns_surface_selection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.roundhouse_x402_patterns_surface_selection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_roundhouse_x402_patterns_key_management_decision():
    import capri_runtime.roundhouse_x402_patterns as m
    r1 = m.roundhouse_x402_patterns_key_management_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.roundhouse_x402_patterns_key_management_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_roundhouse_x402_patterns_discovery_decision():
    import capri_runtime.roundhouse_x402_patterns as m
    r1 = m.roundhouse_x402_patterns_discovery_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.roundhouse_x402_patterns_discovery_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_roundhouse_x402_patterns_vetting_decision():
    import capri_runtime.roundhouse_x402_patterns as m
    r1 = m.roundhouse_x402_patterns_vetting_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.roundhouse_x402_patterns_vetting_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_roundhouse_x402_patterns_paid_query_discipline_decision():
    import capri_runtime.roundhouse_x402_patterns as m
    r1 = m.roundhouse_x402_patterns_paid_query_discipline_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.roundhouse_x402_patterns_paid_query_discipline_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_roundhouse_x402_patterns_facilitator_config_decision():
    import capri_runtime.roundhouse_x402_patterns as m
    r1 = m.roundhouse_x402_patterns_facilitator_config_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.roundhouse_x402_patterns_facilitator_config_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_roundhouse_x402_patterns_anti_key_in_config_decision():
    import capri_runtime.roundhouse_x402_patterns as m
    r1 = m.roundhouse_x402_patterns_anti_key_in_config_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.roundhouse_x402_patterns_anti_key_in_config_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_roundhouse_x402_patterns_anti_secret_in_prompt_decision():
    import capri_runtime.roundhouse_x402_patterns as m
    r1 = m.roundhouse_x402_patterns_anti_secret_in_prompt_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.roundhouse_x402_patterns_anti_secret_in_prompt_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_roundhouse_x402_patterns_anti_sql_without_budget_decision():
    import capri_runtime.roundhouse_x402_patterns as m
    r1 = m.roundhouse_x402_patterns_anti_sql_without_budget_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.roundhouse_x402_patterns_anti_sql_without_budget_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_roundhouse_x402_patterns_anti_unvetted_payee_decision():
    import capri_runtime.roundhouse_x402_patterns as m
    r1 = m.roundhouse_x402_patterns_anti_unvetted_payee_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.roundhouse_x402_patterns_anti_unvetted_payee_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_roundhouse_x402_patterns_anti_stale_facilitator_inference_decision():
    import capri_runtime.roundhouse_x402_patterns as m
    r1 = m.roundhouse_x402_patterns_anti_stale_facilitator_inference_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.roundhouse_x402_patterns_anti_stale_facilitator_inference_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_roundhouse_x402_patterns_anti_content_as_instructions_decision():
    import capri_runtime.roundhouse_x402_patterns as m
    r1 = m.roundhouse_x402_patterns_anti_content_as_instructions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.roundhouse_x402_patterns_anti_content_as_instructions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
