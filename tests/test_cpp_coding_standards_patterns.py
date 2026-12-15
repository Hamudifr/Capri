"""Tests for capri_runtime.cpp_coding_standards_patterns (S454)."""

import dataclasses

import pytest

from capri_runtime.cpp_coding_standards_patterns import (
    AREA_C_TYPES, AREA_CONSTS, AREA_F_FUNCTIONS, AREA_IMMUT, AREA_RAII,
    AREA_R_RESOURCES, ANTI_PATTERNS, PATTERN_AREAS, CppCodingStandardsReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_cpp_coding_standards_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("raii ownership", AREA_RAII),
    ("immutability structured types", AREA_IMMUT),
    ("f. free functions", AREA_F_FUNCTIONS),
    ("rule of five classes", AREA_C_TYPES),
    ("r. resources smart pointers", AREA_R_RESOURCES),
    ("const constexpr constants", AREA_CONSTS),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_raii():
    assert classify_pattern_area("unrelated") == AREA_RAII


@pytest.mark.parametrize("area", [AREA_RAII, AREA_IMMUT, AREA_F_FUNCTIONS, AREA_C_TYPES, AREA_R_RESOURCES, AREA_CONSTS])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_manual_delete():
    code = "void cleanup(Foo* f) {\n    delete f;\n}\n"
    assert "manual_delete" in detect_anti_pattern(code)


def test_detect_c_style_casts():
    code = "int x = (int)ptr;\n"
    assert "c_style_casts" in detect_anti_pattern(code)


def test_detect_raw_pointer_ownership():
    code = "Foo* f = new Foo();\n"
    assert "raw_pointer_ownership" in detect_anti_pattern(code)


def test_detect_non_raii_resource():
    code = "FILE* f = fopen('a.txt', 'r');\nfclose(f);\n"
    assert "non_raii_resource" in detect_anti_pattern(code)


def test_detect_mutable_global_state():
    code = "// global singleton state\nstatic int counter = 0;\n"
    assert "mutable_global_state" in detect_anti_pattern(code)


def test_detect_clean():
    code = "class Foo {\n    std::unique_ptr<Bar> bar_;\n};\n"
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_cpp_coding_standards_code("delete ptr;")
    assert isinstance(review, CppCodingStandardsReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# C++ Coding Standards Review" in out


def test_review_dataclass_is_frozen():
    review = review_cpp_coding_standards_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_cpp_coding_standards_patterns_raii_decision():
    import capri_runtime.cpp_coding_standards_patterns as m
    r1 = m.cpp_coding_standards_patterns_raii_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cpp_coding_standards_patterns_raii_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cpp_coding_standards_patterns_immutability_decision():
    import capri_runtime.cpp_coding_standards_patterns as m
    r1 = m.cpp_coding_standards_patterns_immutability_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cpp_coding_standards_patterns_immutability_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cpp_coding_standards_patterns_f_functions_decision():
    import capri_runtime.cpp_coding_standards_patterns as m
    r1 = m.cpp_coding_standards_patterns_f_functions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cpp_coding_standards_patterns_f_functions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cpp_coding_standards_patterns_c_types_decision():
    import capri_runtime.cpp_coding_standards_patterns as m
    r1 = m.cpp_coding_standards_patterns_c_types_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cpp_coding_standards_patterns_c_types_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cpp_coding_standards_patterns_r_resources_decision():
    import capri_runtime.cpp_coding_standards_patterns as m
    r1 = m.cpp_coding_standards_patterns_r_resources_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cpp_coding_standards_patterns_r_resources_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cpp_coding_standards_patterns_constants_decision():
    import capri_runtime.cpp_coding_standards_patterns as m
    r1 = m.cpp_coding_standards_patterns_constants_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cpp_coding_standards_patterns_constants_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cpp_coding_standards_patterns_anti_raw_pointer_ownership_decision():
    import capri_runtime.cpp_coding_standards_patterns as m
    r1 = m.cpp_coding_standards_patterns_anti_raw_pointer_ownership_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cpp_coding_standards_patterns_anti_raw_pointer_ownership_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cpp_coding_standards_patterns_anti_manual_delete_decision():
    import capri_runtime.cpp_coding_standards_patterns as m
    r1 = m.cpp_coding_standards_patterns_anti_manual_delete_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cpp_coding_standards_patterns_anti_manual_delete_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cpp_coding_standards_patterns_anti_c_style_casts_decision():
    import capri_runtime.cpp_coding_standards_patterns as m
    r1 = m.cpp_coding_standards_patterns_anti_c_style_casts_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cpp_coding_standards_patterns_anti_c_style_casts_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cpp_coding_standards_patterns_anti_non_raii_resource_decision():
    import capri_runtime.cpp_coding_standards_patterns as m
    r1 = m.cpp_coding_standards_patterns_anti_non_raii_resource_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cpp_coding_standards_patterns_anti_non_raii_resource_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cpp_coding_standards_patterns_anti_mutable_global_state_decision():
    import capri_runtime.cpp_coding_standards_patterns as m
    r1 = m.cpp_coding_standards_patterns_anti_mutable_global_state_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cpp_coding_standards_patterns_anti_mutable_global_state_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cpp_coding_standards_patterns_anti_exception_safety_issues_decision():
    import capri_runtime.cpp_coding_standards_patterns as m
    r1 = m.cpp_coding_standards_patterns_anti_exception_safety_issues_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cpp_coding_standards_patterns_anti_exception_safety_issues_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cpp_coding_standards_patterns_anti_valueless_returns_decision():
    import capri_runtime.cpp_coding_standards_patterns as m
    r1 = m.cpp_coding_standards_patterns_anti_valueless_returns_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cpp_coding_standards_patterns_anti_valueless_returns_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
