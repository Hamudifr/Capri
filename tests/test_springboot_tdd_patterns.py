"""Tests for capri_runtime.springboot_tdd_patterns (S452)."""

import dataclasses

import pytest

from capri_runtime.springboot_tdd_patterns import (
    AREA_COVERAGE, AREA_PERSISTENCE, AREA_TESTCONTAINERS, AREA_TDD,
    AREA_UNIT, AREA_WEB, ANTI_PATTERNS, PATTERN_AREAS, SpringBootTddReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_springboot_tdd_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("tdd red-green-refactor workflow", AREA_TDD),
    ("junit mockito unit tests", AREA_UNIT),
    ("mockmvc web layer tests", AREA_WEB),
    ("datajpatest persistence tests", AREA_PERSISTENCE),
    ("testcontainers databases", AREA_TESTCONTAINERS),
    ("jacoco coverage", AREA_COVERAGE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_tdd():
    assert classify_pattern_area("unrelated") == AREA_TDD


@pytest.mark.parametrize("area", [AREA_TDD, AREA_UNIT, AREA_WEB, AREA_PERSISTENCE, AREA_TESTCONTAINERS, AREA_COVERAGE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_h2_instead_of_testcontainers():
    code = "@DataJpaTest\nspring.datasource.url=jdbc:h2:mem\n"
    assert "h2_instead_of_testcontainers" in detect_anti_pattern(code)


def test_detect_partial_mocks():
    code = "Foo spy = Mockito.spy(new Foo());\n"
    assert "partial_mocks" in detect_anti_pattern(code)


def test_detect_implementation_detail_assertions():
    code = "@Test\nvoid x() { verify(mock, times(1)).call(); }\n"
    assert "implementation_detail_assertions" in detect_anti_pattern(code)


def test_detect_coverage_not_enforced():
    code = "jacocoTestReport\ncoverage report\n"
    assert "coverage_not_enforced" in detect_anti_pattern(code)


def test_detect_test_after_implementation():
    code = "class FooTest {\n    @Test\n    void x() { foo.do(); }\n}\n"
    assert "test_after_implementation" in detect_anti_pattern(code)


def test_detect_clean():
    code = "@Test\nvoid x() { when(mock).call(); assertThat(x).isEqualTo(1); }\n"
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_springboot_tdd_code("@DataJpaTest\njdbc:h2:mem")
    assert isinstance(review, SpringBootTddReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# Spring Boot TDD Review" in out


def test_review_dataclass_is_frozen():
    review = review_springboot_tdd_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_springboot_tdd_patterns_tdd_workflow_decision():
    import capri_runtime.springboot_tdd_patterns as m
    r1 = m.springboot_tdd_patterns_tdd_workflow_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_tdd_patterns_tdd_workflow_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_tdd_patterns_unit_tests_decision():
    import capri_runtime.springboot_tdd_patterns as m
    r1 = m.springboot_tdd_patterns_unit_tests_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_tdd_patterns_unit_tests_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_tdd_patterns_web_layer_tests_decision():
    import capri_runtime.springboot_tdd_patterns as m
    r1 = m.springboot_tdd_patterns_web_layer_tests_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_tdd_patterns_web_layer_tests_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_tdd_patterns_persistence_tests_decision():
    import capri_runtime.springboot_tdd_patterns as m
    r1 = m.springboot_tdd_patterns_persistence_tests_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_tdd_patterns_persistence_tests_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_tdd_patterns_testcontainers_decision():
    import capri_runtime.springboot_tdd_patterns as m
    r1 = m.springboot_tdd_patterns_testcontainers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_tdd_patterns_testcontainers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_tdd_patterns_coverage_decision():
    import capri_runtime.springboot_tdd_patterns as m
    r1 = m.springboot_tdd_patterns_coverage_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_tdd_patterns_coverage_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_tdd_patterns_anti_test_after_implementation_decision():
    import capri_runtime.springboot_tdd_patterns as m
    r1 = m.springboot_tdd_patterns_anti_test_after_implementation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_tdd_patterns_anti_test_after_implementation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_tdd_patterns_anti_partial_mocks_decision():
    import capri_runtime.springboot_tdd_patterns as m
    r1 = m.springboot_tdd_patterns_anti_partial_mocks_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_tdd_patterns_anti_partial_mocks_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_tdd_patterns_anti_h2_instead_of_testcontainers_decision():
    import capri_runtime.springboot_tdd_patterns as m
    r1 = m.springboot_tdd_patterns_anti_h2_instead_of_testcontainers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_tdd_patterns_anti_h2_instead_of_testcontainers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_tdd_patterns_anti_coverage_not_enforced_decision():
    import capri_runtime.springboot_tdd_patterns as m
    r1 = m.springboot_tdd_patterns_anti_coverage_not_enforced_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_tdd_patterns_anti_coverage_not_enforced_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_tdd_patterns_anti_implementation_detail_assertions_decision():
    import capri_runtime.springboot_tdd_patterns as m
    r1 = m.springboot_tdd_patterns_anti_implementation_detail_assertions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_tdd_patterns_anti_implementation_detail_assertions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_tdd_patterns_anti_slow_sequential_tests_decision():
    import capri_runtime.springboot_tdd_patterns as m
    r1 = m.springboot_tdd_patterns_anti_slow_sequential_tests_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_tdd_patterns_anti_slow_sequential_tests_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
