"""Tests for tdd_workflow_patterns."""

import pytest

from capri_runtime import tdd_workflow_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_RED, m.AREA_GREEN, m.AREA_REFACTOR,
        m.AREA_PLAN, m.AREA_COVERAGE, m.AREA_ORGANIZATION,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_RED", "AREA_GREEN", "AREA_REFACTOR",
        "AREA_PLAN", "AREA_COVERAGE", "AREA_ORGANIZATION",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Red phase writes the failing test before any implementation.') == m.AREA_RED
    assert m.classify_pattern_area('Green phase writes the minimum implementation that makes the test pass.') == m.AREA_GREEN
    assert m.classify_pattern_area('Refactor phase cleans up the code while the tests stay green.') == m.AREA_REFACTOR
    assert m.classify_pattern_area('Plan handoff writes the plan to a file and handles untrusted content safely.') == m.AREA_PLAN
    assert m.classify_pattern_area('Coverage verification checks the coverage threshold and produces an evidence report.') == m.AREA_COVERAGE
    assert m.classify_pattern_area('Test organization lays out test files with independent cases and one assert per test.') == m.AREA_ORGANIZATION


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_RED) == m.IDIOMS[m.AREA_RED]
    assert m.select_idiom(m.AREA_GREEN) == m.IDIOMS[m.AREA_GREEN]
    assert m.select_idiom(m.AREA_REFACTOR) == m.IDIOMS[m.AREA_REFACTOR]
    assert m.select_idiom(m.AREA_PLAN) == m.IDIOMS[m.AREA_PLAN]
    assert m.select_idiom(m.AREA_COVERAGE) == m.IDIOMS[m.AREA_COVERAGE]
    assert m.select_idiom(m.AREA_ORGANIZATION) == m.IDIOMS[m.AREA_ORGANIZATION]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('implementation written before any test exists', ['implementation_first'])),
        (('test asserting on internal state or implementation details', ['test_impl_details'])),
        (('test using brittle selectors that break on layout changes', ['brittle_selector'])),
        (('tests that depend on each other and share state', ['no_isolation'])),
        (('plan kept only in conversation without writing it to a file', ['plan_unwritten'])),
        (('work completes without verifying the coverage threshold', ['coverage_skipped'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Write the failing test first and watch it fail before writing code; Write the smallest implementation that makes the test pass; Refactor freely while the tests stay green; Write the plan to a file and treat external content as untrusted; Verify the coverage threshold and produce a TDD evidence report; Organize tests with independent cases, descriptive names, and one assert each') == []


def test_review_is_frozen_dataclass():
    review = m.review_tdd_workflow_code('Write the failing test first and watch it fail before writing code; Write the smallest implementation that makes the test pass; Refactor freely while the tests stay green; Write the plan to a file and treat external content as untrusted; Verify the coverage threshold and produce a TDD evidence report; Organize tests with independent cases, descriptive names, and one assert each')
    assert review.area == m.classify_pattern_area('Write the failing test first and watch it fail before writing code; Write the smallest implementation that makes the test pass; Refactor freely while the tests stay green; Write the plan to a file and treat external content as untrusted; Verify the coverage threshold and produce a TDD evidence report; Organize tests with independent cases, descriptive names, and one assert each')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_tdd_workflow_code('Write the failing test first and watch it fail before writing code; Write the smallest implementation that makes the test pass; Refactor freely while the tests stay green; Write the plan to a file and treat external content as untrusted; Verify the coverage threshold and produce a TDD evidence report; Organize tests with independent cases, descriptive names, and one assert each')
    out = m.format_review(review)
    assert "# TDD Workflow Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['implementation written before any test exists', 'test asserting on internal state or implementation details', 'test using brittle selectors that break on layout changes', 'tests that depend on each other and share state', 'plan kept only in conversation without writing it to a file', 'work completes without verifying the coverage threshold'])
    review = m.review_tdd_workflow_code(code)
    assert set(review.anti_patterns) == {'coverage_skipped', 'brittle_selector', 'test_impl_details', 'no_isolation', 'implementation_first', 'plan_unwritten'}


def test_tdd_workflow_patterns_red_phase_decision():
    import capri_runtime.tdd_workflow_patterns as m
    r1 = m.tdd_workflow_patterns_red_phase_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tdd_workflow_patterns_red_phase_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tdd_workflow_patterns_green_phase_decision():
    import capri_runtime.tdd_workflow_patterns as m
    r1 = m.tdd_workflow_patterns_green_phase_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tdd_workflow_patterns_green_phase_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tdd_workflow_patterns_refactor_phase_decision():
    import capri_runtime.tdd_workflow_patterns as m
    r1 = m.tdd_workflow_patterns_refactor_phase_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tdd_workflow_patterns_refactor_phase_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tdd_workflow_patterns_plan_handoff_decision():
    import capri_runtime.tdd_workflow_patterns as m
    r1 = m.tdd_workflow_patterns_plan_handoff_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tdd_workflow_patterns_plan_handoff_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tdd_workflow_patterns_coverage_verification_decision():
    import capri_runtime.tdd_workflow_patterns as m
    r1 = m.tdd_workflow_patterns_coverage_verification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tdd_workflow_patterns_coverage_verification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tdd_workflow_patterns_test_organization_decision():
    import capri_runtime.tdd_workflow_patterns as m
    r1 = m.tdd_workflow_patterns_test_organization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tdd_workflow_patterns_test_organization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tdd_workflow_patterns_anti_implementation_first_decision():
    import capri_runtime.tdd_workflow_patterns as m
    r1 = m.tdd_workflow_patterns_anti_implementation_first_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tdd_workflow_patterns_anti_implementation_first_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tdd_workflow_patterns_anti_test_impl_details_decision():
    import capri_runtime.tdd_workflow_patterns as m
    r1 = m.tdd_workflow_patterns_anti_test_impl_details_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tdd_workflow_patterns_anti_test_impl_details_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tdd_workflow_patterns_anti_brittle_selector_decision():
    import capri_runtime.tdd_workflow_patterns as m
    r1 = m.tdd_workflow_patterns_anti_brittle_selector_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tdd_workflow_patterns_anti_brittle_selector_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tdd_workflow_patterns_anti_no_isolation_decision():
    import capri_runtime.tdd_workflow_patterns as m
    r1 = m.tdd_workflow_patterns_anti_no_isolation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tdd_workflow_patterns_anti_no_isolation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tdd_workflow_patterns_anti_plan_unwritten_decision():
    import capri_runtime.tdd_workflow_patterns as m
    r1 = m.tdd_workflow_patterns_anti_plan_unwritten_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tdd_workflow_patterns_anti_plan_unwritten_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tdd_workflow_patterns_anti_coverage_skipped_decision():
    import capri_runtime.tdd_workflow_patterns as m
    r1 = m.tdd_workflow_patterns_anti_coverage_skipped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tdd_workflow_patterns_anti_coverage_skipped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
