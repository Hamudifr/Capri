"""Tests for rust_testing_patterns."""

import pytest

from capri_runtime import rust_testing_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_TDD, m.AREA_UNIT, m.AREA_ASSERT,
        m.AREA_MOCK, m.AREA_PROP, m.AREA_COV,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_TDD", "AREA_UNIT", "AREA_ASSERT",
        "AREA_MOCK", "AREA_PROP", "AREA_COV",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('TDD workflow runs red green refactor with a todo placeholder.') == m.AREA_TDD
    assert m.classify_pattern_area('Unit tests organize module tests in cfg test modules.') == m.AREA_UNIT
    assert m.classify_pattern_area('Assertion macros use assert macros for assertion style.') == m.AREA_ASSERT
    assert m.classify_pattern_area('Mocking isolation uses mockall for mocked dependencies.') == m.AREA_MOCK
    assert m.classify_pattern_area('Property tests add proptest for property based tests.') == m.AREA_PROP
    assert m.classify_pattern_area('Coverage checks enforce llvm coverage with a coverage target.') == m.AREA_COV


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_TDD) == m.IDIOMS[m.AREA_TDD]
    assert m.select_idiom(m.AREA_UNIT) == m.IDIOMS[m.AREA_UNIT]
    assert m.select_idiom(m.AREA_ASSERT) == m.IDIOMS[m.AREA_ASSERT]
    assert m.select_idiom(m.AREA_MOCK) == m.IDIOMS[m.AREA_MOCK]
    assert m.select_idiom(m.AREA_PROP) == m.IDIOMS[m.AREA_PROP]
    assert m.select_idiom(m.AREA_COV) == m.IDIOMS[m.AREA_COV]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('implementation written before any failing test', ['impl_first'])),
        (('tests placed outside cfg test modules', ['no_cfg_test'])),
        (('tests run without meaningful assertions', ['weak_assertions'])),
        (('unit tests run against real dependencies without mocking', ['no_mocking'])),
        (('validation covered by example only tests without property tests', ['example_only_tests'])),
        (('no coverage target enforced on the test suite', ['no_coverage_check'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Write the failing test first and implement minimally to green; Organize unit tests in cfg test modules next to the code; Use assert_eq and assert macros for clear failure messages; Isolate the unit under test with mockall trait mocks; Add proptest property tests for input validation; Check coverage with cargo-llvm-cov and target eighty percent') == []


def test_review_is_frozen_dataclass():
    review = m.review_rust_testing_code('Write the failing test first and implement minimally to green; Organize unit tests in cfg test modules next to the code; Use assert_eq and assert macros for clear failure messages; Isolate the unit under test with mockall trait mocks; Add proptest property tests for input validation; Check coverage with cargo-llvm-cov and target eighty percent')
    assert review.area == m.classify_pattern_area('Write the failing test first and implement minimally to green; Organize unit tests in cfg test modules next to the code; Use assert_eq and assert macros for clear failure messages; Isolate the unit under test with mockall trait mocks; Add proptest property tests for input validation; Check coverage with cargo-llvm-cov and target eighty percent')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_rust_testing_code('Write the failing test first and implement minimally to green; Organize unit tests in cfg test modules next to the code; Use assert_eq and assert macros for clear failure messages; Isolate the unit under test with mockall trait mocks; Add proptest property tests for input validation; Check coverage with cargo-llvm-cov and target eighty percent')
    out = m.format_review(review)
    assert "# Rust Testing Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['implementation written before any failing test', 'tests placed outside cfg test modules', 'tests run without meaningful assertions', 'unit tests run against real dependencies without mocking', 'validation covered by example only tests without property tests', 'no coverage target enforced on the test suite'])
    review = m.review_rust_testing_code(code)
    assert set(review.anti_patterns) == {'weak_assertions', 'impl_first', 'no_mocking', 'no_coverage_check', 'example_only_tests', 'no_cfg_test'}
