"""Tests for strategic_compact_patterns."""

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


from capri_runtime import strategic_compact_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_TIMING, m.AREA_SIGNALS, m.AREA_SURVIVES,
        m.AREA_HOOKS, m.AREA_TOKEN, m.AREA_WRITE,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_TIMING", "AREA_SIGNALS", "AREA_SURVIVES",
        "AREA_HOOKS", "AREA_TOKEN", "AREA_WRITE",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Compaction timing decides which phase transitions are safe for compacting.') == m.AREA_TIMING
    assert m.classify_pattern_area('Trigger signals use context size and tool count to prompt a compact suggestion.') == m.AREA_SIGNALS
    assert m.classify_pattern_area('What survives lists CLAUDE.md, files, memory, and git state after compaction.') == m.AREA_SURVIVES
    assert m.classify_pattern_area('Hook setup installs the PreToolUse suggest-compact hook to signal automatically.') == m.AREA_HOOKS
    assert m.classify_pattern_area('Token optimization reduces baseline context with trigger-table lazy loading.') == m.AREA_TOKEN
    assert m.classify_pattern_area('Write before compacting saves the plan to a file so it persists.') == m.AREA_WRITE


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_TIMING) == m.IDIOMS[m.AREA_TIMING]
    assert m.select_idiom(m.AREA_SIGNALS) == m.IDIOMS[m.AREA_SIGNALS]
    assert m.select_idiom(m.AREA_SURVIVES) == m.IDIOMS[m.AREA_SURVIVES]
    assert m.select_idiom(m.AREA_HOOKS) == m.IDIOMS[m.AREA_HOOKS]
    assert m.select_idiom(m.AREA_TOKEN) == m.IDIOMS[m.AREA_TOKEN]
    assert m.select_idiom(m.AREA_WRITE) == m.IDIOMS[m.AREA_WRITE]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('compaction triggered in the middle of implementation work', ['mid_implementation'])),
        (('compact suggestion issued without context-size or tool-count signals', ['no_signal'])),
        (('compaction relies on the todo list surviving as the durable record', ['assume_todo_survives'])),
        (('compact guidance offered with no PreToolUse hook installed', ['hook_missing'])),
        (('full skill content loaded at session start instead of lazily', ['eager_load'])),
        (('compaction run without saving the plan or context to a file', ['compact_without_save'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Compact after planning or debugging, never mid-implementation; Let the hook signal compacting from context size and tool-count signals; Remember that CLAUDE.md, files, memory, and git state survive compaction; Install the PreToolUse suggest-compact.js hook to suggest compaction automatically; Reduce baseline context with trigger-table lazy loading and duplicate detection; Write the plan to a file before compacting so it persists') == []


def test_review_is_frozen_dataclass():
    review = m.review_strategic_compact_code('Compact after planning or debugging, never mid-implementation; Let the hook signal compacting from context size and tool-count signals; Remember that CLAUDE.md, files, memory, and git state survive compaction; Install the PreToolUse suggest-compact.js hook to suggest compaction automatically; Reduce baseline context with trigger-table lazy loading and duplicate detection; Write the plan to a file before compacting so it persists')
    assert review.area == m.classify_pattern_area('Compact after planning or debugging, never mid-implementation; Let the hook signal compacting from context size and tool-count signals; Remember that CLAUDE.md, files, memory, and git state survive compaction; Install the PreToolUse suggest-compact.js hook to suggest compaction automatically; Reduce baseline context with trigger-table lazy loading and duplicate detection; Write the plan to a file before compacting so it persists')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_strategic_compact_code('Compact after planning or debugging, never mid-implementation; Let the hook signal compacting from context size and tool-count signals; Remember that CLAUDE.md, files, memory, and git state survive compaction; Install the PreToolUse suggest-compact.js hook to suggest compaction automatically; Reduce baseline context with trigger-table lazy loading and duplicate detection; Write the plan to a file before compacting so it persists')
    out = m.format_review(review)
    assert "# Strategic Compact Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['compaction triggered in the middle of implementation work', 'compact suggestion issued without context-size or tool-count signals', 'compaction relies on the todo list surviving as the durable record', 'compact guidance offered with no PreToolUse hook installed', 'full skill content loaded at session start instead of lazily', 'compaction run without saving the plan or context to a file'])
    review = m.review_strategic_compact_code(code)
    assert set(review.anti_patterns) == {'eager_load', 'assume_todo_survives', 'no_signal', 'hook_missing', 'compact_without_save', 'mid_implementation'}


def test_strategic_compact_patterns_compaction_timing_decision():
    import capri_runtime.strategic_compact_patterns as m
    r1 = m.strategic_compact_patterns_compaction_timing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.strategic_compact_patterns_compaction_timing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_strategic_compact_patterns_trigger_signals_decision():
    import capri_runtime.strategic_compact_patterns as m
    r1 = m.strategic_compact_patterns_trigger_signals_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.strategic_compact_patterns_trigger_signals_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_strategic_compact_patterns_what_survives_decision():
    import capri_runtime.strategic_compact_patterns as m
    r1 = m.strategic_compact_patterns_what_survives_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.strategic_compact_patterns_what_survives_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_strategic_compact_patterns_hook_setup_decision():
    import capri_runtime.strategic_compact_patterns as m
    r1 = m.strategic_compact_patterns_hook_setup_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.strategic_compact_patterns_hook_setup_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_strategic_compact_patterns_token_optimization_decision():
    import capri_runtime.strategic_compact_patterns as m
    r1 = m.strategic_compact_patterns_token_optimization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.strategic_compact_patterns_token_optimization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_strategic_compact_patterns_write_before_compact_decision():
    import capri_runtime.strategic_compact_patterns as m
    r1 = m.strategic_compact_patterns_write_before_compact_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.strategic_compact_patterns_write_before_compact_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_strategic_compact_patterns_anti_mid_implementation_decision():
    import capri_runtime.strategic_compact_patterns as m
    r1 = m.strategic_compact_patterns_anti_mid_implementation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.strategic_compact_patterns_anti_mid_implementation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_strategic_compact_patterns_anti_no_signal_decision():
    import capri_runtime.strategic_compact_patterns as m
    r1 = m.strategic_compact_patterns_anti_no_signal_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.strategic_compact_patterns_anti_no_signal_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_strategic_compact_patterns_anti_assume_todo_survives_decision():
    import capri_runtime.strategic_compact_patterns as m
    r1 = m.strategic_compact_patterns_anti_assume_todo_survives_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.strategic_compact_patterns_anti_assume_todo_survives_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_strategic_compact_patterns_anti_hook_missing_decision():
    import capri_runtime.strategic_compact_patterns as m
    r1 = m.strategic_compact_patterns_anti_hook_missing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.strategic_compact_patterns_anti_hook_missing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_strategic_compact_patterns_anti_eager_load_decision():
    import capri_runtime.strategic_compact_patterns as m
    r1 = m.strategic_compact_patterns_anti_eager_load_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.strategic_compact_patterns_anti_eager_load_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_strategic_compact_patterns_anti_compact_without_save_decision():
    import capri_runtime.strategic_compact_patterns as m
    r1 = m.strategic_compact_patterns_anti_compact_without_save_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.strategic_compact_patterns_anti_compact_without_save_decision(False)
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
