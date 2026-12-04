"""Tests for capri_runtime.scientific_db_uspto_database_patterns (S547)."""

import dataclasses

import pytest

from capri_runtime.scientific_db_uspto_database_patterns import (
    AREA_SOURCES, AREA_PATENT, AREA_TSDR, AREA_FILEWRAPPER, AREA_ASSIGNMENT, AREA_LOG,
    ANTI_PATTERNS, PATTERN_AREAS, ScientificDbUsptoDatabaseReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_scientific_db_uspto_database_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("source selection official uspto", AREA_SOURCES),
    ("patentsearch workflow query", AREA_PATENT),
    ("tsdr workflow serial status", AREA_TSDR),
    ("file wrapper prosecution", AREA_FILEWRAPPER),
    ("assignment workflow assignor", AREA_ASSIGNMENT),
    ("reproducible output research log", AREA_LOG),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_sources():
    assert classify_pattern_area("unrelated") == AREA_SOURCES


@pytest.mark.parametrize("area", [AREA_SOURCES, AREA_PATENT, AREA_TSDR, AREA_FILEWRAPPER, AREA_ASSIGNMENT, AREA_LOG])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_SOURCES)


@pytest.mark.parametrize("anti,code", [
    ("secondary_first", "use secondary sources first instead of official uspto records"),
    ("stale_endpoint", "use a stale endpoint"),
    ("key_in_files", "store the api key in a committed file"),
    ("no_log_date", "write the research log without the date searched"),
    ("no_rate_limit", "ignore the uspto rate limits"),
    ("legal_conclusions", "give legal conclusions instead of data gathering"),
    ("unlabeled_secondary", "use secondary sources not tagged as secondary"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "secondary_first": "use official uspto surfaces first",
        "stale_endpoint": "verify the endpoint against the current docs",
        "key_in_files": "read the api key from the environment",
        "no_log_date": "record the date searched in the research log",
        "no_rate_limit": "respect the uspto rate limits",
        "legal_conclusions": "avoid legal advice and flag it for an attorney",
        "unlabeled_secondary": "label secondary sources as secondary",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_scientific_db_uspto_database_code("source selection official uspto")
    assert isinstance(review, ScientificDbUsptoDatabaseReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_LOG


def test_review_clean_code_no_anti_patterns():
    review = review_scientific_db_uspto_database_code("use official uspto surfaces first")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_scientific_db_uspto_database_code("use secondary sources first instead of official uspto records")
    text = format_review(review)
    assert "Scientific DB USPTO Database Review" in text
    assert review.area in text
    assert "secondary_first" in text


def test_scientific_db_uspto_database_patterns_source_selection_decision():
    import capri_runtime.scientific_db_uspto_database_patterns as m
    r1 = m.scientific_db_uspto_database_patterns_source_selection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_uspto_database_patterns_source_selection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_uspto_database_patterns_patentsearch_workflow_decision():
    import capri_runtime.scientific_db_uspto_database_patterns as m
    r1 = m.scientific_db_uspto_database_patterns_patentsearch_workflow_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_uspto_database_patterns_patentsearch_workflow_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_uspto_database_patterns_tsdr_workflow_decision():
    import capri_runtime.scientific_db_uspto_database_patterns as m
    r1 = m.scientific_db_uspto_database_patterns_tsdr_workflow_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_uspto_database_patterns_tsdr_workflow_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_uspto_database_patterns_file_wrapper_decision():
    import capri_runtime.scientific_db_uspto_database_patterns as m
    r1 = m.scientific_db_uspto_database_patterns_file_wrapper_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_uspto_database_patterns_file_wrapper_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_uspto_database_patterns_assignment_workflow_decision():
    import capri_runtime.scientific_db_uspto_database_patterns as m
    r1 = m.scientific_db_uspto_database_patterns_assignment_workflow_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_uspto_database_patterns_assignment_workflow_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_uspto_database_patterns_reproducible_output_decision():
    import capri_runtime.scientific_db_uspto_database_patterns as m
    r1 = m.scientific_db_uspto_database_patterns_reproducible_output_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_uspto_database_patterns_reproducible_output_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_uspto_database_patterns_anti_secondary_first_decision():
    import capri_runtime.scientific_db_uspto_database_patterns as m
    r1 = m.scientific_db_uspto_database_patterns_anti_secondary_first_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_uspto_database_patterns_anti_secondary_first_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_uspto_database_patterns_anti_stale_endpoint_decision():
    import capri_runtime.scientific_db_uspto_database_patterns as m
    r1 = m.scientific_db_uspto_database_patterns_anti_stale_endpoint_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_uspto_database_patterns_anti_stale_endpoint_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_uspto_database_patterns_anti_key_in_files_decision():
    import capri_runtime.scientific_db_uspto_database_patterns as m
    r1 = m.scientific_db_uspto_database_patterns_anti_key_in_files_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_uspto_database_patterns_anti_key_in_files_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_uspto_database_patterns_anti_no_log_date_decision():
    import capri_runtime.scientific_db_uspto_database_patterns as m
    r1 = m.scientific_db_uspto_database_patterns_anti_no_log_date_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_uspto_database_patterns_anti_no_log_date_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_uspto_database_patterns_anti_no_rate_limit_decision():
    import capri_runtime.scientific_db_uspto_database_patterns as m
    r1 = m.scientific_db_uspto_database_patterns_anti_no_rate_limit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_uspto_database_patterns_anti_no_rate_limit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_uspto_database_patterns_anti_legal_conclusions_decision():
    import capri_runtime.scientific_db_uspto_database_patterns as m
    r1 = m.scientific_db_uspto_database_patterns_anti_legal_conclusions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_uspto_database_patterns_anti_legal_conclusions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_uspto_database_patterns_anti_unlabeled_secondary_decision():
    import capri_runtime.scientific_db_uspto_database_patterns as m
    r1 = m.scientific_db_uspto_database_patterns_anti_unlabeled_secondary_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_uspto_database_patterns_anti_unlabeled_secondary_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
