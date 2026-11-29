"""Bounded retry policy with exponential backoff and jitter.

Grounded in the Notion "AI Capability & Repository Radar" signal that the most
useful transfers from sampled repositories include "explicit bounded retries."
The source adapters in :mod:`capri_runtime.source_adapters` hit rate-limited
external APIs (FRED, BLS, FINRA, ...); this module provides a deterministic,
bounded, inspectable retry policy for calling such backends without letting a
transient failure turn into an unbounded loop.

Key pieces:

- :class:`RetryPolicy` — a bounded policy: ``max_attempts``, exponential
  ``base_delay``/``max_delay``, optional deterministic jitter, and a
  ``retryable`` predicate that classifies which exceptions are worth retrying.
- :func:`retry_call` — invoke a callable under the policy, returning its result
  or raising the last exception once the attempts are exhausted.
- :class:`RetryOutcome` — a record of what happened: attempts made, total sleep
  seconds, and whether the call ultimately succeeded.

The policy is bounded and deterministic when ``jitter`` is seeded, so retries
are reproducible in tests. Only the Python standard library is used; time is
injected via a ``clock`` callable so tests do not actually sleep.
"""
from __future__ import annotations

import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass


class RetryPolicyError(ValueError):
    """Raised when a retry policy is malformed."""


def _text(value: object, field_name: str, maximum: int, *, empty: bool = False) -> str:
    if not isinstance(value, str):
        raise RetryPolicyError(f"{field_name} must be a string")
    value = value.strip()
    if empty and not value:
        raise RetryPolicyError(f"{field_name} must be non-empty")
    if len(value) > maximum:
        raise RetryPolicyError(f"{field_name} exceeds {maximum} characters")
    return value


def _finite(value: object, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise RetryPolicyError(f"{field_name} must be a number")
    v = float(value)
    if not (v == v and v not in (float("inf"), float("-inf"))):  # NaN/inf check
        raise RetryPolicyError(f"{field_name} must be finite")
    return v


@dataclass(frozen=True, slots=True)
class RetryPolicy:
    """A bounded retry policy with exponential backoff and optional jitter.

    - ``max_attempts``: total attempts (>= 1). The first attempt is not a retry.
    - ``base_delay``: seconds to wait before the second attempt (>= 0).
    - ``max_delay``: cap on any single backoff delay (>= base_delay).
    - ``jitter``: fraction of the delay applied as random jitter in [0, 1].
    - ``retryable``: a predicate over exceptions; only retryable exceptions
      trigger a retry. Non-retryable exceptions propagate immediately.
    """

    max_attempts: int = 3
    base_delay: float = 0.5
    max_delay: float = 8.0
    jitter: float = 0.0
    retryable: Callable[[BaseException], bool] | None = None

    def __post_init__(self) -> None:
        if type(self.max_attempts) is not int or self.max_attempts < 1:
            raise RetryPolicyError("max_attempts must be a positive integer")
        _finite(self.base_delay, "base_delay")
        if self.base_delay < 0:
            raise RetryPolicyError("base_delay must be non-negative")
        _finite(self.max_delay, "max_delay")
        if self.max_delay < self.base_delay:
            raise RetryPolicyError("max_delay must be >= base_delay")
        _finite(self.jitter, "jitter")
        if not 0.0 <= self.jitter <= 1.0:
            raise RetryPolicyError("jitter must be in [0, 1]")
        if self.retryable is not None and not callable(self.retryable):
            raise RetryPolicyError("retryable must be callable or None")

    def delay_for(self, attempt: int, *, rng: random.Random | None = None) -> float:
        """The backoff delay before the ``attempt``-th retry (1-based).

        ``attempt`` is the retry number (1 = delay before the 2nd attempt).
        Delay is ``base_delay * 2**(attempt-1)`` capped at ``max_delay``,
        optionally reduced by a deterministic jitter when ``rng`` is given.
        """
        if attempt < 1:
            raise RetryPolicyError("attempt must be >= 1")
        raw = self.base_delay * (2 ** (attempt - 1))
        delay = min(raw, self.max_delay)
        if self.jitter > 0 and rng is not None:
            delay *= 1.0 - rng.uniform(0.0, self.jitter)
        return delay

    def is_retryable(self, exc: BaseException) -> bool:
        if self.retryable is None:
            return True
        return bool(self.retryable(exc))


@dataclass(frozen=True, slots=True)
class RetryOutcome:
    """A record of a retry_call execution."""

    succeeded: bool
    attempts: int
    total_delay: float
    last_exception: str

    def __post_init__(self) -> None:
        if type(self.succeeded) is not bool:
            raise RetryPolicyError("succeeded must be a boolean")
        if type(self.attempts) is not int or self.attempts < 1:
            raise RetryPolicyError("attempts must be a positive integer")
        _finite(self.total_delay, "total_delay")
        _text(self.last_exception, "last_exception", 200)


def retry_call(
    func: Callable[[], object],
    policy: RetryPolicy,
    *,
    clock: Callable[[float], None] | None = None,
    rng: random.Random | None = None,
) -> tuple[object, RetryOutcome]:
    """Invoke ``func`` under ``policy``, returning ``(result, outcome)``.

    The callable is attempted up to ``policy.max_attempts`` times. Between
    attempts, :meth:`RetryPolicy.delay_for` computes the backoff, which is
    passed to ``clock`` (if given) so tests can observe delays without sleeping.
    If the callable raises a retryable exception, the next attempt proceeds; a
    non-retryable exception propagates immediately. If all attempts are
    exhausted, the last exception is re-raised.
    """
    if not callable(func):
        raise RetryPolicyError("func must be callable")
    if type(policy) is not RetryPolicy:
        raise RetryPolicyError("policy must be a RetryPolicy")

    total_delay = 0.0
    attempts = 0
    last_exc: BaseException | None = None
    while attempts < policy.max_attempts:
        attempts += 1
        try:
            result = func()
            return result, RetryOutcome(
                succeeded=True, attempts=attempts, total_delay=total_delay,
                last_exception="",
            )
        except BaseException as exc:  # noqa: BLE001 — classify, then decide
            last_exc = exc
            if not policy.is_retryable(exc):
                raise
            if attempts >= policy.max_attempts:
                break
            delay = policy.delay_for(attempts, rng=rng)
            total_delay += delay
            if clock is not None:
                clock(delay)

    # Exhausted attempts: re-raise the last exception.
    assert last_exc is not None
    raise last_exc


def default_retryable(exc: BaseException) -> bool:
    """A default retryable predicate: retry on transient-looking exceptions.

    Retries on exceptions whose name suggests a transient condition (timeout,
    connection, rate-limit, unavailable, conflict). Other exceptions are not
    retried. This is a heuristic; callers can supply their own predicate.
    """
    _TRANSIENT = (
        "timeout", "timedout", "connection", "conn", "ratelimit",
        "rate_limit", "unavailable", "conflict", "retry", "temporary",
    )
    name = type(exc).__name__.lower()
    return any(token in name for token in _TRANSIENT)


def retryable_exceptions(
    exceptions: Sequence[type[BaseException]],
) -> Callable[[BaseException], bool]:
    """Build a retryable predicate that retries only the given exception types."""
    if not exceptions:
        raise RetryPolicyError("at least one exception type is required")
    allowed = tuple(exceptions)
    for exc in allowed:
        if not (isinstance(exc, type) and issubclass(exc, BaseException)):
            raise RetryPolicyError("each entry must be an exception type")

    def _predicate(exc: BaseException) -> bool:
        return isinstance(exc, allowed)

    return _predicate
