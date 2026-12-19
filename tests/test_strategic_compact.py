"""Tests for capri_runtime.strategic_compact (S358)."""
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


from capri_runtime.strategic_compact import (
    resolve_window,
    context_threshold,
    ContextSignal,
    context_signal,
    tool_count_signal,
    PHASE_DECISIONS,
    phase_decision,
    CompactDecision,
    suggest_compact,
    DEFAULT_WINDOW,
    LARGE_WINDOW,
)


# --- resolve_window --------------------------------------------------

def test_resolve_window_default():
    assert resolve_window() == DEFAULT_WINDOW


def test_resolve_window_explicit_override():
    assert resolve_window(explicit_window=400000) == 400000
    # explicit override wins over model marker
    assert resolve_window(explicit_window=400000, model_id="claude-1m") == 400000


def test_resolve_window_one_million_marker():
    assert resolve_window(model_id="claude-1m") == LARGE_WINDOW
    assert resolve_window(model_id="model [1m]") == LARGE_WINDOW


def test_resolve_window_large_family():
    assert resolve_window(model_id="opus-400k") == 400000


def test_resolve_window_observed_tokens():
    assert resolve_window(observed_tokens=250000) == 250000


def test_resolve_window_native_budget():
    assert resolve_window(native_budget=300000) == 300000


# --- context_threshold ----------------------------------------------

def test_context_threshold_200k():
    assert context_threshold(DEFAULT_WINDOW) == 160000


def test_context_threshold_1m():
    assert context_threshold(LARGE_WINDOW) == 250000


def test_context_threshold_native_budget_cap():
    # 80% of 100000 = 80000, below the 160k default
    assert context_threshold(DEFAULT_WINDOW, native_budget=100000) == 80000


def test_context_threshold_explicit():
    assert context_threshold(DEFAULT_WINDOW, explicit_threshold=120000) == 120000


def test_context_threshold_zero_disables():
    assert context_threshold(DEFAULT_WINDOW, explicit_threshold=0) == 0


# --- context_signal --------------------------------------------------

def test_context_signal_below_threshold():
    s = context_signal(150000, DEFAULT_WINDOW, 160000)
    assert s.fires is False


def test_context_signal_at_threshold():
    s = context_signal(160000, DEFAULT_WINDOW, 160000)
    assert s.fires is True


def test_context_signal_reminder_on_growth():
    s = context_signal(200000, DEFAULT_WINDOW, 160000)
    assert s.fires is True
    assert s.reminder is True


def test_context_signal_re_reminder_after_interval():
    s = context_signal(220000, DEFAULT_WINDOW, 160000,
                       interval=60000, last_suggested=160000)
    assert s.fires is True and s.reminder is True
    s2 = context_signal(210000, DEFAULT_WINDOW, 160000,
                        interval=60000, last_suggested=160000)
    assert s2.fires is False


def test_context_signal_threshold_zero_disabled():
    s = context_signal(999999, DEFAULT_WINDOW, 0)
    assert s.fires is False


# --- tool_count_signal -----------------------------------------------

def test_tool_count_below_threshold():
    assert tool_count_signal(49) is False


def test_tool_count_at_threshold():
    assert tool_count_signal(50) is True


def test_tool_count_re_reminder():
    assert tool_count_signal(75, last_suggested=50) is True
    assert tool_count_signal(74, last_suggested=50) is False


# --- phase_decision --------------------------------------------------

def test_phase_decision_compact():
    assert phase_decision("research_to_planning") == "compact"
    assert phase_decision("planning_to_implementation") == "compact"
    assert phase_decision("debugging_to_next_feature") == "compact"
    assert phase_decision("after_failed_approach") == "compact"


def test_phase_decision_maybe():
    assert phase_decision("implementation_to_testing") == "maybe"


def test_phase_decision_no():
    assert phase_decision("mid_implementation") == "no"
    assert phase_decision("unknown_phase") == "no"


def test_phase_table_size():
    assert len(PHASE_DECISIONS) == 6


# --- suggest_compact -------------------------------------------------

def test_suggest_compact_no_signal():
    d = suggest_compact(context_tokens=1000, tool_calls=10)
    assert d.suggest is False
    assert d.reason == "none"
    assert d.context_fires is False
    assert d.tool_fires is False


def test_suggest_compact_context_signal():
    d = suggest_compact(context_tokens=160000, tool_calls=10)
    assert d.suggest is True
    assert d.reason == "context_size"
    assert d.context_fires is True


def test_suggest_compact_tool_signal():
    d = suggest_compact(context_tokens=1000, tool_calls=50)
    assert d.suggest is True
    assert d.reason == "tool_count"


def test_suggest_compact_phase_signal():
    d = suggest_compact(context_tokens=1000, tool_calls=10,
                        phase_transition="research_to_planning")
    assert d.suggest is True
    assert d.reason == "phase_transition"
    assert d.phase == "compact"


def test_suggest_compact_combined():
    d = suggest_compact(context_tokens=160000, tool_calls=50,
                        phase_transition="research_to_planning")
    assert d.suggest is True
    assert d.reason == "context_size+tool_count+phase_transition"


def test_suggest_compact_maybe_does_not_trigger():
    d = suggest_compact(context_tokens=1000, tool_calls=10,
                        phase_transition="implementation_to_testing")
    assert d.suggest is False
    assert d.phase == "maybe"


def test_compact_decision_frozen():
    d = suggest_compact(context_tokens=1000, tool_calls=10)
    with pytest.raises(Exception):
        d.suggest = True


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
