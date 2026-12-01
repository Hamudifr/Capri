"""Gateway smoke test report — the end-to-end check contract, made bounded.

ECC's ``agent-runtime-gateway-smoke-test`` skill verifies a local agent API, a
temporary gateway tunnel, and a remote sandbox callback with a tool-free task,
then restores the original app connection. Its buildable core is the **output
contract**: a short report of yes/no checkpoints, plus a **failure-handling
decision table** that maps each observation to the next check.

This module turns that contract into a deterministic, count-backed record.
`SmokeTestReport` captures each checkpoint (local API healthy, gateway probe
status + local log confirmation, remote callback observed, tool-free task
terminal status + exact-answer match, original route restored) and computes an
overall ``passed`` — a smoke test is not a pass unless every critical
checkpoint holds and there is no unresolved blocker. `failure_next_check`
maps an observation to its next check per the skill's decision table, so a
failure becomes a directed next action rather than a dead end.

The point is that "the smoke test passed" is a structured, checkable claim,
not an impression — and a failure points at what to check next. Deterministic,
offline, stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from capri_core.validation import contains_surrogate


class SmokeTestError(ValueError):
    """Smoke test input violates the bounded contract."""


def _text(value, field_name, maximum, *, empty=False):
    if type(value) is not str or len(value) > maximum or (
        not empty and not value.strip()
    ):
        raise SmokeTestError(f"{field_name} is invalid")
    if contains_surrogate(value):
        raise SmokeTestError(f"{field_name} contains invalid Unicode")
    return value


@dataclass(frozen=True, slots=True)
class SmokeTestReport:
    """A structured gateway smoke-test report (the output contract).

    Each checkpoint is a boolean (yes/no) with an optional detail string. The
    report is a pass only when every critical checkpoint holds and there is no
    unresolved blocker.
    """

    local_api_healthy: bool
    gateway_probe_status: int
    gateway_log_confirmed: bool
    remote_callback_observed: bool
    task_terminal: bool
    answer_matched: bool
    route_restored: bool
    blocker: str = ""

    def __post_init__(self) -> None:
        for name in ("local_api_healthy", "gateway_log_confirmed",
                     "remote_callback_observed", "task_terminal",
                     "answer_matched", "route_restored"):
            if type(getattr(self, name)) is not bool:
                raise SmokeTestError(f"{name} must be a boolean")
        if isinstance(self.gateway_probe_status, bool) or not isinstance(self.gateway_probe_status, int):
            raise SmokeTestError("gateway_probe_status must be an integer HTTP status")
        _text(self.blocker, "blocker", 512, empty=True)

    @property
    def passed(self) -> bool:
        """True only when every critical checkpoint holds and no blocker."""
        return (
            self.local_api_healthy
            and self.gateway_log_confirmed
            and self.remote_callback_observed
            and self.task_terminal
            and self.answer_matched
            and self.route_restored
            and not self.blocker.strip()
        )

    def checkpoint(self, name: str) -> bool:
        """The value of a named checkpoint."""
        if name not in (
            "local_api_healthy", "gateway_log_confirmed", "remote_callback_observed",
            "task_terminal", "answer_matched", "route_restored",
        ):
            raise SmokeTestError("unknown checkpoint")
        return getattr(self, name)


# Failure-handling decision table from the skill: observation -> next check.
_FAILURE_NEXT_CHECK = {
    "web_page_loads_api_fails":
        "compare the configured API target with the listening process and restore the original route",
    "gateway_probe_connection_error":
        "check tunnel lifetime, route path, and local API health before dispatching a task",
    "gateway_probe_404":
        "check tunnel lifetime, route path, and local API health before dispatching a task",
    "gateway_probe_auth_no_log":
        "the response may come from the tunnel edge; verify the callback path",
    "task_stays_queued_or_running":
        "check whether another dispatcher claimed it and whether the sandbox reached the local gateway",
    "task_wrong_answer":
        "capture the task status and redacted error; do not call the smoke test successful",
}


def failure_next_check(observation: str) -> str:
    """Map a failure observation to its next check per the decision table.

    ``observation`` is one of the decision-table keys (or a close match).
    Returns the directed next check, or a generic "re-inspect the failing
    checkpoint" for an unrecognized observation.
    """
    if type(observation) is not str or not observation.strip():
        raise SmokeTestError("observation is invalid")
    if contains_surrogate(observation):
        raise SmokeTestError("observation contains invalid Unicode")
    key = observation.strip().lower().replace(" ", "_").replace("-", "_")
    return _FAILURE_NEXT_CHECK.get(
        key, "re-inspect the failing checkpoint and the local API log")


@dataclass(slots=True)
class SmokeTestLedger:
    """A bounded FIFO history of smoke-test reports."""

    max_size: int = 16
    _reports: list = field(default_factory=list)

    def __post_init__(self) -> None:
        if isinstance(self.max_size, bool) or not isinstance(self.max_size, int) \
                or not 1 <= self.max_size <= 64:
            raise SmokeTestError("max_size must be an integer from 1 through 64")

    def record(self, report: SmokeTestReport) -> SmokeTestReport:
        """Record a report, evicting the oldest if bounded."""
        if type(report) is not SmokeTestReport:
            raise SmokeTestError("report must be a SmokeTestReport")
        self._reports.append(report)
        if len(self._reports) > self.max_size:
            del self._reports[: len(self._reports) - self.max_size]
        return report

    def reports(self) -> tuple:
        return tuple(self._reports)

    def count(self) -> int:
        return len(self._reports)
