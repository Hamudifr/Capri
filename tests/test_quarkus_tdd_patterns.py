"""Tests for capri_runtime.quarkus_tdd_patterns (S450)."""

import dataclasses

import pytest

from capri_runtime.quarkus_tdd_patterns import (
    AREA_ASSERTIONS, AREA_CAMEL, AREA_COVERAGE, AREA_INTEGRATION, AREA_TDD,
    AREA_UNIT, ANTI_PATTERNS, PATTERN_AREAS, QuarkusTddReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_quarkus_tdd_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("tdd red-green-refactor workflow", AREA_TDD),
    ("junit mockito unit tests", AREA_UNIT),
    ("camel route tests", AREA_CAMEL),
    ("quarkustest integration tests", AREA_INTEGRATION),
    ("jacoco coverage", AREA_COVERAGE),
    ("assertj assertions verify", AREA_ASSERTIONS),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_tdd():
    assert classify_pattern_area("unrelated") == AREA_TDD


@pytest.mark.parametrize("area", [AREA_TDD, AREA_UNIT, AREA_CAMEL, AREA_INTEGRATION, AREA_COVERAGE, AREA_ASSERTIONS])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_missing_nested_grouping():
    code = "class FooTest {\n    @Test\n    void test_one() { }\n}\n"
    assert "missing_nested_grouping" in detect_anti_pattern(code)


def test_detect_coverage_below_threshold():
    code = "jacoco:check\ncoverage check\n"
    assert "coverage_below_threshold" in detect_anti_pattern(code)


def test_detect_blocking_in_test():
    code = "@Test\nvoid x() {\n    Thread.sleep(100);\n}\n"
    assert "blocking_in_test" in detect_anti_pattern(code)


def test_detect_partial_mocks():
    code = "@Spy\n@InjectMocks\nprivate Foo foo;\n"
    assert "partial_mocks" in detect_anti_pattern(code)


def test_detect_verify_without_never():
    code = "verify(mock).call();\n// exception path\n"
    assert "verify_without_never" in detect_anti_pattern(code)


def test_detect_clean():
    code = "@Nested\nclass FooTest {\n    @Test\n    void x() { assertThat(1).isEqualTo(1); }\n}\n"
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_quarkus_tdd_code("@Test\nvoid x() { Thread.sleep(1); }")
    assert isinstance(review, QuarkusTddReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# Quarkus TDD Review" in out


def test_review_dataclass_is_frozen():
    review = review_quarkus_tdd_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS
