"""Tests for capri_runtime.article_writing_patterns (S562)."""

import dataclasses

import pytest

from capri_runtime.article_writing_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_FORMAT, AREA_PROOF, AREA_QUALITY,
    AREA_SECTIONS, AREA_STRUCTURE, AREA_VOICE,
    ArticleWritingReview, classify_pattern_area, detect_anti_pattern, format_review,
    review_article_writing_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("voice profile style", AREA_VOICE),
    ("hard outline structure", AREA_STRUCTURE),
    ("artifact and evidence", AREA_PROOF),
    ("section drafting", AREA_SECTIONS),
    ("quality gate review", AREA_QUALITY),
    ("newsletter format", AREA_FORMAT),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_voice():
    assert classify_pattern_area("unrelated") == AREA_VOICE


@pytest.mark.parametrize("area", [AREA_FORMAT, AREA_PROOF, AREA_QUALITY, AREA_SECTIONS, AREA_STRUCTURE, AREA_VOICE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_VOICE)


@pytest.mark.parametrize("anti,code", [
    ("explanation_before_example", "explain the concept before the example"),
    ("adjectives_over_proof", "amazing product with claims no evidence"),
    ("banned_hype_phrases", "game-changer phrase kept in the draft"),
    ("fake_vulnerability_arc", "fake vulnerability arc for drama"),
    ("engagement_juice_question", "what do you think added to close"),
    ("bio_padding", "bio padding before the argument"),
    ("throat_clearing", "in this article throat clearing delays the point"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "explanation_before_example": "example first then explain",
        "adjectives_over_proof": "number provided as proof",
        "banned_hype_phrases": "hype removed from the draft",
        "fake_vulnerability_arc": "real evidence for the stakes",
        "engagement_juice_question": "question earned by the argument",
        "bio_padding": "bio trimmed to fit",
        "throat_clearing": "intro cut before the point",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_article_writing_code("voice profile style")
    assert isinstance(review, ArticleWritingReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_FORMAT


def test_review_clean_code_no_anti_patterns():
    review = review_article_writing_code("example first then explain")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_article_writing_code("explain the concept before the example")
    text = format_review(review)
    assert "Article Writing Review" in text
    assert review.area in text
    assert "explanation_before_example" in text


def test_article_writing_patterns_voice_handling_decision():
    import capri_runtime.article_writing_patterns as m
    r1 = m.article_writing_patterns_voice_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.article_writing_patterns_voice_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_article_writing_patterns_structure_planning_decision():
    import capri_runtime.article_writing_patterns as m
    r1 = m.article_writing_patterns_structure_planning_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.article_writing_patterns_structure_planning_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_article_writing_patterns_proof_and_evidence_decision():
    import capri_runtime.article_writing_patterns as m
    r1 = m.article_writing_patterns_proof_and_evidence_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.article_writing_patterns_proof_and_evidence_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_article_writing_patterns_section_writing_decision():
    import capri_runtime.article_writing_patterns as m
    r1 = m.article_writing_patterns_section_writing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.article_writing_patterns_section_writing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_article_writing_patterns_quality_gate_decision():
    import capri_runtime.article_writing_patterns as m
    r1 = m.article_writing_patterns_quality_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.article_writing_patterns_quality_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_article_writing_patterns_format_medium_decision():
    import capri_runtime.article_writing_patterns as m
    r1 = m.article_writing_patterns_format_medium_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.article_writing_patterns_format_medium_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_article_writing_patterns_anti_explanation_before_example_decision():
    import capri_runtime.article_writing_patterns as m
    r1 = m.article_writing_patterns_anti_explanation_before_example_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.article_writing_patterns_anti_explanation_before_example_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_article_writing_patterns_anti_adjectives_over_proof_decision():
    import capri_runtime.article_writing_patterns as m
    r1 = m.article_writing_patterns_anti_adjectives_over_proof_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.article_writing_patterns_anti_adjectives_over_proof_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_article_writing_patterns_anti_banned_hype_phrases_decision():
    import capri_runtime.article_writing_patterns as m
    r1 = m.article_writing_patterns_anti_banned_hype_phrases_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.article_writing_patterns_anti_banned_hype_phrases_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_article_writing_patterns_anti_fake_vulnerability_arc_decision():
    import capri_runtime.article_writing_patterns as m
    r1 = m.article_writing_patterns_anti_fake_vulnerability_arc_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.article_writing_patterns_anti_fake_vulnerability_arc_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_article_writing_patterns_anti_engagement_juice_question_decision():
    import capri_runtime.article_writing_patterns as m
    r1 = m.article_writing_patterns_anti_engagement_juice_question_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.article_writing_patterns_anti_engagement_juice_question_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_article_writing_patterns_anti_bio_padding_decision():
    import capri_runtime.article_writing_patterns as m
    r1 = m.article_writing_patterns_anti_bio_padding_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.article_writing_patterns_anti_bio_padding_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_article_writing_patterns_anti_throat_clearing_decision():
    import capri_runtime.article_writing_patterns as m
    r1 = m.article_writing_patterns_anti_throat_clearing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.article_writing_patterns_anti_throat_clearing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
