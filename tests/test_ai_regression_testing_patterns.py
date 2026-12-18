"""Tests for ai_regression_testing_patterns."""

import pytest

from capri_runtime import ai_regression_testing_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_GOLDEN, m.AREA_PATHS, m.AREA_FLAKINESS,
        m.AREA_DRIFT, m.AREA_SUITE, m.AREA_COVERAGE,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_GOLDEN", "AREA_PATHS", "AREA_FLAKINESS",
        "AREA_DRIFT", "AREA_SUITE", "AREA_COVERAGE",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('pin expected outputs for representative inputs') == m.AREA_GOLDEN
    assert m.classify_pattern_area('assert both the output and the route taken') == m.AREA_PATHS
    assert m.classify_pattern_area('quarantine flaky tests before the release') == m.AREA_FLAKINESS
    assert m.classify_pattern_area('pin the model version in every fixture') == m.AREA_DRIFT
    assert m.classify_pattern_area('run the fixed-order suite before delivery') == m.AREA_SUITE
    assert m.classify_pattern_area('claim coverage only after the suite ran') == m.AREA_COVERAGE


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_GOLDEN) == m.IDIOMS[m.AREA_GOLDEN]
    assert m.select_idiom(m.AREA_PATHS) == m.IDIOMS[m.AREA_PATHS]
    assert m.select_idiom(m.AREA_FLAKINESS) == m.IDIOMS[m.AREA_FLAKINESS]
    assert m.select_idiom(m.AREA_DRIFT) == m.IDIOMS[m.AREA_DRIFT]
    assert m.select_idiom(m.AREA_SUITE) == m.IDIOMS[m.AREA_SUITE]
    assert m.select_idiom(m.AREA_COVERAGE) == m.IDIOMS[m.AREA_COVERAGE]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('tests assert only on golden outputs', ['golden_only_tests'])),
        (('snapshots updated blindly when behavior changes', ['snapshot_brittleness'])),
        (('flaky tests tolerated instead of fixed', ['flaky_tolerated'])),
        (('tests assert outcomes without any path assertion', ['no_path_assertions'])),
        (('model version drift ignored in regression fixtures', ['model_drift_ignored'])),
        (('coverage claimed without running the regression suite', ['coverage_overclaim'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The regression suite pins model versions, covers both outputs and execution paths, and runs before coverage is claimed.') == []


def test_review_is_frozen_dataclass():
    review = m.review_ai_regression_testing_code('The regression suite pins model versions, covers both outputs and execution paths, and runs before coverage is claimed.')
    assert review.area == m.classify_pattern_area('The regression suite pins model versions, covers both outputs and execution paths, and runs before coverage is claimed.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_ai_regression_testing_code('The regression suite pins model versions, covers both outputs and execution paths, and runs before coverage is claimed.')
    out = m.format_review(review)
    assert "# AI Regression Testing Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['tests assert only on golden outputs', 'snapshots updated blindly when behavior changes', 'flaky tests tolerated instead of fixed', 'tests assert outcomes without any path assertion', 'model version drift ignored in regression fixtures', 'coverage claimed without running the regression suite'])
    review = m.review_ai_regression_testing_code(code)
    assert set(review.anti_patterns) == {'model_drift_ignored', 'snapshot_brittleness', 'flaky_tolerated', 'coverage_overclaim', 'no_path_assertions', 'golden_only_tests'}


def test_ai_regression_testing_patterns_golden_outputs_decision():
    import capri_runtime.ai_regression_testing_patterns as m
    r1 = m.ai_regression_testing_patterns_golden_outputs_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ai_regression_testing_patterns_golden_outputs_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ai_regression_testing_patterns_execution_paths_decision():
    import capri_runtime.ai_regression_testing_patterns as m
    r1 = m.ai_regression_testing_patterns_execution_paths_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ai_regression_testing_patterns_execution_paths_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ai_regression_testing_patterns_flakiness_decision():
    import capri_runtime.ai_regression_testing_patterns as m
    r1 = m.ai_regression_testing_patterns_flakiness_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ai_regression_testing_patterns_flakiness_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ai_regression_testing_patterns_model_drift_decision():
    import capri_runtime.ai_regression_testing_patterns as m
    r1 = m.ai_regression_testing_patterns_model_drift_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ai_regression_testing_patterns_model_drift_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ai_regression_testing_patterns_regression_suite_decision():
    import capri_runtime.ai_regression_testing_patterns as m
    r1 = m.ai_regression_testing_patterns_regression_suite_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ai_regression_testing_patterns_regression_suite_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ai_regression_testing_patterns_coverage_claim_decision():
    import capri_runtime.ai_regression_testing_patterns as m
    r1 = m.ai_regression_testing_patterns_coverage_claim_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ai_regression_testing_patterns_coverage_claim_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ai_regression_testing_patterns_anti_golden_only_tests_decision():
    import capri_runtime.ai_regression_testing_patterns as m
    r1 = m.ai_regression_testing_patterns_anti_golden_only_tests_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ai_regression_testing_patterns_anti_golden_only_tests_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ai_regression_testing_patterns_anti_snapshot_brittleness_decision():
    import capri_runtime.ai_regression_testing_patterns as m
    r1 = m.ai_regression_testing_patterns_anti_snapshot_brittleness_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ai_regression_testing_patterns_anti_snapshot_brittleness_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ai_regression_testing_patterns_anti_flaky_tolerated_decision():
    import capri_runtime.ai_regression_testing_patterns as m
    r1 = m.ai_regression_testing_patterns_anti_flaky_tolerated_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ai_regression_testing_patterns_anti_flaky_tolerated_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ai_regression_testing_patterns_anti_no_path_assertions_decision():
    import capri_runtime.ai_regression_testing_patterns as m
    r1 = m.ai_regression_testing_patterns_anti_no_path_assertions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ai_regression_testing_patterns_anti_no_path_assertions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ai_regression_testing_patterns_anti_model_drift_ignored_decision():
    import capri_runtime.ai_regression_testing_patterns as m
    r1 = m.ai_regression_testing_patterns_anti_model_drift_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ai_regression_testing_patterns_anti_model_drift_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ai_regression_testing_patterns_anti_coverage_overclaim_decision():
    import capri_runtime.ai_regression_testing_patterns as m
    r1 = m.ai_regression_testing_patterns_anti_coverage_overclaim_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ai_regression_testing_patterns_anti_coverage_overclaim_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
