"""Tests for verification_loop_patterns."""

import contextlib
import math
import unittest


class _Mark:
    @staticmethod
    def parametrize(argnames, argvalues):
        def deco(fn):
            fn._params = (argnames, argvalues)
            return fn
        return deco


class _Approx:
    def __init__(self, expected, rel=None, abs=None):
        self.expected = expected
        self.rel = 1e-6 if rel is None else rel
        self.abs = 1e-12 if abs is None else abs
    def __eq__(self, actual):
        return math.isclose(actual, self.expected, rel_tol=self.rel, abs_tol=self.abs)
    __req__ = __eq__
    def __repr__(self):
        return f"approx({self.expected!r})"


class _PytestShim:
    mark = _Mark()
    @staticmethod
    def approx(expected, rel=None, abs=None):
        return _Approx(expected, rel=rel, abs=abs)
    @staticmethod
    @contextlib.contextmanager
    def raises(exc):
        try:
            yield
        except exc:
            return
        raise AssertionError(f"expected {exc}")


pytest = _PytestShim()

from capri_runtime import verification_loop_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_BUILD, m.AREA_TYPES, m.AREA_LINT,
        m.AREA_TESTS, m.AREA_SECURITY, m.AREA_REPORT,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_BUILD", "AREA_TYPES", "AREA_LINT",
        "AREA_TESTS", "AREA_SECURITY", "AREA_REPORT",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Build verification runs the build phase with pipefail and stops on failure.') == m.AREA_BUILD
    assert m.classify_pattern_area('Type check runs the type checker phase and reports type errors.') == m.AREA_TYPES
    assert m.classify_pattern_area('Lint check runs the lint phase with sed-limited output and pipefail.') == m.AREA_LINT
    assert m.classify_pattern_area('Test suite runs the tests with coverage and a pass fail report.') == m.AREA_TESTS
    assert m.classify_pattern_area('Security scan scans the source for secrets and console.log statements.') == m.AREA_SECURITY
    assert m.classify_pattern_area('Diff review report reviews the diff and produces the final PASS-FAIL report.') == m.AREA_REPORT


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_BUILD) == m.IDIOMS[m.AREA_BUILD]
    assert m.select_idiom(m.AREA_TYPES) == m.IDIOMS[m.AREA_TYPES]
    assert m.select_idiom(m.AREA_LINT) == m.IDIOMS[m.AREA_LINT]
    assert m.select_idiom(m.AREA_TESTS) == m.IDIOMS[m.AREA_TESTS]
    assert m.select_idiom(m.AREA_SECURITY) == m.IDIOMS[m.AREA_SECURITY]
    assert m.select_idiom(m.AREA_REPORT) == m.IDIOMS[m.AREA_REPORT]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('build run without pipefail so the exit status is masked', ['pipefail_missing'])),
        (('type errors found but not reported before continuing', ['type_ignored'])),
        (('linter allowed to fail on SIGPIPE from a truncated pipe', ['lint_truncated'])),
        (('test suite run without coverage and a pass fail report', ['coverage_skipped'])),
        (('source scanned for neither secrets nor console.log', ['secret_unscanned'])),
        (('verification run without a final PASS-FAIL report', ['report_omitted'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Run the build first and stop on failure before continuing; Run the type checker and report every type error before continuing; Run the linter with sed-limited output and pipefail; Run the test suite with coverage and report the pass and fail counts; Scan the source for secrets and console.log statements; Review the diff and produce the final PASS-FAIL verification report') == []


def test_review_is_frozen_dataclass():
    review = m.review_verification_loop_code('Run the build first and stop on failure before continuing; Run the type checker and report every type error before continuing; Run the linter with sed-limited output and pipefail; Run the test suite with coverage and report the pass and fail counts; Scan the source for secrets and console.log statements; Review the diff and produce the final PASS-FAIL verification report')
    assert review.area == m.classify_pattern_area('Run the build first and stop on failure before continuing; Run the type checker and report every type error before continuing; Run the linter with sed-limited output and pipefail; Run the test suite with coverage and report the pass and fail counts; Scan the source for secrets and console.log statements; Review the diff and produce the final PASS-FAIL verification report')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_verification_loop_code('Run the build first and stop on failure before continuing; Run the type checker and report every type error before continuing; Run the linter with sed-limited output and pipefail; Run the test suite with coverage and report the pass and fail counts; Scan the source for secrets and console.log statements; Review the diff and produce the final PASS-FAIL verification report')
    out = m.format_review(review)
    assert "# Verification Loop Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['build run without pipefail so the exit status is masked', 'type errors found but not reported before continuing', 'linter allowed to fail on SIGPIPE from a truncated pipe', 'test suite run without coverage and a pass fail report', 'source scanned for neither secrets nor console.log', 'verification run without a final PASS-FAIL report'])
    review = m.review_verification_loop_code(code)
    assert set(review.anti_patterns) == {'coverage_skipped', 'lint_truncated', 'pipefail_missing', 'type_ignored', 'secret_unscanned', 'report_omitted'}


def test_verification_loop_patterns_build_verification_decision():
    import capri_runtime.verification_loop_patterns as m
    r1 = m.verification_loop_patterns_build_verification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.verification_loop_patterns_build_verification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_verification_loop_patterns_type_check_decision():
    import capri_runtime.verification_loop_patterns as m
    r1 = m.verification_loop_patterns_type_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.verification_loop_patterns_type_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_verification_loop_patterns_lint_check_decision():
    import capri_runtime.verification_loop_patterns as m
    r1 = m.verification_loop_patterns_lint_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.verification_loop_patterns_lint_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_verification_loop_patterns_test_suite_decision():
    import capri_runtime.verification_loop_patterns as m
    r1 = m.verification_loop_patterns_test_suite_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.verification_loop_patterns_test_suite_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_verification_loop_patterns_security_scan_decision():
    import capri_runtime.verification_loop_patterns as m
    r1 = m.verification_loop_patterns_security_scan_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.verification_loop_patterns_security_scan_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_verification_loop_patterns_diff_review_report_decision():
    import capri_runtime.verification_loop_patterns as m
    r1 = m.verification_loop_patterns_diff_review_report_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.verification_loop_patterns_diff_review_report_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_verification_loop_patterns_anti_pipefail_missing_decision():
    import capri_runtime.verification_loop_patterns as m
    r1 = m.verification_loop_patterns_anti_pipefail_missing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.verification_loop_patterns_anti_pipefail_missing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_verification_loop_patterns_anti_type_ignored_decision():
    import capri_runtime.verification_loop_patterns as m
    r1 = m.verification_loop_patterns_anti_type_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.verification_loop_patterns_anti_type_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_verification_loop_patterns_anti_lint_truncated_decision():
    import capri_runtime.verification_loop_patterns as m
    r1 = m.verification_loop_patterns_anti_lint_truncated_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.verification_loop_patterns_anti_lint_truncated_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_verification_loop_patterns_anti_coverage_skipped_decision():
    import capri_runtime.verification_loop_patterns as m
    r1 = m.verification_loop_patterns_anti_coverage_skipped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.verification_loop_patterns_anti_coverage_skipped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_verification_loop_patterns_anti_secret_unscanned_decision():
    import capri_runtime.verification_loop_patterns as m
    r1 = m.verification_loop_patterns_anti_secret_unscanned_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.verification_loop_patterns_anti_secret_unscanned_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_verification_loop_patterns_anti_report_omitted_decision():
    import capri_runtime.verification_loop_patterns as m
    r1 = m.verification_loop_patterns_anti_report_omitted_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.verification_loop_patterns_anti_report_omitted_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def load_tests(loader, tests, pattern):
    suite = unittest.TestSuite()
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            if hasattr(fn, "_params"):
                argnames, argvalues = fn._params
                names = [n.strip() for n in argnames.split(",")] if isinstance(argnames, str) else list(argnames)
                for i, values in enumerate(argvalues):
                    if not isinstance(values, tuple):
                        values = (values,)
                    kwargs = dict(zip(names, values))
                    suite.addTest(unittest.FunctionTestCase(
                        lambda fn=fn, kwargs=kwargs: fn(**kwargs),
                        description=f"{name}[{i}]"))
            else:
                suite.addTest(unittest.FunctionTestCase(fn))
    return suite
