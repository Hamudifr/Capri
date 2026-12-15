"""Tests for capri_runtime.scientific_db_pubmed_database_patterns (S546)."""

import dataclasses

import pytest

from capri_runtime.scientific_db_pubmed_database_patterns import (
    AREA_QUERY, AREA_MESH, AREA_FILTERS, AREA_EUTILS, AREA_LOG, AREA_CHECKLIST,
    ANTI_PATTERNS, PATTERN_AREAS, ScientificDbPubmedDatabaseReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_scientific_db_pubmed_database_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("query construction boolean tags", AREA_QUERY),
    ("mesh and subheadings majr", AREA_MESH),
    ("filters publication date", AREA_FILTERS),
    ("e-utilities esearch efetch", AREA_EUTILS),
    ("output discipline search string", AREA_LOG),
    ("review checklist rate limit", AREA_CHECKLIST),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_query():
    assert classify_pattern_area("unrelated") == AREA_QUERY


@pytest.mark.parametrize("area", [AREA_QUERY, AREA_MESH, AREA_FILTERS, AREA_EUTILS, AREA_LOG, AREA_CHECKLIST])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_QUERY)


@pytest.mark.parametrize("anti,code", [
    ("mesh_only_new", "use mesh alone for new topics"),
    ("invalid_field_tags", "use a wrong field tag"),
    ("no_date_range", "search with no date range"),
    ("no_raise_for_status", "skip raise_for_status before parsing the response"),
    ("no_rate_limit", "ignore the ncbi rate limits"),
    ("key_in_files", "store the api key in a committed file"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "mesh_only_new": "pair mesh with free text synonyms in the query",
        "invalid_field_tags": "check field tags against the valid tag list",
        "no_date_range": "set an explicit date range in the search",
        "no_raise_for_status": "call raise_for_status before parsing",
        "no_rate_limit": "respect the ncbi rate limits",
        "key_in_files": "read the api key from the environment",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_scientific_db_pubmed_database_code("query construction boolean tags")
    assert isinstance(review, ScientificDbPubmedDatabaseReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_CHECKLIST


def test_review_clean_code_no_anti_patterns():
    review = review_scientific_db_pubmed_database_code("pair mesh with free text synonyms in the query")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_scientific_db_pubmed_database_code("ignore the ncbi rate limits")
    text = format_review(review)
    assert "Scientific DB PubMed Database Review" in text
    assert review.area in text
    assert "no_rate_limit" in text


def test_scientific_db_pubmed_database_patterns_query_construction_decision():
    import capri_runtime.scientific_db_pubmed_database_patterns as m
    r1 = m.scientific_db_pubmed_database_patterns_query_construction_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_pubmed_database_patterns_query_construction_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_pubmed_database_patterns_mesh_and_subheadings_decision():
    import capri_runtime.scientific_db_pubmed_database_patterns as m
    r1 = m.scientific_db_pubmed_database_patterns_mesh_and_subheadings_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_pubmed_database_patterns_mesh_and_subheadings_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_pubmed_database_patterns_filters_decision():
    import capri_runtime.scientific_db_pubmed_database_patterns as m
    r1 = m.scientific_db_pubmed_database_patterns_filters_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_pubmed_database_patterns_filters_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_pubmed_database_patterns_e_utilities_workflow_decision():
    import capri_runtime.scientific_db_pubmed_database_patterns as m
    r1 = m.scientific_db_pubmed_database_patterns_e_utilities_workflow_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_pubmed_database_patterns_e_utilities_workflow_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_pubmed_database_patterns_output_discipline_decision():
    import capri_runtime.scientific_db_pubmed_database_patterns as m
    r1 = m.scientific_db_pubmed_database_patterns_output_discipline_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_pubmed_database_patterns_output_discipline_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_pubmed_database_patterns_review_checklist_decision():
    import capri_runtime.scientific_db_pubmed_database_patterns as m
    r1 = m.scientific_db_pubmed_database_patterns_review_checklist_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_pubmed_database_patterns_review_checklist_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_pubmed_database_patterns_anti_mesh_only_new_decision():
    import capri_runtime.scientific_db_pubmed_database_patterns as m
    r1 = m.scientific_db_pubmed_database_patterns_anti_mesh_only_new_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_pubmed_database_patterns_anti_mesh_only_new_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_pubmed_database_patterns_anti_invalid_field_tags_decision():
    import capri_runtime.scientific_db_pubmed_database_patterns as m
    r1 = m.scientific_db_pubmed_database_patterns_anti_invalid_field_tags_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_pubmed_database_patterns_anti_invalid_field_tags_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_pubmed_database_patterns_anti_no_date_range_decision():
    import capri_runtime.scientific_db_pubmed_database_patterns as m
    r1 = m.scientific_db_pubmed_database_patterns_anti_no_date_range_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_pubmed_database_patterns_anti_no_date_range_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_pubmed_database_patterns_anti_no_raise_for_status_decision():
    import capri_runtime.scientific_db_pubmed_database_patterns as m
    r1 = m.scientific_db_pubmed_database_patterns_anti_no_raise_for_status_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_pubmed_database_patterns_anti_no_raise_for_status_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_pubmed_database_patterns_anti_no_rate_limit_decision():
    import capri_runtime.scientific_db_pubmed_database_patterns as m
    r1 = m.scientific_db_pubmed_database_patterns_anti_no_rate_limit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_pubmed_database_patterns_anti_no_rate_limit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_pubmed_database_patterns_anti_key_in_files_decision():
    import capri_runtime.scientific_db_pubmed_database_patterns as m
    r1 = m.scientific_db_pubmed_database_patterns_anti_key_in_files_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_pubmed_database_patterns_anti_key_in_files_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
