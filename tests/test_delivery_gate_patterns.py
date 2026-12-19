"""Tests for delivery_gate_patterns."""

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


from capri_runtime import delivery_gate_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_RATIONALIZE, m.AREA_LEARNING, m.AREA_DISK,
        m.AREA_BOUND, m.AREA_GROWTH, m.AREA_DETERMINISTIC,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_RATIONALIZE", "AREA_LEARNING", "AREA_DISK",
        "AREA_BOUND", "AREA_GROWTH", "AREA_DETERMINISTIC",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('check rationalization patterns in the transcript tail') == m.AREA_RATIONALIZE
    assert m.classify_pattern_area('verify learning library freshness on complex tasks') == m.AREA_LEARNING
    assert m.classify_pattern_area('check disk space on every stop hook run') == m.AREA_DISK
    assert m.classify_pattern_area('bound the hook to block a stop at most once') == m.AREA_BOUND
    assert m.classify_pattern_area('require growth-log updates on complex tasks') == m.AREA_GROWTH
    assert m.classify_pattern_area('keep gate checks deterministic without ai inference') == m.AREA_DETERMINISTIC


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_RATIONALIZE) == m.IDIOMS[m.AREA_RATIONALIZE]
    assert m.select_idiom(m.AREA_LEARNING) == m.IDIOMS[m.AREA_LEARNING]
    assert m.select_idiom(m.AREA_DISK) == m.IDIOMS[m.AREA_DISK]
    assert m.select_idiom(m.AREA_BOUND) == m.IDIOMS[m.AREA_BOUND]
    assert m.select_idiom(m.AREA_GROWTH) == m.IDIOMS[m.AREA_GROWTH]
    assert m.select_idiom(m.AREA_DETERMINISTIC) == m.IDIOMS[m.AREA_DETERMINISTIC]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('a rationalization pattern treated as a blocking condition', ['rationalization_block'])),
        (('stale learning libraries ignored on a complex task', ['stale_libs_ignored'])),
        (('the disk space check skipped on a stop hook', ['disk_check_skipped'])),
        (('the hook blocking a stop without a bound on repeated blocks', ['no_stop_bound'])),
        (('growth-log updates skipped while other libraries are touched', ['growth_log_skipped'])),
        (('ai inference used inside the mechanical gate checks', ['inference_in_gate'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The gate checks rationalization patterns, verifies learning freshness on complex tasks, and bounds each stop to one block.') == []


def test_review_is_frozen_dataclass():
    review = m.review_delivery_gate_code('The gate checks rationalization patterns, verifies learning freshness on complex tasks, and bounds each stop to one block.')
    assert review.area == m.classify_pattern_area('The gate checks rationalization patterns, verifies learning freshness on complex tasks, and bounds each stop to one block.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_delivery_gate_code('The gate checks rationalization patterns, verifies learning freshness on complex tasks, and bounds each stop to one block.')
    out = m.format_review(review)
    assert "# Delivery Gate Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['a rationalization pattern treated as a blocking condition', 'stale learning libraries ignored on a complex task', 'the disk space check skipped on a stop hook', 'the hook blocking a stop without a bound on repeated blocks', 'growth-log updates skipped while other libraries are touched', 'ai inference used inside the mechanical gate checks'])
    review = m.review_delivery_gate_code(code)
    assert set(review.anti_patterns) == {'stale_libs_ignored', 'inference_in_gate', 'rationalization_block', 'no_stop_bound', 'growth_log_skipped', 'disk_check_skipped'}


def test_delivery_gate_patterns_rationalization_check_decision():
    import capri_runtime.delivery_gate_patterns as m
    r1 = m.delivery_gate_patterns_rationalization_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.delivery_gate_patterns_rationalization_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_delivery_gate_patterns_learning_freshness_decision():
    import capri_runtime.delivery_gate_patterns as m
    r1 = m.delivery_gate_patterns_learning_freshness_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.delivery_gate_patterns_learning_freshness_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_delivery_gate_patterns_disk_space_check_decision():
    import capri_runtime.delivery_gate_patterns as m
    r1 = m.delivery_gate_patterns_disk_space_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.delivery_gate_patterns_disk_space_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_delivery_gate_patterns_stop_bound_decision():
    import capri_runtime.delivery_gate_patterns as m
    r1 = m.delivery_gate_patterns_stop_bound_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.delivery_gate_patterns_stop_bound_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_delivery_gate_patterns_growth_log_decision():
    import capri_runtime.delivery_gate_patterns as m
    r1 = m.delivery_gate_patterns_growth_log_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.delivery_gate_patterns_growth_log_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_delivery_gate_patterns_deterministic_gate_decision():
    import capri_runtime.delivery_gate_patterns as m
    r1 = m.delivery_gate_patterns_deterministic_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.delivery_gate_patterns_deterministic_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_delivery_gate_patterns_anti_rationalization_block_decision():
    import capri_runtime.delivery_gate_patterns as m
    r1 = m.delivery_gate_patterns_anti_rationalization_block_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.delivery_gate_patterns_anti_rationalization_block_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_delivery_gate_patterns_anti_stale_libs_ignored_decision():
    import capri_runtime.delivery_gate_patterns as m
    r1 = m.delivery_gate_patterns_anti_stale_libs_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.delivery_gate_patterns_anti_stale_libs_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_delivery_gate_patterns_anti_disk_check_skipped_decision():
    import capri_runtime.delivery_gate_patterns as m
    r1 = m.delivery_gate_patterns_anti_disk_check_skipped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.delivery_gate_patterns_anti_disk_check_skipped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_delivery_gate_patterns_anti_no_stop_bound_decision():
    import capri_runtime.delivery_gate_patterns as m
    r1 = m.delivery_gate_patterns_anti_no_stop_bound_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.delivery_gate_patterns_anti_no_stop_bound_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_delivery_gate_patterns_anti_growth_log_skipped_decision():
    import capri_runtime.delivery_gate_patterns as m
    r1 = m.delivery_gate_patterns_anti_growth_log_skipped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.delivery_gate_patterns_anti_growth_log_skipped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_delivery_gate_patterns_anti_inference_in_gate_decision():
    import capri_runtime.delivery_gate_patterns as m
    r1 = m.delivery_gate_patterns_anti_inference_in_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.delivery_gate_patterns_anti_inference_in_gate_decision(False)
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
