"""Tests for capri_runtime.scientific_db_pubmed_patterns (S464)."""

import dataclasses

import pytest

from capri_runtime.scientific_db_pubmed_patterns import (
    AREA_EUTILS, AREA_FILTERS, AREA_LOG, AREA_MESH, AREA_QUERY, AREA_REVIEW,
    ANTI_PATTERNS, PATTERN_AREAS, PubMedReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_pubmed_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("query construction", AREA_QUERY),
    ("mesh and subheadings", AREA_MESH),
    ("filters", AREA_FILTERS),
    ("e-utilities workflow", AREA_EUTILS),
    ("output discipline", AREA_LOG),
    ("review checklist", AREA_REVIEW),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_query():
    assert classify_pattern_area("unrelated") == AREA_QUERY


@pytest.mark.parametrize("area", [AREA_QUERY, AREA_MESH, AREA_FILTERS, AREA_EUTILS, AREA_LOG, AREA_REVIEW])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_api_key_committed():
    code = "NCBI_API_KEY = 'sk-abcdef1234567890'\n"
    assert "api_key_in_committed_file" in detect_anti_pattern(code)


def test_detect_no_raise_for_status():
    code = "response = requests.get(url)\ndata = response.json()\n"
    assert "no_raise_for_status" in detect_anti_pattern(code)


def test_detect_no_rate_limit():
    code = "for (const q of queries) { requests.get(esearch(q)); }\n"
    assert "no_rate_limit" in detect_anti_pattern(code)


def test_detect_clean():
    code = (
        "api_key = os.environ.get('NCBI_API_KEY')\n"
        "resp = requests.get(url); resp.raise_for_status()\n"
        "time.sleep(0.35)\nlog_search(query, date, filters, count)\n"
    )
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_pubmed_code("NCBI_API_KEY = 'sk-abcdef1234567890'")
    assert isinstance(review, PubMedReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# PubMed Database Review" in out


def test_review_dataclass_is_frozen():
    review = review_pubmed_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_scientific_db_pubmed_patterns_query_construction_decision():
    import capri_runtime.scientific_db_pubmed_patterns as m
    r1 = m.scientific_db_pubmed_patterns_query_construction_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_pubmed_patterns_query_construction_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_pubmed_patterns_mesh_and_subheadings_decision():
    import capri_runtime.scientific_db_pubmed_patterns as m
    r1 = m.scientific_db_pubmed_patterns_mesh_and_subheadings_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_pubmed_patterns_mesh_and_subheadings_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_pubmed_patterns_filters_decision():
    import capri_runtime.scientific_db_pubmed_patterns as m
    r1 = m.scientific_db_pubmed_patterns_filters_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_pubmed_patterns_filters_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_pubmed_patterns_e_utilities_workflow_decision():
    import capri_runtime.scientific_db_pubmed_patterns as m
    r1 = m.scientific_db_pubmed_patterns_e_utilities_workflow_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_pubmed_patterns_e_utilities_workflow_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_pubmed_patterns_output_discipline_decision():
    import capri_runtime.scientific_db_pubmed_patterns as m
    r1 = m.scientific_db_pubmed_patterns_output_discipline_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_pubmed_patterns_output_discipline_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_pubmed_patterns_review_checklist_decision():
    import capri_runtime.scientific_db_pubmed_patterns as m
    r1 = m.scientific_db_pubmed_patterns_review_checklist_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_pubmed_patterns_review_checklist_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_pubmed_patterns_anti_invalid_field_tags_decision():
    import capri_runtime.scientific_db_pubmed_patterns as m
    r1 = m.scientific_db_pubmed_patterns_anti_invalid_field_tags_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_pubmed_patterns_anti_invalid_field_tags_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_pubmed_patterns_anti_mesh_without_synonyms_decision():
    import capri_runtime.scientific_db_pubmed_patterns as m
    r1 = m.scientific_db_pubmed_patterns_anti_mesh_without_synonyms_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_pubmed_patterns_anti_mesh_without_synonyms_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_pubmed_patterns_anti_missing_date_range_decision():
    import capri_runtime.scientific_db_pubmed_patterns as m
    r1 = m.scientific_db_pubmed_patterns_anti_missing_date_range_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_pubmed_patterns_anti_missing_date_range_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_pubmed_patterns_anti_no_search_log_decision():
    import capri_runtime.scientific_db_pubmed_patterns as m
    r1 = m.scientific_db_pubmed_patterns_anti_no_search_log_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_pubmed_patterns_anti_no_search_log_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_pubmed_patterns_anti_api_key_in_committed_file_decision():
    import capri_runtime.scientific_db_pubmed_patterns as m
    r1 = m.scientific_db_pubmed_patterns_anti_api_key_in_committed_file_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_pubmed_patterns_anti_api_key_in_committed_file_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_pubmed_patterns_anti_no_raise_for_status_decision():
    import capri_runtime.scientific_db_pubmed_patterns as m
    r1 = m.scientific_db_pubmed_patterns_anti_no_raise_for_status_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_pubmed_patterns_anti_no_raise_for_status_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_pubmed_patterns_anti_no_rate_limit_decision():
    import capri_runtime.scientific_db_pubmed_patterns as m
    r1 = m.scientific_db_pubmed_patterns_anti_no_rate_limit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_pubmed_patterns_anti_no_rate_limit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
