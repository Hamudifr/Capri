"""Tests for capri_runtime.documentation_lookup_patterns (S487)."""

import dataclasses

import pytest

from capri_runtime.documentation_lookup_patterns import (
    AREA_RESOLVE, AREA_SELECT, AREA_FETCH, AREA_USE, AREA_LIMIT, AREA_SECURITY,
    ANTI_PATTERNS, PATTERN_AREAS, DocumentationLookupReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_documentation_lookup_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("resolve library id", AREA_RESOLVE),
    ("library selection", AREA_SELECT),
    ("fetch docs", AREA_FETCH),
    ("use documentation", AREA_USE),
    ("query limit", AREA_LIMIT),
    ("secret redaction", AREA_SECURITY),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_resolve():
    assert classify_pattern_area("unrelated") == AREA_RESOLVE


@pytest.mark.parametrize("area", [AREA_RESOLVE, AREA_SELECT, AREA_FETCH, AREA_USE, AREA_LIMIT, AREA_SECURITY])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_training_data_reliance():
    code = "answer the library question from training data\n"
    assert "training_data_reliance" in detect_anti_pattern(code)


def test_detect_no_library_id():
    code = "query-docs with a question and no resolved id\n"
    assert "no_library_id" in detect_anti_pattern(code)


def test_detect_no_library_selection():
    code = "call query-docs for the library directly\n"
    assert "no_library_selection" in detect_anti_pattern(code)


def test_detect_over_querying():
    code = "loop query-docs calls for every follow-up question\n"
    assert "over_querying" in detect_anti_pattern(code)


def test_detect_secrets_in_query():
    code = "send the api key and token in the query-docs request\n"
    assert "secrets_in_query" in detect_anti_pattern(code)


def test_detect_stale_docs():
    code = "framework docs are stale and outdated from memory\n"
    assert "stale_docs" in detect_anti_pattern(code)


def test_detect_clean():
    code = "resolve-library-id first; select the best match; query-docs; redact secrets\n"
    assert detect_anti_pattern(code) == []


def test_review_is_frozen_dataclass():
    review = review_documentation_lookup_code("fetch docs")
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"
    assert review.area == AREA_FETCH
    assert review.anti_patterns == ()


def test_format_review_renders_fields():
    review = review_documentation_lookup_code("resolve library id")
    text = format_review(review)
    assert "# Documentation Lookup Review" in text
    assert f"area: {AREA_RESOLVE}" in text
    assert "idiom:" in text


def test_documentation_lookup_patterns_resolve_library_id_decision():
    import capri_runtime.documentation_lookup_patterns as m
    r1 = m.documentation_lookup_patterns_resolve_library_id_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.documentation_lookup_patterns_resolve_library_id_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_documentation_lookup_patterns_select_best_match_decision():
    import capri_runtime.documentation_lookup_patterns as m
    r1 = m.documentation_lookup_patterns_select_best_match_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.documentation_lookup_patterns_select_best_match_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_documentation_lookup_patterns_fetch_docs_decision():
    import capri_runtime.documentation_lookup_patterns as m
    r1 = m.documentation_lookup_patterns_fetch_docs_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.documentation_lookup_patterns_fetch_docs_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_documentation_lookup_patterns_use_documentation_decision():
    import capri_runtime.documentation_lookup_patterns as m
    r1 = m.documentation_lookup_patterns_use_documentation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.documentation_lookup_patterns_use_documentation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_documentation_lookup_patterns_query_limits_decision():
    import capri_runtime.documentation_lookup_patterns as m
    r1 = m.documentation_lookup_patterns_query_limits_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.documentation_lookup_patterns_query_limits_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_documentation_lookup_patterns_secret_redaction_decision():
    import capri_runtime.documentation_lookup_patterns as m
    r1 = m.documentation_lookup_patterns_secret_redaction_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.documentation_lookup_patterns_secret_redaction_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_documentation_lookup_patterns_anti_training_data_reliance_decision():
    import capri_runtime.documentation_lookup_patterns as m
    r1 = m.documentation_lookup_patterns_anti_training_data_reliance_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.documentation_lookup_patterns_anti_training_data_reliance_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_documentation_lookup_patterns_anti_no_library_id_decision():
    import capri_runtime.documentation_lookup_patterns as m
    r1 = m.documentation_lookup_patterns_anti_no_library_id_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.documentation_lookup_patterns_anti_no_library_id_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_documentation_lookup_patterns_anti_no_library_selection_decision():
    import capri_runtime.documentation_lookup_patterns as m
    r1 = m.documentation_lookup_patterns_anti_no_library_selection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.documentation_lookup_patterns_anti_no_library_selection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_documentation_lookup_patterns_anti_over_querying_decision():
    import capri_runtime.documentation_lookup_patterns as m
    r1 = m.documentation_lookup_patterns_anti_over_querying_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.documentation_lookup_patterns_anti_over_querying_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_documentation_lookup_patterns_anti_secrets_in_query_decision():
    import capri_runtime.documentation_lookup_patterns as m
    r1 = m.documentation_lookup_patterns_anti_secrets_in_query_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.documentation_lookup_patterns_anti_secrets_in_query_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_documentation_lookup_patterns_anti_stale_docs_decision():
    import capri_runtime.documentation_lookup_patterns as m
    r1 = m.documentation_lookup_patterns_anti_stale_docs_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.documentation_lookup_patterns_anti_stale_docs_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
