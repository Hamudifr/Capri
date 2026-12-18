"""Tests for capri_runtime.scientific_db_openalex_database_patterns (S545)."""

import dataclasses

import pytest

from capri_runtime.scientific_db_openalex_database_patterns import (
    AREA_ACCESS, AREA_SEARCH, AREA_LOOKUP, AREA_ABSTRACT, AREA_LOG, AREA_CHECKLIST,
    ANTI_PATTERNS, PATTERN_AREAS, ScientificDbOpenalexDatabaseReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_scientific_db_openalex_database_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("access api key base url", AREA_ACCESS),
    ("searching works search filter", AREA_SEARCH),
    ("looking up work doi lookup", AREA_LOOKUP),
    ("abstracts inverted index", AREA_ABSTRACT),
    ("output discipline results count", AREA_LOG),
    ("review checklist 404 handling", AREA_CHECKLIST),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_access():
    assert classify_pattern_area("unrelated") == AREA_ACCESS


@pytest.mark.parametrize("area", [AREA_ACCESS, AREA_SEARCH, AREA_LOOKUP, AREA_ABSTRACT, AREA_LOG, AREA_CHECKLIST])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_ACCESS)


@pytest.mark.parametrize("anti,code", [
    ("rank_cited_no_check", "rank by cited_by with no check"),
    ("quote_inverted_raw", "quote the inverted index raw instead of rebuilding the text"),
    ("missing_doi_missing_work", "missing doi means missing work"),
    ("hardcode_api_key", "hardcode the api key inside the script"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "rank_cited_no_check": "sort by relevance and check the top titles before ranking",
        "quote_inverted_raw": "rebuild the abstract inverted index into text before quoting",
        "missing_doi_missing_work": "note that many works have no doi and still keep them",
        "hardcode_api_key": "read the api key from the environment",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_scientific_db_openalex_database_code("access api key base url")
    assert isinstance(review, ScientificDbOpenalexDatabaseReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_CHECKLIST


def test_review_clean_code_no_anti_patterns():
    review = review_scientific_db_openalex_database_code("read the api key from the environment")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_scientific_db_openalex_database_code("hardcode the api key inside the script")
    text = format_review(review)
    assert "Scientific DB OpenAlex Database Review" in text
    assert review.area in text
    assert "hardcode_api_key" in text


def test_scientific_db_openalex_database_patterns_access_decision():
    import capri_runtime.scientific_db_openalex_database_patterns as m
    r1 = m.scientific_db_openalex_database_patterns_access_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_openalex_database_patterns_access_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_openalex_database_patterns_searching_works_decision():
    import capri_runtime.scientific_db_openalex_database_patterns as m
    r1 = m.scientific_db_openalex_database_patterns_searching_works_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_openalex_database_patterns_searching_works_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_openalex_database_patterns_looking_up_work_decision():
    import capri_runtime.scientific_db_openalex_database_patterns as m
    r1 = m.scientific_db_openalex_database_patterns_looking_up_work_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_openalex_database_patterns_looking_up_work_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_openalex_database_patterns_abstracts_decision():
    import capri_runtime.scientific_db_openalex_database_patterns as m
    r1 = m.scientific_db_openalex_database_patterns_abstracts_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_openalex_database_patterns_abstracts_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_openalex_database_patterns_output_discipline_decision():
    import capri_runtime.scientific_db_openalex_database_patterns as m
    r1 = m.scientific_db_openalex_database_patterns_output_discipline_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_openalex_database_patterns_output_discipline_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_openalex_database_patterns_review_checklist_decision():
    import capri_runtime.scientific_db_openalex_database_patterns as m
    r1 = m.scientific_db_openalex_database_patterns_review_checklist_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_openalex_database_patterns_review_checklist_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_openalex_database_patterns_anti_rank_cited_no_check_decision():
    import capri_runtime.scientific_db_openalex_database_patterns as m
    r1 = m.scientific_db_openalex_database_patterns_anti_rank_cited_no_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_openalex_database_patterns_anti_rank_cited_no_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_openalex_database_patterns_anti_quote_inverted_raw_decision():
    import capri_runtime.scientific_db_openalex_database_patterns as m
    r1 = m.scientific_db_openalex_database_patterns_anti_quote_inverted_raw_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_openalex_database_patterns_anti_quote_inverted_raw_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_openalex_database_patterns_anti_missing_doi_missing_work_decision():
    import capri_runtime.scientific_db_openalex_database_patterns as m
    r1 = m.scientific_db_openalex_database_patterns_anti_missing_doi_missing_work_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_openalex_database_patterns_anti_missing_doi_missing_work_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_openalex_database_patterns_anti_hardcode_api_key_decision():
    import capri_runtime.scientific_db_openalex_database_patterns as m
    r1 = m.scientific_db_openalex_database_patterns_anti_hardcode_api_key_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_openalex_database_patterns_anti_hardcode_api_key_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_openalex_database_patterns_area_classify_decision():
    import capri_runtime.scientific_db_openalex_database_patterns as m
    r1 = m.scientific_db_openalex_database_patterns_area_classify_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_openalex_database_patterns_area_classify_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_openalex_database_patterns_idiom_select_decision():
    import capri_runtime.scientific_db_openalex_database_patterns as m
    r1 = m.scientific_db_openalex_database_patterns_idiom_select_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_openalex_database_patterns_idiom_select_decision("")
    assert isinstance(r2, dict) and "reason" in r2
