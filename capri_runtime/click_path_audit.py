"""Click-path audit - the sequential state-change tracer, made deterministic.

ECC's ``click-path-audit`` skill finds bugs that static code reading misses:
handlers whose calls individually work but **cancel each other out**, leaving
the final state contradicting what the button promises. Its signature pattern
is **Sequential Undo** - a later call resets a field an earlier call just set,
so the earlier set is pointless (the "New Email" bug: ``setComposeMode(true)``
followed by ``selectThread(null)`` which resets ``composeMode: false``).

Its buildable core is that **trace**: each action declares the fields it
**sets** and the fields it **resets** as a side effect; a handler is an ordered
sequence of calls. This module simulates the handler's effect on each field by
applying the calls in order, computes the **final state**, and detects
**Sequential Undo** conflicts - a reset of a field that a prior call set to a
different value, which silently undoes that set. An optional ``expected_final``
map lets a caller flag a **final-state mismatch** (the handler's resulting
state contradicting the intended state).

The point is that "does this handler actually do what the button promises?"
becomes a computed trace over declared set/reset effects rather than a manual
read. Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from capri_core.validation import contains_surrogate


class ClickPathAuditError(ValueError):
    """Click-path-audit input violates the contract."""


@dataclass(frozen=True, slots=True)
class Action:
    """One state-store action: the fields it sets and the fields it resets."""

    name: str
    sets: dict
    resets: dict

    def __post_init__(self) -> None:
        if type(self.name) is not str or not self.name.strip() or len(self.name) > 128:
            raise ClickPathAuditError("action name is invalid")
        if contains_surrogate(self.name):
            raise ClickPathAuditError("action name contains invalid Unicode")
        _validate_effect_map(self.sets, "sets")
        _validate_effect_map(self.resets, "resets")


def _validate_effect_map(mapping, label):
    if type(mapping) is not dict:
        raise ClickPathAuditError(f"{label} must be a dict")
    for key, value in mapping.items():
        if type(key) is not str or not key.strip() or len(key) > 128:
            raise ClickPathAuditError(f"{label} field name is invalid")
        if contains_surrogate(key):
            raise ClickPathAuditError(f"{label} field name contains invalid Unicode")


@dataclass(frozen=True, slots=True)
class Conflict:
    """A finding: either a Sequential Undo or a Final-state mismatch."""

    pattern: str
    field: str
    set_index: int
    set_value: object
    reset_index: int
    reset_value: object

    def __str__(self) -> str:
        if self.pattern == "Sequential Undo":
            return (f"{self.field}: set to {self.set_value!r} by call "
                    f"{self.set_index}, then reset to {self.reset_value!r} by "
                    f"call {self.reset_index}")
        return (f"{self.field}: final value {self.set_value!r} "
                f"differs from expected {self.reset_value!r}")


@dataclass(frozen=True, slots=True)
class TraceStep:
    """One call in the handler trace."""

    index: int
    action: Action

    @property
    def name(self) -> str:
        return self.action.name


@dataclass(frozen=True, slots=True)
class HandlerTrace:
    """The audit of one handler: steps, final state, and conflicts."""

    touchpoint: str
    steps: tuple
    final_state: dict
    conflicts: tuple

    @property
    def has_conflicts(self) -> bool:
        return bool(self.conflicts)

    @property
    def verdict(self) -> str:
        return "BUG (sequential undo)" if self.conflicts else "OK"


def audit_handler(touchpoint, calls, expected_final=None) -> HandlerTrace:
    """Trace a handler's ordered calls and detect Sequential Undo conflicts.

    Applies each call's sets and resets in order to compute the final state,
    and flags a conflict when a reset undoes a prior set of the same field to
    a different value. If ``expected_final`` is provided, any field whose final
    value differs from the expected value is reported as a final-state
    mismatch conflict (pattern "Final-state mismatch").
    """
    if type(touchpoint) is not str or not touchpoint.strip() or len(touchpoint) > 256:
        raise ClickPathAuditError("touchpoint is invalid")
    if contains_surrogate(touchpoint):
        raise ClickPathAuditError("touchpoint contains invalid Unicode")
    if type(calls) is not tuple or not calls or any(type(c) is not Action for c in calls):
        raise ClickPathAuditError("calls must be a non-empty tuple of Action")

    steps = tuple(TraceStep(i, c) for i, c in enumerate(calls))
    state: dict = {}
    # For each field, remember the most recent set (index, value).
    last_set: dict = {}
    conflicts = []

    for i, action in enumerate(calls):
        for f, v in action.sets.items():
            state[f] = v
            last_set[f] = (i, v)
        for f, w in action.resets.items():
            state[f] = w
            prior = last_set.get(f)
            if prior is not None and prior[1] != w:
                conflicts.append(Conflict("Sequential Undo", f, prior[0], prior[1], i, w))

    if expected_final is not None:
        if type(expected_final) is not dict:
            raise ClickPathAuditError("expected_final must be a dict")
        _validate_effect_map(expected_final, "expected_final")
        for f, exp in expected_final.items():
            if f not in state or state[f] != exp:
                conflicts.append(
                    Conflict("Final-state mismatch", f, -1, state.get(f, None), -1, exp))

    return HandlerTrace(touchpoint, steps, dict(state), tuple(conflicts))
