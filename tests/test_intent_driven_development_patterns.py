"""Tests for intent_driven_development_patterns."""

import pytest

from capri_runtime import intent_driven_development_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_INSPECT, m.AREA_DEPTH, m.AREA_QUESTIONS,
        m.AREA_CRITERIA, m.AREA_RISK, m.AREA_HANDOFF,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_INSPECT", "AREA_DEPTH", "AREA_QUESTIONS",
        "AREA_CRITERIA", "AREA_RISK", "AREA_HANDOFF",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Context inspection reads the repo, docs, schemas, and test infrastructure first.') == m.AREA_INSPECT
    assert m.classify_pattern_area('Depth selection chooses Quick Capture or a Full Acceptance Brief by risk profile.') == m.AREA_DEPTH
    assert m.classify_pattern_area('Minimal questions asks only questions that cannot be inferred from context.') == m.AREA_QUESTIONS
    assert m.classify_pattern_area('Observable criteria writes AC-NNN criteria with starting conditions and verifiable outcomes.') == m.AREA_CRITERIA
    assert m.classify_pattern_area('Risk review reviews risks for high-impact security data and migration changes.') == m.AREA_RISK
    assert m.classify_pattern_area('Handoff artifacts prepares verifiable handoffs with reconciled current state and evidence.') == m.AREA_HANDOFF


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_INSPECT) == m.IDIOMS[m.AREA_INSPECT]
    assert m.select_idiom(m.AREA_DEPTH) == m.IDIOMS[m.AREA_DEPTH]
    assert m.select_idiom(m.AREA_QUESTIONS) == m.IDIOMS[m.AREA_QUESTIONS]
    assert m.select_idiom(m.AREA_CRITERIA) == m.IDIOMS[m.AREA_CRITERIA]
    assert m.select_idiom(m.AREA_RISK) == m.IDIOMS[m.AREA_RISK]
    assert m.select_idiom(m.AREA_HANDOFF) == m.IDIOMS[m.AREA_HANDOFF]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('specification turned into unnecessary ceremony instead of useful criteria', ['ceremony'])),
        (('acceptance criteria written that cannot be verified or tested', ['unverifiable_ac'])),
        (('questions asked whose answers can be inferred from context', ['over_asking'])),
        (('questions asked before inspecting the available context', ['skip_context'])),
        (('risk review skipped for high-impact security data or migration changes', ['no_risk_review'])),
        (('handoff prepared without reconciling the current issue state', ['stale_handoff'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Context is inspected first, depth is chosen by risk, only non-inferable questions are asked, criteria are observable, and risks are reviewed.') == []


def test_review_is_frozen_dataclass():
    review = m.review_intent_driven_development_code('Context is inspected first, depth is chosen by risk, only non-inferable questions are asked, criteria are observable, and risks are reviewed.')
    assert review.area == m.classify_pattern_area('Context is inspected first, depth is chosen by risk, only non-inferable questions are asked, criteria are observable, and risks are reviewed.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_intent_driven_development_code('Context is inspected first, depth is chosen by risk, only non-inferable questions are asked, criteria are observable, and risks are reviewed.')
    out = m.format_review(review)
    assert "# Intent-Driven Development Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['specification turned into unnecessary ceremony instead of useful criteria', 'acceptance criteria written that cannot be verified or tested', 'questions asked whose answers can be inferred from context', 'questions asked before inspecting the available context', 'risk review skipped for high-impact security data or migration changes', 'handoff prepared without reconciling the current issue state'])
    review = m.review_intent_driven_development_code(code)
    assert set(review.anti_patterns) == {'unverifiable_ac', 'skip_context', 'over_asking', 'ceremony', 'stale_handoff', 'no_risk_review'}
