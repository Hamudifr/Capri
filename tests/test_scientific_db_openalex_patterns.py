"""Tests for capri_runtime.scientific_db_openalex_patterns (S463)."""

import dataclasses

import pytest

from capri_runtime.scientific_db_openalex_patterns import (
    AREA_ABSTRACT, AREA_ACCESS, AREA_LOOKUP, AREA_LOG, AREA_SEARCH, AREA_TRUST,
    ANTI_PATTERNS, PATTERN_AREAS, OpenAlexReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_openalex_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("searching works", AREA_SEARCH),
    ("look up a work", AREA_LOOKUP),
    ("abstracts", AREA_ABSTRACT),
    ("trust boundary", AREA_TRUST),
    ("access and keys", AREA_ACCESS),
    ("search log", AREA_LOG),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_search():
    assert classify_pattern_area("unrelated") == AREA_SEARCH


@pytest.mark.parametrize("area", [AREA_SEARCH, AREA_LOOKUP, AREA_ABSTRACT, AREA_TRUST, AREA_ACCESS, AREA_LOG])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_api_key_committed():
    code = "OPENALEX_API_KEY = 'sk-abcdef1234567890'\n"
    assert "api_key_in_committed_file" in detect_anti_pattern(code)


def test_detect_no_raise_for_status():
    code = "response = requests.get(url)\ndata = response.json()\n"
    assert "no_raise_for_status" in detect_anti_pattern(code)


def test_detect_doi_not_encoded():
    code = "url = f'/works/doi:10.1038/s41586(2021)-03819-2'\n"
    assert "doi_not_encoded" in detect_anti_pattern(code)


def test_detect_clean():
    code = (
        "key = os.environ.get('OPENALEX_API_KEY')\n"
        "resp = requests.get(url); resp.raise_for_status()\n"
        "log_search(query, filters, date, count)\n"
    )
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_openalex_code("OPENALEX_API_KEY = 'sk-abcdef1234567890'")
    assert isinstance(review, OpenAlexReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# OpenAlex Database Review" in out


def test_review_dataclass_is_frozen():
    review = review_openalex_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_scientific_db_openalex_patterns_searching_works_decision():
    import capri_runtime.scientific_db_openalex_patterns as m
    r1 = m.scientific_db_openalex_patterns_searching_works_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_openalex_patterns_searching_works_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_openalex_patterns_looking_up_works_decision():
    import capri_runtime.scientific_db_openalex_patterns as m
    r1 = m.scientific_db_openalex_patterns_looking_up_works_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_openalex_patterns_looking_up_works_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_openalex_patterns_abstracts_decision():
    import capri_runtime.scientific_db_openalex_patterns as m
    r1 = m.scientific_db_openalex_patterns_abstracts_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_openalex_patterns_abstracts_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_openalex_patterns_trust_boundary_decision():
    import capri_runtime.scientific_db_openalex_patterns as m
    r1 = m.scientific_db_openalex_patterns_trust_boundary_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_openalex_patterns_trust_boundary_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_openalex_patterns_access_and_keys_decision():
    import capri_runtime.scientific_db_openalex_patterns as m
    r1 = m.scientific_db_openalex_patterns_access_and_keys_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_openalex_patterns_access_and_keys_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_openalex_patterns_search_log_decision():
    import capri_runtime.scientific_db_openalex_patterns as m
    r1 = m.scientific_db_openalex_patterns_search_log_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_openalex_patterns_search_log_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_openalex_patterns_anti_api_key_in_committed_file_decision():
    import capri_runtime.scientific_db_openalex_patterns as m
    r1 = m.scientific_db_openalex_patterns_anti_api_key_in_committed_file_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_openalex_patterns_anti_api_key_in_committed_file_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_openalex_patterns_anti_no_raise_for_status_decision():
    import capri_runtime.scientific_db_openalex_patterns as m
    r1 = m.scientific_db_openalex_patterns_anti_no_raise_for_status_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_openalex_patterns_anti_no_raise_for_status_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_openalex_patterns_anti_response_as_instructions_decision():
    import capri_runtime.scientific_db_openalex_patterns as m
    r1 = m.scientific_db_openalex_patterns_anti_response_as_instructions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_openalex_patterns_anti_response_as_instructions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_openalex_patterns_anti_doi_not_encoded_decision():
    import capri_runtime.scientific_db_openalex_patterns as m
    r1 = m.scientific_db_openalex_patterns_anti_doi_not_encoded_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_openalex_patterns_anti_doi_not_encoded_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_openalex_patterns_anti_no_search_log_decision():
    import capri_runtime.scientific_db_openalex_patterns as m
    r1 = m.scientific_db_openalex_patterns_anti_no_search_log_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_openalex_patterns_anti_no_search_log_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_openalex_patterns_anti_no_trust_boundary_decision():
    import capri_runtime.scientific_db_openalex_patterns as m
    r1 = m.scientific_db_openalex_patterns_anti_no_trust_boundary_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_openalex_patterns_anti_no_trust_boundary_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
