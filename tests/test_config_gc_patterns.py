"""Tests for config_gc_patterns.

Arena blob 4a24efe0; test-harness shim only (CI runs unittest, no pytest):
assertions unchanged, parametrize expanded by load_tests.
"""
import contextlib
import unittest


class _Mark:
    @staticmethod
    def parametrize(argnames, argvalues):
        def deco(fn):
            fn._params = (argnames, argvalues)
            return fn
        return deco


class _PytestShim:
    mark = _Mark()

    @staticmethod
    @contextlib.contextmanager
    def raises(exc):
        try:
            yield
        except exc:
            return
        raise AssertionError(f"expected {exc}")


pytest = _PytestShim()

from capri_runtime import config_gc_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_SCAN, m.AREA_RANK, m.AREA_CONFIRM,
        m.AREA_SOFTDELETE, m.AREA_LOG, m.AREA_REPORT,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_SCAN", "AREA_RANK", "AREA_CONFIRM",
        "AREA_SOFTDELETE", "AREA_LOG", "AREA_REPORT",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('scan every channel for stale and redundant items') == m.AREA_SCAN
    assert m.classify_pattern_area('rank candidates by confidence and present a table') == m.AREA_RANK
    assert m.classify_pattern_area('confirm each candidate deletion individually') == m.AREA_CONFIRM
    assert m.classify_pattern_area('rename or move confirmed items to trash first') == m.AREA_SOFTDELETE
    assert m.classify_pattern_area('append every action to the gc log with undo steps') == m.AREA_LOG
    assert m.classify_pattern_area('report reclaimed size and suggest the next review') == m.AREA_REPORT


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_SCAN) == m.IDIOMS[m.AREA_SCAN]
    assert m.select_idiom(m.AREA_RANK) == m.IDIOMS[m.AREA_RANK]
    assert m.select_idiom(m.AREA_CONFIRM) == m.IDIOMS[m.AREA_CONFIRM]
    assert m.select_idiom(m.AREA_SOFTDELETE) == m.IDIOMS[m.AREA_SOFTDELETE]
    assert m.select_idiom(m.AREA_LOG) == m.IDIOMS[m.AREA_LOG]
    assert m.select_idiom(m.AREA_REPORT) == m.IDIOMS[m.AREA_REPORT]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('deletion approved in bulk for many items at once', ['bulk_approval'])),
        (('items hard-deleted on the first pass without an undo path', ['hard_delete_first'])),
        (('old items treated as dead without human confirmation', ['old_means_dead'])),
        (('contradicting memory files merged by deleting the longer one', ['memory_by_truncation'])),
        (('cleanup touching files outside the config scope', ['outside_scope_touch'])),
        (('a cleanup run performed without logging the actions taken', ['no_gc_log'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The scan ranks candidates by confidence, confirms each deletion one by one, and logs every action with an undo path.') == []


def test_review_is_frozen_dataclass():
    review = m.review_config_gc_code('The scan ranks candidates by confidence, confirms each deletion one by one, and logs every action with an undo path.')
    assert review.area == m.classify_pattern_area('The scan ranks candidates by confidence, confirms each deletion one by one, and logs every action with an undo path.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_config_gc_code('The scan ranks candidates by confidence, confirms each deletion one by one, and logs every action with an undo path.')
    out = m.format_review(review)
    assert "# Config GC Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['deletion approved in bulk for many items at once', 'items hard-deleted on the first pass without an undo path', 'old items treated as dead without human confirmation', 'contradicting memory files merged by deleting the longer one', 'cleanup touching files outside the config scope', 'a cleanup run performed without logging the actions taken'])
    review = m.review_config_gc_code(code)
    assert set(review.anti_patterns) == {'old_means_dead', 'hard_delete_first', 'no_gc_log', 'outside_scope_touch', 'memory_by_truncation', 'bulk_approval'}


def test_config_gc_patterns_scan_channels_decision():
    import capri_runtime.config_gc_patterns as m
    r1 = m.config_gc_patterns_scan_channels_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.config_gc_patterns_scan_channels_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_config_gc_patterns_rank_candidates_decision():
    import capri_runtime.config_gc_patterns as m
    r1 = m.config_gc_patterns_rank_candidates_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.config_gc_patterns_rank_candidates_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_config_gc_patterns_confirm_each_decision():
    import capri_runtime.config_gc_patterns as m
    r1 = m.config_gc_patterns_confirm_each_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.config_gc_patterns_confirm_each_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_config_gc_patterns_soft_delete_decision():
    import capri_runtime.config_gc_patterns as m
    r1 = m.config_gc_patterns_soft_delete_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.config_gc_patterns_soft_delete_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_config_gc_patterns_gc_log_decision():
    import capri_runtime.config_gc_patterns as m
    r1 = m.config_gc_patterns_gc_log_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.config_gc_patterns_gc_log_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_config_gc_patterns_report_run_decision():
    import capri_runtime.config_gc_patterns as m
    r1 = m.config_gc_patterns_report_run_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.config_gc_patterns_report_run_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_config_gc_patterns_anti_bulk_approval_decision():
    import capri_runtime.config_gc_patterns as m
    r1 = m.config_gc_patterns_anti_bulk_approval_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.config_gc_patterns_anti_bulk_approval_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_config_gc_patterns_anti_hard_delete_first_decision():
    import capri_runtime.config_gc_patterns as m
    r1 = m.config_gc_patterns_anti_hard_delete_first_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.config_gc_patterns_anti_hard_delete_first_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_config_gc_patterns_anti_old_means_dead_decision():
    import capri_runtime.config_gc_patterns as m
    r1 = m.config_gc_patterns_anti_old_means_dead_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.config_gc_patterns_anti_old_means_dead_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_config_gc_patterns_anti_memory_by_truncation_decision():
    import capri_runtime.config_gc_patterns as m
    r1 = m.config_gc_patterns_anti_memory_by_truncation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.config_gc_patterns_anti_memory_by_truncation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_config_gc_patterns_anti_outside_scope_touch_decision():
    import capri_runtime.config_gc_patterns as m
    r1 = m.config_gc_patterns_anti_outside_scope_touch_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.config_gc_patterns_anti_outside_scope_touch_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_config_gc_patterns_anti_no_gc_log_decision():
    import capri_runtime.config_gc_patterns as m
    r1 = m.config_gc_patterns_anti_no_gc_log_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.config_gc_patterns_anti_no_gc_log_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def load_tests(loader, tests, pattern):
    suite = unittest.TestSuite()
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            if hasattr(fn, "_params"):
                argnames, argvalues = fn._params
                names = list(argnames)
                for i, values in enumerate(argvalues):
                    kwargs = dict(zip(names, values))
                    suite.addTest(unittest.FunctionTestCase(
                        lambda fn=fn, kwargs=kwargs: fn(**kwargs),
                        description=f"{name}[{i}]"))
            else:
                suite.addTest(unittest.FunctionTestCase(fn))
    return suite
