"""Introspection debug report — the four-phase self-debug loop, made bounded.

ECC's ``agent-introspection-debugging`` skill teaches an agent to debug itself
systematically before escalating: **capture** the failure precisely, **diagnose**
the root cause by matching it to a known pattern, apply **contained recovery**
with the smallest action that changes the diagnosis surface, and end with an
**introspection report** that makes the recovery legible.

This module turns that loop into a deterministic, count-backed record.
`classify_failure` maps captured signals to a :class:`FailurePattern` using the
skill's diagnosis table (loop / context overflow / connection refused / quota
exhaustion / stale file / wrong hypothesis). A :class:`DebugReport` captures the
failure, the root-cause hypothesis, the recovery action, the result, and the
evidence that the situation is now better or still blocked. A
:class:`DebugSession` keeps a bounded FIFO history of reports.

The point is reproducible diagnosis instead of blind retry: every report names
the pattern, the root cause, the recovery, and the evidence — never a bare
"I fixed it". Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from capri_core.validation import contains_surrogate


class IntrospectionError(ValueError):
    """Introspection debug input violates the bounded contract."""


class FailurePattern(str, Enum):
    """The diagnosis patterns from the skill's diagnosis table."""

    LOOP = "loop"
    CONTEXT_OVERFLOW = "context_overflow"
    CONNECTION_REFUSED = "connection_refused"
    QUOTA_EXHAUSTION = "quota_exhaustion"
    STALE_FILE = "stale_file"
    WRONG_HYPOTHESIS = "wrong_hypothesis"
    UNKNOWN = "unknown"


class DebugResult(str, Enum):
    """The outcome of a recovery attempt."""

    SUCCESS = "success"
    PARTIAL = "partial"
    BLOCKED = "blocked"


def _text(value, field_name, maximum, *, empty=False):
    if type(value) is not str or len(value) > maximum or (
        not empty and not value.strip()
    ):
        raise IntrospectionError(f"{field_name} is invalid")
    if contains_surrogate(value):
        raise IntrospectionError(f"{field_name} contains invalid Unicode")
    return value


@dataclass(frozen=True, slots=True)
class DebugReport:
    """A structured self-debug report (CAPTURE → DIAGNOSE → RECOVER → REPORT)."""

    session: str
    goal: str
    error: str
    pattern: FailurePattern
    root_cause: str
    recovery_action: str
    result: DebugResult
    evidence: str
    follow_up: str

    def __post_init__(self) -> None:
        _text(self.session, "session", 128)
        _text(self.goal, "goal", 512)
        _text(self.error, "error", 1024, empty=True)
        if not isinstance(self.pattern, FailurePattern):
            raise IntrospectionError("pattern must be a FailurePattern")
        _text(self.root_cause, "root_cause", 512, empty=True)
        _text(self.recovery_action, "recovery_action", 512, empty=True)
        if not isinstance(self.result, DebugResult):
            raise IntrospectionError("result must be a DebugResult")
        _text(self.evidence, "evidence", 512, empty=True)
        _text(self.follow_up, "follow_up", 512, empty=True)


def classify_failure(*, error: str = "", repeated_tool_calls: int = 0,
                     context_pressure: bool = False,
                     connection_error: bool = False,
                     quota_exhausted: bool = False,
                     stale_state: bool = False,
                     tests_failing_after_fix: bool = False) -> FailurePattern:
    """Map captured signals to a :class:`FailurePattern`.

    Mirrors the skill's diagnosis table, checked in priority order: a runaway
    loop of repeated tool calls first, then context pressure, then the specific
    error classes (connection, quota, stale state), then a wrong hypothesis
    (tests still failing after a "fix"), falling back to UNKNOWN.
    """
    if repeated_tool_calls >= 3:
        return FailurePattern.LOOP
    if context_pressure:
        return FailurePattern.CONTEXT_OVERFLOW
    text = error.lower()
    if connection_error or "econnrefused" in text or "timeout" in text \
            or "timed out" in text:
        return FailurePattern.CONNECTION_REFUSED
    if quota_exhausted or "429" in text or "quota" in text:
        return FailurePattern.QUOTA_EXHAUSTION
    if stale_state or "no such file" in text or "stale" in text:
        return FailurePattern.STALE_FILE
    if tests_failing_after_fix:
        return FailurePattern.WRONG_HYPOTHESIS
    return FailurePattern.UNKNOWN


@dataclass(slots=True)
class DebugSession:
    """A bounded FIFO history of debug reports for one session."""

    session: str
    max_size: int = 16
    _reports: list = field(default_factory=list)

    def __post_init__(self) -> None:
        _text(self.session, "session", 128)
        if isinstance(self.max_size, bool) or not isinstance(self.max_size, int) \
                or not 1 <= self.max_size <= 64:
            raise IntrospectionError("max_size must be an integer from 1 through 64")

    def report(self, *, goal, error="", pattern=FailurePattern.UNKNOWN,
               root_cause="", recovery_action="", result=DebugResult.BLOCKED,
               evidence="", follow_up="") -> DebugReport:
        """Record a :class:`DebugReport` for this session."""
        if not isinstance(pattern, FailurePattern):
            raise IntrospectionError("pattern must be a FailurePattern")
        if not isinstance(result, DebugResult):
            raise IntrospectionError("result must be a DebugResult")
        rep = DebugReport(
            self.session, _text(goal, "goal", 512), _text(error, "error", 1024, empty=True),
            pattern, _text(root_cause, "root_cause", 512, empty=True),
            _text(recovery_action, "recovery_action", 512, empty=True),
            result, _text(evidence, "evidence", 512, empty=True),
            _text(follow_up, "follow_up", 512, empty=True),
        )
        self._reports.append(rep)
        if len(self._reports) > self.max_size:
            del self._reports[: len(self._reports) - self.max_size]
        return rep

    def reports(self) -> tuple:
        return tuple(self._reports)

    def count(self) -> int:
        return len(self._reports)
