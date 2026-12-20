"""Tests for capri_runtime.error_handling (S328)."""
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

from capri_runtime.error_handling import (
    AppError, ConflictError, ErrorHandlingError, ErrorResponse, ErrorRouter,
    NotFoundError, RateLimitError, UnauthorizedError, ValidationError,
)


# --- typed errors ------------------------------------------------------

def test_not_found_error():
    e = NotFoundError("User", "abc")
    assert e.code == "NOT_FOUND"
    assert e.status_code == 404
    assert e.message == "User not found: abc"
    assert e.user_message == "User not found."


def test_validation_error():
    e = ValidationError("bad", details=[{"field": "x"}])
    assert e.code == "VALIDATION_ERROR"
    assert e.status_code == 422
    assert e.details == [{"field": "x"}]


def test_unauthorized_error():
    e = UnauthorizedError()
    assert e.code == "UNAUTHORIZED"
    assert e.status_code == 401


def test_rate_limit_error():
    e = RateLimitError(5000)
    assert e.code == "RATE_LIMITED"
    assert e.status_code == 429
    assert e.details == {"retry_after_ms": 5000}


def test_conflict_error():
    e = ConflictError("dup")
    assert e.code == "CONFLICT"
    assert e.status_code == 409


def test_safe_user_message_fallback():
    e = AppError("raw message", "RAW")
    assert e.safe_user_message == "raw message"
    e2 = AppError("raw message", "RAW", user_message="friendly")
    assert e2.safe_user_message == "friendly"


# --- routing -----------------------------------------------------------

def test_route_not_found():
    resp = ErrorRouter().route(NotFoundError("User", "abc"))
    assert isinstance(resp, ErrorResponse)
    assert resp.status_code == 404
    assert resp.code == "NOT_FOUND"
    assert resp.user_message == "User not found."
    assert resp.developer_message == "User not found: abc"


def test_route_uses_error_user_message_by_default():
    resp = ErrorRouter().route(ValidationError("bad"))
    assert resp.status_code == 422
    assert resp.user_message == "Request validation failed."


def test_route_unknown_code_uses_generic_message():
    e = AppError("secret db detail", "DB_ERROR", status_code=500)
    resp = ErrorRouter().route(e)
    assert resp.status_code == 500
    assert resp.user_message == "An unexpected error occurred."
    assert resp.developer_message == "secret db detail"


def test_register_overrides():
    r = ErrorRouter()
    r.register("NOT_FOUND", 410, "Gone.")
    resp = r.route(NotFoundError("User", "abc"))
    assert resp.status_code == 410
    assert resp.user_message == "Gone."


def test_route_keeps_details():
    resp = ErrorRouter().route(RateLimitError(2000))
    assert resp.details == {"retry_after_ms": 2000}


# --- errors ------------------------------------------------------------

def test_bad_message():
    with pytest.raises(ErrorHandlingError):
        AppError("", "X")
    with pytest.raises(ErrorHandlingError):
        AppError("m", "X", user_message="")


def test_bad_code():
    with pytest.raises(ErrorHandlingError):
        AppError("m", "")


def test_bad_status():
    with pytest.raises(ErrorHandlingError):
        AppError("m", "X", status_code=999)
    with pytest.raises(ErrorHandlingError):
        AppError("m", "X", status_code=True)


def test_bad_rate_limit():
    with pytest.raises(ErrorHandlingError):
        RateLimitError(-1)
    with pytest.raises(ErrorHandlingError):
        RateLimitError(True)


def test_bad_register():
    r = ErrorRouter()
    with pytest.raises(ErrorHandlingError):
        r.register("", 404, "x")
    with pytest.raises(ErrorHandlingError):
        r.register("X", 999, "x")
    with pytest.raises(ErrorHandlingError):
        r.register("X", 404, "")


def test_route_wrong_type():
    with pytest.raises(ErrorHandlingError):
        ErrorRouter().route("not-an-error")
    with pytest.raises(ErrorHandlingError):
        ErrorRouter().route(ValueError("x"))


import unittest as _unittest


class ErrorHandlingTests(_unittest.TestCase):
    def test_all_arena_cases(self):
        cases = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
        self.assertEqual(len(cases), 17)
        for case in cases:
            with self.subTest(case=case.__name__):
                case()
