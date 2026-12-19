"""Tests for capri_runtime.delivery_gate (S325)."""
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


from capri_runtime.delivery_gate import (
    DeliveryGateError, GateStatus, evaluate_delivery_gate,
)

LIBS = {"growth-log": True, "decisions": True, "output-index": True,
        "ratings-tracker": True, "tooling_capabilities": True}


# --- pass / block / warn ----------------------------------------------

def test_simple_session_pass():
    d = evaluate_delivery_gate(edit_count=1, disk_free_gb=100,
                               libs_updated=LIBS, growth_log_updated=True)
    assert d.status == GateStatus.PASS
    assert not d.blocking and d.passed


def test_complex_task_learning_captured_pass():
    libs = dict(LIBS, ratings_tracker=False, tooling_capabilities=False)
    d = evaluate_delivery_gate(edit_count=5, disk_free_gb=100,
                               libs_updated=libs, growth_log_updated=True)
    assert d.status == GateStatus.PASS


def test_complex_task_no_learning_blocks():
    libs = {k: False for k in LIBS}
    d = evaluate_delivery_gate(edit_count=4, disk_free_gb=100,
                               libs_updated=libs, growth_log_updated=False)
    assert d.status == GateStatus.BLOCK and d.blocking


def test_low_disk_blocks():
    d = evaluate_delivery_gate(edit_count=1, disk_free_gb=12,
                               libs_updated=LIBS, growth_log_updated=True)
    assert d.status == GateStatus.BLOCK


def test_disk_warning_band():
    d = evaluate_delivery_gate(edit_count=1, disk_free_gb=20,
                               libs_updated=LIBS, growth_log_updated=True)
    assert d.status == GateStatus.WARN and not d.blocking


def test_disk_reminder_band():
    d = evaluate_delivery_gate(edit_count=1, disk_free_gb=40,
                               libs_updated=LIBS, growth_log_updated=True)
    assert d.status == GateStatus.PASS
    assert len(d.reminders) == 1


def test_rationalization_warns_only():
    d = evaluate_delivery_gate(edit_count=1, disk_free_gb=100,
                               libs_updated=LIBS, growth_log_updated=True,
                               rationalization_hits=("skip tests for now",))
    assert d.status == GateStatus.WARN and not d.blocking


def test_stop_hook_active_short_circuits():
    libs = {k: False for k in LIBS}
    d = evaluate_delivery_gate(edit_count=4, disk_free_gb=12,
                               libs_updated=libs, growth_log_updated=False,
                               stop_hook_active=True)
    assert d.status == GateStatus.PASS


def test_no_memory_dir_warns_not_blocks():
    d = evaluate_delivery_gate(edit_count=5, disk_free_gb=100,
                               libs_updated=LIBS, growth_log_updated=False,
                               memory_dir_exists=False)
    assert d.status == GateStatus.WARN and not d.blocking
    assert any("memory directory" in w for w in d.warnings)


def test_growth_log_stale_blocks_even_below_three():
    libs = dict(LIBS, decisions=False)  # 1 stale, growth-log updated
    d = evaluate_delivery_gate(edit_count=4, disk_free_gb=100,
                               libs_updated=libs, growth_log_updated=False)
    assert d.status == GateStatus.BLOCK


def test_simple_task_stale_libs_warns():
    libs = dict(LIBS, decisions=False)
    d = evaluate_delivery_gate(edit_count=1, disk_free_gb=100,
                               libs_updated=libs, growth_log_updated=True)
    assert d.status == GateStatus.WARN and not d.blocking


def test_complex_threshold_boundary():
    # edit_count exactly at threshold is complex.
    libs = {k: False for k in LIBS}
    d = evaluate_delivery_gate(edit_count=3, disk_free_gb=100,
                               libs_updated=libs, growth_log_updated=False)
    assert d.status == GateStatus.BLOCK


# --- errors ------------------------------------------------------------

def test_bad_edit_count():
    with pytest.raises(DeliveryGateError):
        evaluate_delivery_gate("x", 100, LIBS, True)


def test_bad_disk():
    with pytest.raises(DeliveryGateError):
        evaluate_delivery_gate(1, "high", LIBS, True)


def test_bad_libs():
    with pytest.raises(DeliveryGateError):
        evaluate_delivery_gate(1, 100, "not-a-dict", True)
    with pytest.raises(DeliveryGateError):
        evaluate_delivery_gate(1, 100, {"a": "yes"}, True)


def test_bad_growth_log():
    with pytest.raises(DeliveryGateError):
        evaluate_delivery_gate(1, 100, LIBS, "yes")


def test_bad_bools():
    with pytest.raises(DeliveryGateError):
        evaluate_delivery_gate(1, 100, LIBS, True, memory_dir_exists="yes")
    with pytest.raises(DeliveryGateError):
        evaluate_delivery_gate(1, 100, LIBS, True,
                               stop_hook_active="yes")


def test_bad_rationalization_hits():
    with pytest.raises(DeliveryGateError):
        evaluate_delivery_gate(1, 100, LIBS, True,
                               rationalization_hits=["not-a-tuple"])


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
