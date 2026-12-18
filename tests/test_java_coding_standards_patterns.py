"""Tests for capri_runtime.java_coding_standards_patterns (S455)."""

import dataclasses

import pytest

from capri_runtime.java_coding_standards_patterns import (
    AREA_DI, AREA_EXCEPTIONS, AREA_IMMUT, AREA_LAYOUT, AREA_NAMING,
    AREA_OPTIONAL, AREA_REACTIVE, AREA_STREAMS, ANTI_PATTERNS, PATTERN_AREAS,
    JavaCodingStandardsReview, classify_pattern_area, detect_anti_pattern,
    format_review, review_java_coding_standards_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 8
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("naming conventions", AREA_NAMING),
    ("immutability records", AREA_IMMUT),
    ("optional usage", AREA_OPTIONAL),
    ("streams lambdas", AREA_STREAMS),
    ("dependency injection @inject", AREA_DI),
    ("reactive uni mono", AREA_REACTIVE),
    ("exception handling", AREA_EXCEPTIONS),
    ("project layout layering", AREA_LAYOUT),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_naming():
    assert classify_pattern_area("unrelated") == AREA_NAMING


@pytest.mark.parametrize("area", [
    AREA_NAMING, AREA_IMMUT, AREA_OPTIONAL, AREA_STREAMS, AREA_DI,
    AREA_REACTIVE, AREA_EXCEPTIONS, AREA_LAYOUT,
])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_optional_on_field():
    code = "private Optional<String> name;\n"
    assert "optional_on_field" in detect_anti_pattern(code)


def test_detect_null_returns():
    code = "String getName() {\n    return null;\n}\n"
    assert "null_returns" in detect_anti_pattern(code)


def test_detect_field_injection():
    code = "@Autowired\nprivate Repo repo;\n"
    assert "field_injection" in detect_anti_pattern(code)


def test_detect_raw_collections():
    code = "List items = new ArrayList();\n"
    assert "raw_collections" in detect_anti_pattern(code)


def test_detect_swallowed_exceptions():
    code = "try { risky(); } catch (Exception e) { }\n"
    assert "swallowed_exceptions" in detect_anti_pattern(code)


def test_detect_clean():
    code = "record Point(int x, int y) { }\n"
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_java_coding_standards_code("return null;")
    assert isinstance(review, JavaCodingStandardsReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# Java Coding Standards Review" in out


def test_review_dataclass_is_frozen():
    review = review_java_coding_standards_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_java_naming_decision():
    import capri_runtime.java_coding_standards_patterns as m
    assert m.java_naming_decision(True)["followed"] is True
    assert m.java_naming_decision(False)["followed"] is False


def test_java_immutability_decision():
    import capri_runtime.java_coding_standards_patterns as m
    assert m.java_immutability_decision(True)["immutable"] is True
    assert m.java_immutability_decision(False)["immutable"] is False


def test_java_optional_decision():
    import capri_runtime.java_coding_standards_patterns as m
    assert m.java_optional_decision(True)["return_only"] is True
    assert m.java_optional_decision(False)["return_only"] is False


def test_java_streams_decision():
    import capri_runtime.java_coding_standards_patterns as m
    assert m.java_streams_decision(True)["clean"] is True
    assert m.java_streams_decision(False)["clean"] is False


def test_java_dependency_injection_decision():
    import capri_runtime.java_coding_standards_patterns as m
    assert m.java_dependency_injection_decision(True)["constructor_injected"] is True
    assert m.java_dependency_injection_decision(False)["constructor_injected"] is False


def test_java_reactive_types_decision():
    import capri_runtime.java_coding_standards_patterns as m
    assert m.java_reactive_types_decision(True)["non_blocking"] is True
    assert m.java_reactive_types_decision(False)["non_blocking"] is False


def test_java_exceptions_decision():
    import capri_runtime.java_coding_standards_patterns as m
    assert m.java_exceptions_decision(True)["specific_translated"] is True
    assert m.java_exceptions_decision(False)["specific_translated"] is False


def test_java_project_layout_decision():
    import capri_runtime.java_coding_standards_patterns as m
    assert m.java_project_layout_decision(True)["layered"] is True
    assert m.java_project_layout_decision(False)["layered"] is False


def test_java_anti_mutable_entities_decision():
    import capri_runtime.java_coding_standards_patterns as m
    assert m.java_anti_mutable_entities_decision(True)["clean"] is True
    assert m.java_anti_mutable_entities_decision(False)["clean"] is False


def test_java_anti_optional_on_field_decision():
    import capri_runtime.java_coding_standards_patterns as m
    assert m.java_anti_optional_on_field_decision(True)["clean"] is True
    assert m.java_anti_optional_on_field_decision(False)["clean"] is False


def test_java_anti_null_returns_decision():
    import capri_runtime.java_coding_standards_patterns as m
    assert m.java_anti_null_returns_decision(True)["clean"] is True
    assert m.java_anti_null_returns_decision(False)["clean"] is False


def test_java_anti_field_injection_decision():
    import capri_runtime.java_coding_standards_patterns as m
    assert m.java_anti_field_injection_decision(True)["clean"] is True
    assert m.java_anti_field_injection_decision(False)["clean"] is False


def test_java_anti_swallowed_exceptions_decision():
    import capri_runtime.java_coding_standards_patterns as m
    assert m.java_anti_swallowed_exceptions_decision(True)["clean"] is True
    assert m.java_anti_swallowed_exceptions_decision(False)["clean"] is False
