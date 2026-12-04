"""Tests for capri_runtime.scientific_db_uspto_patterns (S465)."""

import dataclasses

import pytest

from capri_runtime.scientific_db_uspto_patterns import (
    AREA_ASSIGNMENT, AREA_AUTH, AREA_FILEWRAPPER, AREA_PATENTSEARCH,
    AREA_SOURCE, AREA_TSDR, ANTI_PATTERNS, PATTERN_AREAS, UsptoReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_uspto_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("patentsearch workflow", AREA_PATENTSEARCH),
    ("tsdr workflow", AREA_TSDR),
    ("file wrapper history", AREA_FILEWRAPPER),
    ("assignment workflow", AREA_ASSIGNMENT),
    ("source selection", AREA_SOURCE),
    ("auth and secrets", AREA_AUTH),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_patentsearch():
    assert classify_pattern_area("unrelated") == AREA_PATENTSEARCH


@pytest.mark.parametrize("area", [AREA_PATENTSEARCH, AREA_TSDR, AREA_FILEWRAPPER, AREA_ASSIGNMENT, AREA_SOURCE, AREA_AUTH])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_api_key_committed():
    code = "PATENTSVIEW_API_KEY = 'abcdef1234567890'\n"
    assert "api_key_in_committed_file" in detect_anti_pattern(code)


def test_detect_secondary_only():
    code = "lookup patent via google patents and lens.org\n"
    assert "secondary_source_only" in detect_anti_pattern(code)


def test_detect_legal_advice():
    code = "provide legal advice on patent validity and infringement\n"
    assert "legal_advice" in detect_anti_pattern(code)


def test_detect_clean():
    code = (
        "key = os.environ['PATENTSVIEW_API_KEY']\n"
        "resp = requests.post(url, headers={'X-Api-Key': key}); resp.raise_for_status()\n"
        "cross_check_official_record(id); log_retrieval(id, date)\n"
    )
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_uspto_code("PATENTSVIEW_API_KEY = 'abcdef1234567890'")
    assert isinstance(review, UsptoReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# USPTO Database Review" in out


def test_review_dataclass_is_frozen():
    review = review_uspto_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_scientific_db_uspto_patterns_patentsearch_workflow_decision():
    import capri_runtime.scientific_db_uspto_patterns as m
    r1 = m.scientific_db_uspto_patterns_patentsearch_workflow_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_uspto_patterns_patentsearch_workflow_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_uspto_patterns_trademark_tsdr_workflow_decision():
    import capri_runtime.scientific_db_uspto_patterns as m
    r1 = m.scientific_db_uspto_patterns_trademark_tsdr_workflow_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_uspto_patterns_trademark_tsdr_workflow_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_uspto_patterns_file_wrapper_history_decision():
    import capri_runtime.scientific_db_uspto_patterns as m
    r1 = m.scientific_db_uspto_patterns_file_wrapper_history_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_uspto_patterns_file_wrapper_history_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_uspto_patterns_assignment_workflow_decision():
    import capri_runtime.scientific_db_uspto_patterns as m
    r1 = m.scientific_db_uspto_patterns_assignment_workflow_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_uspto_patterns_assignment_workflow_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_uspto_patterns_source_selection_decision():
    import capri_runtime.scientific_db_uspto_patterns as m
    r1 = m.scientific_db_uspto_patterns_source_selection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_uspto_patterns_source_selection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_uspto_patterns_auth_and_secrets_decision():
    import capri_runtime.scientific_db_uspto_patterns as m
    r1 = m.scientific_db_uspto_patterns_auth_and_secrets_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_uspto_patterns_auth_and_secrets_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_uspto_patterns_anti_api_key_in_committed_file_decision():
    import capri_runtime.scientific_db_uspto_patterns as m
    r1 = m.scientific_db_uspto_patterns_anti_api_key_in_committed_file_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_uspto_patterns_anti_api_key_in_committed_file_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_uspto_patterns_anti_secondary_source_only_decision():
    import capri_runtime.scientific_db_uspto_patterns as m
    r1 = m.scientific_db_uspto_patterns_anti_secondary_source_only_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_uspto_patterns_anti_secondary_source_only_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_uspto_patterns_anti_no_cross_check_decision():
    import capri_runtime.scientific_db_uspto_patterns as m
    r1 = m.scientific_db_uspto_patterns_anti_no_cross_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_uspto_patterns_anti_no_cross_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_uspto_patterns_anti_no_retrieval_log_decision():
    import capri_runtime.scientific_db_uspto_patterns as m
    r1 = m.scientific_db_uspto_patterns_anti_no_retrieval_log_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_uspto_patterns_anti_no_retrieval_log_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_uspto_patterns_anti_legal_advice_decision():
    import capri_runtime.scientific_db_uspto_patterns as m
    r1 = m.scientific_db_uspto_patterns_anti_legal_advice_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_uspto_patterns_anti_legal_advice_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_db_uspto_patterns_anti_no_source_selection_decision():
    import capri_runtime.scientific_db_uspto_patterns as m
    r1 = m.scientific_db_uspto_patterns_anti_no_source_selection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_db_uspto_patterns_anti_no_source_selection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
