"""Tests for capri_runtime.coding_standards_patterns (S456)."""

import dataclasses

import pytest

from capri_runtime.coding_standards_patterns import (
    AREA_API, AREA_ERRORS, AREA_IMMUT, AREA_NAMING, AREA_REACT, AREA_VALIDATION,
    ANTI_PATTERNS, PATTERN_AREAS, CodingStandardsReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_coding_standards_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("naming readability", AREA_NAMING),
    ("react hooks state", AREA_REACT),
    ("immutability spread", AREA_IMMUT),
    ("error handling rejections", AREA_ERRORS),
    ("api conventions fetch", AREA_API),
    ("input validation zod", AREA_VALIDATION),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_naming():
    assert classify_pattern_area("unrelated") == AREA_NAMING


@pytest.mark.parametrize("area", [AREA_NAMING, AREA_IMMUT, AREA_ERRORS, AREA_REACT, AREA_API, AREA_VALIDATION])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_direct_dom_access():
    code = "const el = document.querySelector('a');\n"
    assert "direct_dom_access" in detect_anti_pattern(code)


def test_detect_unvalidated_input():
    code = "const name = req.body.name;\nif (name) { doThing(); }\n"
    assert "unvalidated_input" in detect_anti_pattern(code)


def test_detect_swallowed_rejections():
    code = "fetch(url).catch(() => {});\n"
    assert "swallowed_rejections" in detect_anti_pattern(code)


def test_detect_object_mutation():
    code = "const state = {};\nstate.count = 1;\n"
    assert "object_mutation" in detect_anti_pattern(code)


def test_detect_unclear_naming():
    code = "const d = 1;\nconst x = 2;\n"
    assert "unclear_naming" in detect_anti_pattern(code)


def test_detect_clean():
    code = "const validated = schema.parse(req.body);\nconst next = { ...state, count: 1 };\n"
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_coding_standards_code("document.querySelector('a');")
    assert isinstance(review, CodingStandardsReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# Coding Standards Review" in out


def test_review_dataclass_is_frozen():
    review = review_coding_standards_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_coding_standards_patterns_naming_decision():
    import capri_runtime.coding_standards_patterns as m
    r1 = m.coding_standards_patterns_naming_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.coding_standards_patterns_naming_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_coding_standards_patterns_immutability_decision():
    import capri_runtime.coding_standards_patterns as m
    r1 = m.coding_standards_patterns_immutability_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.coding_standards_patterns_immutability_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_coding_standards_patterns_error_handling_decision():
    import capri_runtime.coding_standards_patterns as m
    r1 = m.coding_standards_patterns_error_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.coding_standards_patterns_error_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_coding_standards_patterns_react_hooks_state_decision():
    import capri_runtime.coding_standards_patterns as m
    r1 = m.coding_standards_patterns_react_hooks_state_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.coding_standards_patterns_react_hooks_state_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_coding_standards_patterns_api_conventions_decision():
    import capri_runtime.coding_standards_patterns as m
    r1 = m.coding_standards_patterns_api_conventions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.coding_standards_patterns_api_conventions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_coding_standards_patterns_input_validation_decision():
    import capri_runtime.coding_standards_patterns as m
    r1 = m.coding_standards_patterns_input_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.coding_standards_patterns_input_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_coding_standards_patterns_anti_object_mutation_decision():
    import capri_runtime.coding_standards_patterns as m
    r1 = m.coding_standards_patterns_anti_object_mutation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.coding_standards_patterns_anti_object_mutation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_coding_standards_patterns_anti_direct_dom_access_decision():
    import capri_runtime.coding_standards_patterns as m
    r1 = m.coding_standards_patterns_anti_direct_dom_access_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.coding_standards_patterns_anti_direct_dom_access_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_coding_standards_patterns_anti_inline_hooks_decision():
    import capri_runtime.coding_standards_patterns as m
    r1 = m.coding_standards_patterns_anti_inline_hooks_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.coding_standards_patterns_anti_inline_hooks_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_coding_standards_patterns_anti_unvalidated_input_decision():
    import capri_runtime.coding_standards_patterns as m
    r1 = m.coding_standards_patterns_anti_unvalidated_input_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.coding_standards_patterns_anti_unvalidated_input_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_coding_standards_patterns_anti_swallowed_rejections_decision():
    import capri_runtime.coding_standards_patterns as m
    r1 = m.coding_standards_patterns_anti_swallowed_rejections_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.coding_standards_patterns_anti_swallowed_rejections_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_coding_standards_patterns_anti_raw_fetch_error_handling_decision():
    import capri_runtime.coding_standards_patterns as m
    r1 = m.coding_standards_patterns_anti_raw_fetch_error_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.coding_standards_patterns_anti_raw_fetch_error_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_coding_standards_patterns_anti_default_mutating_params_decision():
    import capri_runtime.coding_standards_patterns as m
    r1 = m.coding_standards_patterns_anti_default_mutating_params_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.coding_standards_patterns_anti_default_mutating_params_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_coding_standards_patterns_anti_unclear_naming_decision():
    import capri_runtime.coding_standards_patterns as m
    r1 = m.coding_standards_patterns_anti_unclear_naming_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.coding_standards_patterns_anti_unclear_naming_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
