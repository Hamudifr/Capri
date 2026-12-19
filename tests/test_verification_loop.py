"""Tests for capri_runtime.verification_loop (S361)."""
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

from capri_runtime.verification_loop import (
    PASS, FAIL, READY, NOT_READY, PhaseResult, VerificationRun,
    TargetAcceptance, VERIFIED, FAILED, NOT_PERFORMED, NOT_APPLICABLE,
    security_scan, diff_review, VerificationReport, build_report,
)


# --- PhaseResult ----------------------------------------------------

def test_phase_result_pass():
    p = PhaseResult("build", PASS)
    assert p.passed is True


def test_phase_result_fail():
    p = PhaseResult("types", FAIL, "3 errors", count=3)
    assert p.passed is False


def test_phase_result_frozen():
    p = PhaseResult("build", PASS)
    with pytest.raises(Exception):
        p.status = FAIL


# --- VerificationRun ------------------------------------------------

def _all_pass_run():
    run = VerificationRun()
    run.run_phase("build", lambda: PhaseResult("build", PASS))
    run.run_phase("types", lambda: PhaseResult("types", PASS))
    run.run_phase("lint", lambda: PhaseResult("lint", PASS))
    run.run_phase("tests", lambda: PhaseResult("tests", PASS, "5/5 passed, 90% coverage"))
    run.run_phase("security", lambda: PhaseResult("security", PASS))
    run.run_phase("diff", lambda: PhaseResult("diff", PASS, "2 files", count=2))
    return run


def test_run_all_pass():
    run = _all_pass_run()
    assert run.overall == READY
    assert run.stopped_at() is None


def test_run_build_failure_short_circuits():
    run = VerificationRun()
    run.run_phase("build", lambda: PhaseResult("build", FAIL, "compile error"))
    assert run.overall == NOT_READY
    assert run.stopped_at() == "build"
    assert run.build_result.passed is False


def test_run_later_phase_failure():
    run = VerificationRun()
    run.run_phase("build", lambda: PhaseResult("build", PASS))
    run.run_phase("types", lambda: PhaseResult("types", PASS))
    run.run_phase("lint", lambda: PhaseResult("lint", FAIL, "2 warnings", count=2))
    assert run.overall == NOT_READY
    assert run.stopped_at() == "lint"


def test_run_empty_not_ready():
    run = VerificationRun()
    assert run.overall == NOT_READY


def test_run_build_result_accessor():
    run = _all_pass_run()
    assert run.build_result is not None
    assert run.build_result.name == "build"


# --- security_scan --------------------------------------------------

def test_security_scan_clean():
    files = [("src/a.ts", "const x = 1;\nconsole.error('x');\n")]
    r = security_scan(files)
    assert r.status == PASS
    assert r.count == 0


def test_security_scan_finds_secrets():
    files = [("src/a.ts", "const key = 'sk-abcdefghijklmnopqrstuvwxyz123456'\n")]
    r = security_scan(files)
    assert r.status == FAIL
    assert r.count >= 1


def test_security_scan_finds_console_log():
    files = [("src/a.tsx", "console.log('debug')\n")]
    r = security_scan(files)
    assert r.status == FAIL
    assert r.count == 1


def test_security_scan_multiple_issues():
    files = [("src/a.ts", "const k = 'sk-abcdefghijklmnopqrstuvwxyz123456'\nconsole.log('x')\n"),
             ("src/b.ts", "api_key = 'abc123'\n")]
    r = security_scan(files)
    assert r.status == FAIL
    assert r.count == 3


# --- diff_review ----------------------------------------------------

def test_diff_review_with_files():
    r = diff_review(["src/a.ts", "src/b.ts"])
    assert r.status == PASS
    assert r.count == 2


def test_diff_review_empty():
    r = diff_review([])
    assert r.status == FAIL


# --- TargetAcceptance ----------------------------------------------

def test_target_acceptance_verified():
    ta = TargetAcceptance(VERIFIED, environment="staging", version="1.2.3",
                          evidence="smoke passed", next_step="merge")
    assert ta.verdict == VERIFIED


def test_target_acceptance_frozen():
    ta = TargetAcceptance(VERIFIED)
    with pytest.raises(Exception):
        ta.verdict = FAILED


# --- build_report / format ------------------------------------------

def test_report_all_pass_format():
    run = _all_pass_run()
    ta = TargetAcceptance(VERIFIED, environment="staging", version="1.2.3")
    report = build_report(run, ta)
    text = report.format()
    assert "VERIFICATION REPORT" in text
    assert "Build:" in text and "[PASS]" in text
    assert "Overall:   [READY] for PR" in text
    assert "Target:    [VERIFIED]" in text
    assert "Next permitted step:" in text


def test_report_build_failure_format():
    run = VerificationRun()
    run.run_phase("build", lambda: PhaseResult("build", FAIL, "compile error"))
    ta = TargetAcceptance(NOT_PERFORMED, next_step="fix build")
    report = build_report(run, ta)
    text = report.format()
    assert "Overall:   [NOT READY] for PR" in text
    assert "[FAIL]" in text


def test_report_tests_detail_shown():
    run = _all_pass_run()
    report = build_report(run, TargetAcceptance(NOT_APPLICABLE))
    text = report.format()
    assert "5/5 passed" in text


def test_report_next_step_default():
    run = _all_pass_run()
    report = build_report(run, TargetAcceptance(NOT_APPLICABLE))
    assert report.next_step == "none"


def test_report_next_step_override():
    run = _all_pass_run()
    report = build_report(run, TargetAcceptance(NOT_PERFORMED), next_step="run staging smoke")
    assert report.next_step == "run staging smoke"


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
