"""Tests for capri_runtime.ai_regression_testing (S326)."""
import contextlib
class _PytestShim:
    @staticmethod
    @contextlib.contextmanager
    def raises(exc):
        try:
            yield
        except exc:
            return
        raise AssertionError(f"expected {exc.__name__}")
pytest = _PytestShim()

from capri_runtime.ai_regression_testing import (
    AiRegressionError, RegressionSuite, check_parity, check_required_fields,
)

REQUIRED = ("id", "email", "notification_settings")


# --- required fields / parity ------------------------------------------

def test_required_fields_missing():
    assert check_required_fields({"id": 1, "email": "a@b"}, REQUIRED) == (
        "notification_settings",)


def test_required_fields_all_present():
    assert check_required_fields(
        {"id": 1, "email": "a@b", "notification_settings": None}, REQUIRED) == ()


def test_parity_symmetric_difference():
    assert check_parity({"a": 1, "b": 2}, {"a": 1, "c": 3}) == ("b", "c")


def test_parity_match():
    assert check_parity({"a": 1}, {"a": 1}) == ()


# --- snapshot checks ---------------------------------------------------

def test_matching_snapshot():
    s = RegressionSuite()
    s.record("profile", {"id": 1, "total": 10.0, "status": "paid"})
    r = s.check("profile", {"id": 1, "total": 10.0, "status": "paid"})
    assert r.matched and r.clean


def test_missing_field_drift():
    s = RegressionSuite()
    s.record("profile", {"id": 1, "total": 10.0, "status": "paid"})
    r = s.check("profile", {"id": 1, "total": 10.0})
    assert not r.matched
    assert any(d.field == "status" and d.kind == "missing" for d in r.drift)


def test_numeric_tolerance_within():
    s = RegressionSuite()
    s.record("p", {"total": 10.0})
    assert s.check("p", {"total": 10.4}, numeric_tolerance=0.5).clean


def test_numeric_tolerance_beyond():
    s = RegressionSuite()
    s.record("p", {"total": 10.0})
    r = s.check("p", {"total": 11.0}, numeric_tolerance=0.5)
    assert any(d.field == "total" and d.kind == "value" for d in r.drift)


def test_extra_field_drift():
    s = RegressionSuite()
    s.record("profile", {"id": 1, "total": 10.0, "status": "paid"})
    r = s.check("profile", {"id": 1, "total": 10.0, "status": "paid", "extra": 9})
    assert any(d.field == "extra" and d.kind == "extra" for d in r.drift)


def test_non_numeric_value_drift():
    s = RegressionSuite()
    s.record("profile", {"id": 1, "total": 10.0, "status": "paid"})
    r = s.check("profile", {"id": 1, "total": 10.0, "status": "shipped"})
    assert any(d.field == "status" and d.kind == "value" for d in r.drift)


def test_bool_value_change_is_drift():
    s = RegressionSuite()
    s.record("p", {"flag": True})
    # bool vs bool exact match -> clean
    assert s.check("p", {"flag": True}).clean
    # a genuine boolean value change -> value drift
    r = s.check("p", {"flag": False})
    assert any(d.field == "flag" and d.kind == "value" for d in r.drift)


# --- suite bookkeeping -------------------------------------------------

def test_bounded_fifo():
    s = RegressionSuite(max_snapshots=2)
    for n in ("a", "b", "c"):
        s.record(n, {"x": 1})
    assert [n for n in s.snapshots] == ["b", "c"]
    assert s.count == 2


def test_snapshots_and_count():
    s = RegressionSuite()
    s.record("a", {"x": 1})
    assert s.count == 1 and s.snapshots == ("a",)


# --- errors ------------------------------------------------------------

def test_missing_snapshot():
    s = RegressionSuite()
    with pytest.raises(AiRegressionError):
        s.check("nope", {"id": 1})


def test_duplicate_snapshot():
    s = RegressionSuite()
    s.record("p", {"x": 1})
    with pytest.raises(AiRegressionError):
        s.record("p", {"x": 1})


def test_bad_tolerance():
    s = RegressionSuite()
    s.record("p", {"x": 1})
    with pytest.raises(AiRegressionError):
        s.check("p", {"x": 1}, numeric_tolerance=-1)
    with pytest.raises(AiRegressionError):
        s.check("p", {"x": 1}, numeric_tolerance="high")


def test_bad_required():
    with pytest.raises(AiRegressionError):
        check_required_fields({}, ())
    with pytest.raises(AiRegressionError):
        check_required_fields({}, ("a", 1))


def test_bad_parity():
    with pytest.raises(AiRegressionError):
        check_parity("no", {"a": 1})


def test_bad_suite():
    with pytest.raises(AiRegressionError):
        RegressionSuite(max_snapshots=0)
    with pytest.raises(AiRegressionError):
        RegressionSuite(max_snapshots=300)


def test_bad_name():
    s = RegressionSuite()
    with pytest.raises(AiRegressionError):
        s.record("", {"x": 1})

import unittest as _ut
class _ArenaTests(_ut.TestCase):
    pass
for _n,_f in list(globals().items()):
    if _n.startswith("test_") and callable(_f):
        setattr(_ArenaTests,_n,lambda self,_f=_f:_f())
del _ut,_n,_f
