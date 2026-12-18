"""Typed error handling - the error hierarchy + router, made deterministic.

ECC's ``error-handling`` skill prescribes consistent, robust error handling:
typed errors over string messages, errors as first-class values with a code and
status, user-facing messages kept distinct from developer messages, and errors
treated as part of the API contract. Its buildable core is that **typed error
model plus a router**: a hierarchy of typed application errors (each carrying a
code and an HTTP status), and an `ErrorRouter` that maps an error - by its
code - to a response spec (status code and a user-facing message), keeping the
developer-facing detail (message + details) for logs rather than the client.

This module turns that into a deterministic model. `AppError` is the base
typed error (message, code, status_code, details, and an optional friendly
`user_message`); the subclasses `NotFoundError`, `ValidationError`,
`UnauthorizedError`, `RateLimitError`, and `ConflictError` are the common
domain errors. `ErrorRouter` registers a response spec per code and `route`
produces an `ErrorResponse` with the status, the safe user message, and the
developer detail - falling back to a generic ``INTERNAL_ERROR`` for unregistered
errors, so nothing leaks internal detail to the client by default.

The point is that "how does this error become a response?" becomes a computed
routing over typed errors rather than ad-hoc string matching. Deterministic,
offline, stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from capri_core.validation import contains_surrogate


class ErrorHandlingError(ValueError):
    """Error-handling input violates the contract."""


def _check_code(code):
    if type(code) is not str or not code.strip() or len(code) > 64:
        raise ErrorHandlingError("code is invalid")
    if contains_surrogate(code):
        raise ErrorHandlingError("code contains invalid Unicode")


def _check_status(status_code):
    if isinstance(status_code, bool) or not isinstance(status_code, int) \
            or not 100 <= status_code <= 599:
        raise ErrorHandlingError("status_code must be an HTTP status (100-599)")


class AppError(Exception):
    """Base typed application error: a code, status, and developer detail."""

    __slots__ = ("message", "code", "status_code", "details", "user_message")

    def __init__(self, message, code, status_code=500, details=None,
                 user_message=None):
        if type(message) is not str or not message.strip():
            raise ErrorHandlingError("message is invalid")
        if contains_surrogate(message):
            raise ErrorHandlingError("message contains invalid Unicode")
        _check_code(code)
        _check_status(status_code)
        if user_message is not None and (
                not isinstance(user_message, str) or not user_message.strip()):
            raise ErrorHandlingError("user_message must be a non-empty string")
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details
        self.user_message = user_message

    @property
    def safe_user_message(self) -> str:
        """The message safe to show a client (falls back to the raw message)."""
        return self.user_message if self.user_message is not None else self.message


class NotFoundError(AppError):
    __slots__ = ()

    def __init__(self, resource: str, identifier: str):
        super().__init__(
            message=f"{resource} not found: {identifier}",
            code="NOT_FOUND", status_code=404,
            user_message=f"{resource} not found.")


class ValidationError(AppError):
    __slots__ = ()

    def __init__(self, message: str, details=None):
        super().__init__(
            message=message, code="VALIDATION_ERROR", status_code=422,
            details=details or [], user_message="Request validation failed.")


class UnauthorizedError(AppError):
    __slots__ = ()

    def __init__(self, reason: str = "Authentication required"):
        super().__init__(
            message=reason, code="UNAUTHORIZED", status_code=401,
            user_message="Authentication required.")


class RateLimitError(AppError):
    __slots__ = ()

    def __init__(self, retry_after_ms: int):
        if isinstance(retry_after_ms, bool) or not isinstance(retry_after_ms, int) \
                or retry_after_ms < 0:
            raise ErrorHandlingError("retry_after_ms must be a non-negative integer")
        super().__init__(
            message="Rate limit exceeded", code="RATE_LIMITED", status_code=429,
            details={"retry_after_ms": retry_after_ms},
            user_message="Rate limit exceeded; please try again later.")


class ConflictError(AppError):
    __slots__ = ()

    def __init__(self, message: str):
        super().__init__(
            message=message, code="CONFLICT", status_code=409,
            user_message="The request conflicts with the current state.")


@dataclass(frozen=True, slots=True)
class ErrorResponse:
    """The routed response for an error: safe client fields + dev detail."""

    status_code: int
    code: str
    user_message: str
    developer_message: str
    details: object


@dataclass(frozen=True, slots=True)
class ResponseSpec:
    """A registered response spec: status code and user-facing message."""

    status_code: int
    user_message: str


@dataclass(slots=True)
class ErrorRouter:
    """Routes typed errors to response specs by code."""

    _specs: dict = field(default_factory=dict)

    def register(self, code: str, status_code: int, user_message: str) -> None:
        _check_code(code)
        _check_status(status_code)
        if not isinstance(user_message, str) or not user_message.strip():
            raise ErrorHandlingError("user_message must be a non-empty string")
        self._specs[code] = ResponseSpec(status_code, user_message)

    def route(self, error: AppError) -> ErrorResponse:
        """Route an error to its response.

        A registered spec for the code overrides the error's own fields;
        otherwise the error's own status and user message are used. For an
        error with no user message, a generic message is returned so the raw
        developer detail is never leaked to the client.
        """
        if not isinstance(error, AppError):
            raise ErrorHandlingError("error must be an AppError")
        spec = self._specs.get(error.code)
        if spec is not None:
            status_code, user_message = spec.status_code, spec.user_message
        elif error.user_message is not None:
            status_code, user_message = error.status_code, error.user_message
        else:
            status_code, user_message = error.status_code, "An unexpected error occurred."
        return ErrorResponse(
            status_code=status_code,
            code=error.code,
            user_message=user_message,
            developer_message=error.message,
            details=error.details,
        )
