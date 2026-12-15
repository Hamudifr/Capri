"""Agent harness construction - the observation/error-recovery contract, deterministic.

ECC's ``agent-harness-construction`` skill improves how an agent plans, calls
tools, recovers from errors, and converges on completion. Its buildable core is
the **observation design contract**: every tool response should include a
``status`` (success|warning|error), a one-line ``summary``, ``next_actions``,
and ``artifacts`` (file paths / IDs), and every error path should carry a root
cause hint, a safe retry instruction, and an explicit stop condition.

This module turns that into a deterministic model. `Observation` captures one
tool response in that contract shape and validates that its status is one of
success / warning / error, that the summary is a non-empty single line, that
next-actions is a tuple of non-empty strings, and that artifacts is a tuple of
strings. `ToolSpec` captures a tool definition with a stable explicit name, a
granularity (micro / medium / macro), and an input-shape kind. `ErrorRecovery`
captures the error contract: a root-cause hint, a safe-retry instruction, and
an explicit stop condition. `build_observation` builds a well-formed
`Observation` from a result, a summary, next-actions, and artifacts.
`select_granularity` selects a tool's granularity from its risk level:
high-risk operations use micro-tools, common edit/read/search loops use
medium tools, and macro-tools only when round-trip overhead dominates.

The point is that "does this tool response follow the harness contract?" and
"which granularity should this tool have?" become computed checks rather than
implicit conventions. Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass

from capri_core.validation import contains_surrogate


class HarnessContractError(ValueError):
    """Agent-harness-construction input violates the contract."""


STATUSES = ("success", "warning", "error")

GRANULARITIES = ("micro", "medium", "macro")


def _text(value, label):
    if type(value) is not str:
        raise HarnessContractError(f"{label} must be a string")
    if contains_surrogate(value):
        raise HarnessContractError(f"{label} contains invalid Unicode")


def _str_tuple(value, label):
    if type(value) is not tuple or any(type(x) is not str for x in value):
        raise HarnessContractError(f"{label} must be a tuple of str")
    return value


@dataclass(frozen=True, slots=True)
class Observation:
    """A tool response following the observation contract."""

    status: str
    summary: str
    next_actions: tuple
    artifacts: tuple

    def __post_init__(self) -> None:
        if self.status not in STATUSES:
            raise HarnessContractError(
                f"status must be one of {STATUSES}")
        _text(self.summary, "summary")
        if not self.summary.strip():
            raise HarnessContractError("summary must not be empty")
        if "\n" in self.summary.strip("\n"):
            # summary is a single line (a single trailing newline is allowed)
            raise HarnessContractError("summary must be a single line")
        _str_tuple(self.next_actions, "next_actions")
        _str_tuple(self.artifacts, "artifacts")

    @property
    def is_error(self) -> bool:
        return self.status == "error"


@dataclass(frozen=True, slots=True)
class ToolSpec:
    """A tool definition with a stable name and granularity."""

    name: str
    granularity: str
    input_shape: str = "structured"

    def __post_init__(self) -> None:
        _text(self.name, "name")
        if not self.name.strip():
            raise HarnessContractError("name must not be empty")
        if self.granularity not in GRANULARITIES:
            raise HarnessContractError(
                f"granularity must be one of {GRANULARITIES}")
        _text(self.input_shape, "input_shape")


@dataclass(frozen=True, slots=True)
class ErrorRecovery:
    """The error-recovery contract: cause hint, safe retry, stop condition."""

    root_cause_hint: str
    safe_retry: str
    stop_condition: str

    def __post_init__(self) -> None:
        for label, value in (("root_cause_hint", self.root_cause_hint),
                              ("safe_retry", self.safe_retry),
                              ("stop_condition", self.stop_condition)):
            _text(value, label)
            if not value.strip():
                raise HarnessContractError(f"{label} must not be empty")


def _as_str_tuple(value, label):
    if isinstance(value, str) or type(value) is not tuple and type(value) is not list:
        raise HarnessContractError(f"{label} must be a tuple/list of str")
    return tuple(value)


def build_observation(status, summary, next_actions=(), artifacts=()) -> Observation:
    """Build a well-formed `Observation` from a result and its fields."""
    if status not in STATUSES:
        raise HarnessContractError(f"status must be one of {STATUSES}")
    _text(summary, "summary")
    if not summary.strip():
        raise HarnessContractError("summary must not be empty")
    return Observation(
        status=status,
        summary=summary,
        next_actions=_str_tuple(_as_str_tuple(next_actions, "next_actions"),
                                "next_actions"),
        artifacts=_str_tuple(_as_str_tuple(artifacts, "artifacts"), "artifacts"),
    )


def select_granularity(risk) -> str:
    """Select a tool's granularity from its risk level.

    High-risk operations (deploy, migration, permissions) use micro-tools;
    common edit/read/search loops use medium tools; macro-tools are used only
    when round-trip overhead is the dominant cost (``overhead``).
    """
    if risk not in ("high", "low", "overhead"):
        raise HarnessContractError(
            "risk must be 'high', 'low', or 'overhead'")
    if risk == "high":
        return "micro"
    if risk == "overhead":
        return "macro"
    return "medium"
