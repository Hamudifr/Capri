"""Tests for capri_runtime.scientific_thinking_literature_review_patterns (S548)."""

import dataclasses

import pytest

from capri_runtime.scientific_thinking_literature_review_patterns import (
    AREA_TYPE, AREA_QUESTION, AREA_SEARCH, AREA_SCREEN, AREA_SYNTHESIS, AREA_CITE,
    ANTI_PATTERNS, PATTERN_AREAS, ScientificThinkingLiteratureReviewReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_scientific_thinking_literature_review_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("review type systematic", AREA_TYPE),
    ("define question pico", AREA_QUESTION),
    ("plan search databases", AREA_SEARCH),
    ("screen sources exclusion", AREA_SCREEN),
    ("synthesize themes", AREA_SYNTHESIS),
    ("verify citations doi", AREA_CITE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_type():
    assert classify_pattern_area("unrelated") == AREA_TYPE


@pytest.mark.parametrize("area", [AREA_TYPE, AREA_QUESTION, AREA_SEARCH, AREA_SCREEN, AREA_SYNTHESIS, AREA_CITE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_TYPE)


@pytest.mark.parametrize("anti,code", [
    ("snippets_as_evidence", "treat the search snippet as evidence for the finding"),
    ("unlabeled_mixed", "mix preprints reviews and primary studies without labeling them"),
    ("omitted_negative", "omit the negative and conflicting findings"),
    ("fake_systematic", "claim systematic review rigor without a protocol"),
    ("single_db_broad", "single database broad claim"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "snippets_as_evidence": "read the full text and use it as the evidence",
        "unlabeled_mixed": "label each source as preprint review or primary",
        "omitted_negative": "include the negative and conflicting findings",
        "fake_systematic": "follow an explicit reproducible protocol",
        "single_db_broad": "use multiple databases and state the scope limits",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_scientific_thinking_literature_review_code("review type systematic")
    assert isinstance(review, ScientificThinkingLiteratureReviewReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_CITE


def test_review_clean_code_no_anti_patterns():
    review = review_scientific_thinking_literature_review_code("choose the review type by the rigor the work needs")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_scientific_thinking_literature_review_code("omit the negative and conflicting findings")
    text = format_review(review)
    assert "Scientific Thinking Literature Review Review" in text
    assert review.area in text
    assert "omitted_negative" in text


def test_scientific_thinking_literature_review_patterns_review_type_decision():
    import capri_runtime.scientific_thinking_literature_review_patterns as m
    r1 = m.scientific_thinking_literature_review_patterns_review_type_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_thinking_literature_review_patterns_review_type_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_thinking_literature_review_patterns_define_question_decision():
    import capri_runtime.scientific_thinking_literature_review_patterns as m
    r1 = m.scientific_thinking_literature_review_patterns_define_question_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_thinking_literature_review_patterns_define_question_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_thinking_literature_review_patterns_plan_search_decision():
    import capri_runtime.scientific_thinking_literature_review_patterns as m
    r1 = m.scientific_thinking_literature_review_patterns_plan_search_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_thinking_literature_review_patterns_plan_search_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_thinking_literature_review_patterns_screen_sources_decision():
    import capri_runtime.scientific_thinking_literature_review_patterns as m
    r1 = m.scientific_thinking_literature_review_patterns_screen_sources_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_thinking_literature_review_patterns_screen_sources_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_thinking_literature_review_patterns_synthesize_decision():
    import capri_runtime.scientific_thinking_literature_review_patterns as m
    r1 = m.scientific_thinking_literature_review_patterns_synthesize_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_thinking_literature_review_patterns_synthesize_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_thinking_literature_review_patterns_verify_citations_decision():
    import capri_runtime.scientific_thinking_literature_review_patterns as m
    r1 = m.scientific_thinking_literature_review_patterns_verify_citations_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_thinking_literature_review_patterns_verify_citations_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_thinking_literature_review_patterns_anti_snippets_as_evidence_decision():
    import capri_runtime.scientific_thinking_literature_review_patterns as m
    r1 = m.scientific_thinking_literature_review_patterns_anti_snippets_as_evidence_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_thinking_literature_review_patterns_anti_snippets_as_evidence_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_thinking_literature_review_patterns_anti_unlabeled_mixed_decision():
    import capri_runtime.scientific_thinking_literature_review_patterns as m
    r1 = m.scientific_thinking_literature_review_patterns_anti_unlabeled_mixed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_thinking_literature_review_patterns_anti_unlabeled_mixed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_thinking_literature_review_patterns_anti_omitted_negative_decision():
    import capri_runtime.scientific_thinking_literature_review_patterns as m
    r1 = m.scientific_thinking_literature_review_patterns_anti_omitted_negative_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_thinking_literature_review_patterns_anti_omitted_negative_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_thinking_literature_review_patterns_anti_fake_systematic_decision():
    import capri_runtime.scientific_thinking_literature_review_patterns as m
    r1 = m.scientific_thinking_literature_review_patterns_anti_fake_systematic_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_thinking_literature_review_patterns_anti_fake_systematic_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_thinking_literature_review_patterns_anti_single_db_broad_decision():
    import capri_runtime.scientific_thinking_literature_review_patterns as m
    r1 = m.scientific_thinking_literature_review_patterns_anti_single_db_broad_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_thinking_literature_review_patterns_anti_single_db_broad_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_thinking_literature_review_patterns_area_classify_decision():
    import capri_runtime.scientific_thinking_literature_review_patterns as m
    r1 = m.scientific_thinking_literature_review_patterns_area_classify_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_thinking_literature_review_patterns_area_classify_decision("")
    assert isinstance(r2, dict) and "reason" in r2
