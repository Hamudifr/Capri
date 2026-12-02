"""Tests for capri_runtime.context_and_decisions_patterns (S489)."""

import dataclasses

import pytest

from capri_runtime.context_and_decisions_patterns import (
    AREA_GLOSSARY, AREA_REFINE, AREA_ADR, AREA_EVIDENCE, AREA_SCOPE, AREA_CONFIRM,
    ANTI_PATTERNS, PATTERN_AREAS, ContextAndDecisionsReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_context_and_decisions_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("domain glossary", AREA_GLOSSARY),
    ("refine language", AREA_REFINE),
    ("adr handoff", AREA_ADR),
    ("evidence check", AREA_EVIDENCE),
    ("scope boundary", AREA_SCOPE),
    ("confirmation gate", AREA_CONFIRM),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_glossary():
    assert classify_pattern_area("unrelated") == AREA_GLOSSARY


@pytest.mark.parametrize("area", [AREA_GLOSSARY, AREA_REFINE, AREA_ADR, AREA_EVIDENCE, AREA_SCOPE, AREA_CONFIRM])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_empty_context():
    code = "create an empty context.md shell for completeness\n"
    assert "empty_context" in detect_anti_pattern(code)


def test_detect_impl_in_context():
    code = "copy the implementation schedule into context.md\n"
    assert "impl_in_context" in detect_anti_pattern(code)


def test_detect_second_adr_system():
    code = "build a second ADR system for decisions\n"
    assert "second_adr_system" in detect_anti_pattern(code)


def test_detect_guessed_interpretation():
    code = "assume the interpretation of the term without checking\n"
    assert "guessed_interpretation" in detect_anti_pattern(code)


def test_detect_synonym_collision():
    code = "rename distinct business concepts as synonyms\n"
    assert "synonym_collision" in detect_anti_pattern(code)


def test_detect_scope_creep():
    code = "the context glossary forces a rewrite of the module code\n"
    assert "scope_creep" in detect_anti_pattern(code)


def test_detect_no_adr_handoff():
    code = "durable tradeoff recorded only in the glossary\n"
    assert "no_adr_handoff" in detect_anti_pattern(code)


def test_detect_clean():
    code = "reuse the glossary; route decisions to the ADR workflow; mark needs confirmation\n"
    assert detect_anti_pattern(code) == []


def test_review_is_frozen_dataclass():
    review = review_context_and_decisions_code("adr handoff")
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"
    assert review.area == AREA_ADR
    assert review.anti_patterns == ()


def test_format_review_renders_fields():
    review = review_context_and_decisions_code("domain glossary")
    text = format_review(review)
    assert "# Context and Decisions Review" in text
    assert f"area: {AREA_GLOSSARY}" in text
    assert "idiom:" in text
