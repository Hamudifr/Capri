"""Tests for capri_runtime.osint_investigation_patterns (S627)."""

import dataclasses

import pytest

from capri_runtime.osint_investigation_patterns import (
    AREA_QUESTION, AREA_ORIGINALS, AREA_TEST, AREA_STRATEGY, AREA_LINEAGE, AREA_CONVERGE,
    ANTI_PATTERNS, PATTERN_AREAS, OsintInvestigationReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_osint_investigation_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ('question and scope definition', AREA_QUESTION),
    ('original evidence and hypothesis ledger', AREA_ORIGINALS),
    ('decisive test and falsifier', AREA_TEST),
    ('strategy change when evidence stalls', AREA_STRATEGY),
    ('lineage and fidelity tracking', AREA_LINEAGE),
    ('convergence, reopen, and provisional answer', AREA_CONVERGE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_area_question():
    assert classify_pattern_area("unrelated") == AREA_QUESTION


@pytest.mark.parametrize("area", [AREA_QUESTION, AREA_ORIGINALS, AREA_TEST, AREA_STRATEGY, AREA_LINEAGE, AREA_CONVERGE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_QUESTION)


@pytest.mark.parametrize("anti,code", [
    ('theory_from_first_clue', 'theory built around the first clue without test'),
    ('mirror_counting', 'mirror reposts counted as corroboration'),
    ('repeated_searches', 'repeat searches without change in evidence'),
    ('tool_success_as_proof', 'tool success treated as proof'),
    ('confidence_spillover', 'location confidence spills onto date claim'),
    ('hidden_contradictions', 'contradiction hidden from the report'),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        'theory_from_first_clue': 'clue tested with a falsifier run',
        'mirror_counting': 'reposts separated by lineage with independent mechanisms',
        'repeated_searches': 'searches stopped once evidence changed',
        'tool_success_as_proof': 'tool result verified before use',
        'confidence_spillover': 'claims separated and temporal claim checked',
        'hidden_contradictions': 'contradiction reported in the report',
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_osint_investigation_code('question and scope definition')
    assert isinstance(review, OsintInvestigationReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_QUESTION


def test_review_clean_code_no_anti_patterns():
    review = review_osint_investigation_code('the clue is tested with a falsifier before theory')
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_osint_investigation_code('theory built around the first clue without test')
    text = format_review(review)
    assert 'OSINT Investigation Review' in text
    assert review.area in text
    assert 'theory_from_first_clue' in text


def test_osint_investigation_patterns_question_definition_decision():
    import capri_runtime.osint_investigation_patterns as m
    r1 = m.osint_investigation_patterns_question_definition_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.osint_investigation_patterns_question_definition_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_osint_investigation_patterns_originals_vs_hypotheses_decision():
    import capri_runtime.osint_investigation_patterns as m
    r1 = m.osint_investigation_patterns_originals_vs_hypotheses_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.osint_investigation_patterns_originals_vs_hypotheses_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_osint_investigation_patterns_decisive_test_decision():
    import capri_runtime.osint_investigation_patterns as m
    r1 = m.osint_investigation_patterns_decisive_test_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.osint_investigation_patterns_decisive_test_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_osint_investigation_patterns_strategy_change_decision():
    import capri_runtime.osint_investigation_patterns as m
    r1 = m.osint_investigation_patterns_strategy_change_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.osint_investigation_patterns_strategy_change_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_osint_investigation_patterns_lineage_verification_decision():
    import capri_runtime.osint_investigation_patterns as m
    r1 = m.osint_investigation_patterns_lineage_verification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.osint_investigation_patterns_lineage_verification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_osint_investigation_patterns_convergence_stop_decision():
    import capri_runtime.osint_investigation_patterns as m
    r1 = m.osint_investigation_patterns_convergence_stop_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.osint_investigation_patterns_convergence_stop_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_osint_investigation_patterns_anti_theory_from_first_clue_decision():
    import capri_runtime.osint_investigation_patterns as m
    r1 = m.osint_investigation_patterns_anti_theory_from_first_clue_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.osint_investigation_patterns_anti_theory_from_first_clue_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_osint_investigation_patterns_anti_mirror_counting_decision():
    import capri_runtime.osint_investigation_patterns as m
    r1 = m.osint_investigation_patterns_anti_mirror_counting_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.osint_investigation_patterns_anti_mirror_counting_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_osint_investigation_patterns_anti_repeated_searches_decision():
    import capri_runtime.osint_investigation_patterns as m
    r1 = m.osint_investigation_patterns_anti_repeated_searches_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.osint_investigation_patterns_anti_repeated_searches_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_osint_investigation_patterns_anti_tool_success_as_proof_decision():
    import capri_runtime.osint_investigation_patterns as m
    r1 = m.osint_investigation_patterns_anti_tool_success_as_proof_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.osint_investigation_patterns_anti_tool_success_as_proof_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_osint_investigation_patterns_anti_confidence_spillover_decision():
    import capri_runtime.osint_investigation_patterns as m
    r1 = m.osint_investigation_patterns_anti_confidence_spillover_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.osint_investigation_patterns_anti_confidence_spillover_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_osint_investigation_patterns_anti_hidden_contradictions_decision():
    import capri_runtime.osint_investigation_patterns as m
    r1 = m.osint_investigation_patterns_anti_hidden_contradictions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.osint_investigation_patterns_anti_hidden_contradictions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
