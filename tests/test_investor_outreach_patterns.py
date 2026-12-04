"""Tests for capri_runtime.investor_outreach_patterns (S606)."""

import dataclasses

import pytest

from capri_runtime.investor_outreach_patterns import (
    ANTI_PATTERNS,
    PATTERN_AREAS,
    InvestorOutreachReview,
    classify_pattern_area,
    detect_anti_pattern,
    format_review,
    review_investor_outreach_code,
    select_idiom,
    AREA_PERSONALIZATION,
    AREA_STRUCTURE,
    AREA_ASK,
    AREA_PROOF,
    AREA_CADENCE,
    AREA_VOICE
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("personalization for the investor", AREA_PERSONALIZATION),
        ("structure of the email", AREA_STRUCTURE),
        ("ask discipline for the outreach", AREA_ASK),
        ("proof points for the message", AREA_PROOF),
        ("cadence for the follow-up", AREA_CADENCE),
        ("voice reuse from brand-voice", AREA_VOICE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_first_area():
    assert classify_pattern_area("unrelated") == AREA_PERSONALIZATION


@pytest.mark.parametrize("area", [AREA_PERSONALIZATION, AREA_STRUCTURE, AREA_ASK, AREA_PROOF, AREA_CADENCE, AREA_VOICE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_PERSONALIZATION)


@pytest.mark.parametrize("anti,code", [
    ("generic_copy", "send generic copy as a template message sent"),
        ("filler_praise", "filler praise with a vague adjective instead of proof"),
        ("soft_ask", "soft closing with a vague ask not explicit"),
        ("vague_proof", "vague proof with proof not concrete"),
        ("banned_phrases", "excited to share and banned phrase kept"),
        ("any_investor_copy", "copy that could go to any investor and send without fit"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "generic_copy": "send a personalized message tailored to the investor",
                "filler_praise": "include concrete evidence in the message",
                "soft_ask": "make the ask explicit with a direct ask",
                "vague_proof": "include a concrete proof point",
                "banned_phrases": "rewrite the message and remove banned phrases",
                "any_investor_copy": "verify investor fit and reference the specific investor",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_investor_outreach_code("personalization for the investor")
    assert isinstance(review, InvestorOutreachReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_PERSONALIZATION


def test_format_review_contains_area_and_anti_patterns():
    review = review_investor_outreach_code("send generic copy as a template message sent")
    out = format_review(review)
    assert "Investor Outreach Review" in out
    assert review.area in out
    for anti in review.anti_patterns:
        assert anti in out


def test_investor_outreach_patterns_personalization_decision():
    import capri_runtime.investor_outreach_patterns as m
    r1 = m.investor_outreach_patterns_personalization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.investor_outreach_patterns_personalization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_investor_outreach_patterns_structure_decision():
    import capri_runtime.investor_outreach_patterns as m
    r1 = m.investor_outreach_patterns_structure_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.investor_outreach_patterns_structure_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_investor_outreach_patterns_ask_discipline_decision():
    import capri_runtime.investor_outreach_patterns as m
    r1 = m.investor_outreach_patterns_ask_discipline_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.investor_outreach_patterns_ask_discipline_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_investor_outreach_patterns_proof_points_decision():
    import capri_runtime.investor_outreach_patterns as m
    r1 = m.investor_outreach_patterns_proof_points_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.investor_outreach_patterns_proof_points_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_investor_outreach_patterns_cadence_decision():
    import capri_runtime.investor_outreach_patterns as m
    r1 = m.investor_outreach_patterns_cadence_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.investor_outreach_patterns_cadence_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_investor_outreach_patterns_voice_reuse_decision():
    import capri_runtime.investor_outreach_patterns as m
    r1 = m.investor_outreach_patterns_voice_reuse_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.investor_outreach_patterns_voice_reuse_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_investor_outreach_patterns_anti_generic_copy_decision():
    import capri_runtime.investor_outreach_patterns as m
    r1 = m.investor_outreach_patterns_anti_generic_copy_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.investor_outreach_patterns_anti_generic_copy_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_investor_outreach_patterns_anti_filler_praise_decision():
    import capri_runtime.investor_outreach_patterns as m
    r1 = m.investor_outreach_patterns_anti_filler_praise_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.investor_outreach_patterns_anti_filler_praise_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_investor_outreach_patterns_anti_soft_ask_decision():
    import capri_runtime.investor_outreach_patterns as m
    r1 = m.investor_outreach_patterns_anti_soft_ask_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.investor_outreach_patterns_anti_soft_ask_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_investor_outreach_patterns_anti_vague_proof_decision():
    import capri_runtime.investor_outreach_patterns as m
    r1 = m.investor_outreach_patterns_anti_vague_proof_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.investor_outreach_patterns_anti_vague_proof_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_investor_outreach_patterns_anti_banned_phrases_decision():
    import capri_runtime.investor_outreach_patterns as m
    r1 = m.investor_outreach_patterns_anti_banned_phrases_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.investor_outreach_patterns_anti_banned_phrases_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_investor_outreach_patterns_anti_any_investor_copy_decision():
    import capri_runtime.investor_outreach_patterns as m
    r1 = m.investor_outreach_patterns_anti_any_investor_copy_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.investor_outreach_patterns_anti_any_investor_copy_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
