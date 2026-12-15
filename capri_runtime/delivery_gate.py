"""Delivery gate - the mechanical quality gate, made deterministic.

ECC's ``delivery-gate`` skill is a Stop hook that blocks finishing a session
until machine-verifiable quality checks pass, using only deterministic checks:
file modification timestamps (learning-library freshness), disk usage, and
regex patterns on the transcript (rationalization). It enforces the habit that
a complex task must touch the learning libraries, and that disk space stays
safe, without any AI inference.

Its buildable core is that **gate**: given the session's facts (edit/write
count, free disk, which learning libraries were updated today, rationalization
hits), evaluate them against the skill's thresholds and return a verdict.
Blocking conditions are: disk critical (free space below the critical
threshold), or - on a complex task - too many learning libraries stale, or
the growth-log specifically stale. Softer signals (a warning-level disk
level, some stale libraries on a simple task, rationalization patterns)
produce warnings without blocking. A ``stop_hook_active`` flag short-circuits
the gate to PASS so an unfixable condition cannot trap the session.

This module turns that into a deterministic, offline evaluator (no filesystem
access - the facts are passed in). `evaluate_delivery_gate` returns a
`GateDecision` with a `status` (``PASS`` / ``WARN`` / ``BLOCK``), a
`blocking` flag, and the warnings and reminders that fired. The point is that
"may this session finish?" becomes a computed gate over machine-verifiable
facts. Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass, field


class DeliveryGateError(ValueError):
    """Delivery-gate input violates the contract."""


class GateStatus:
    PASS = "pass"
    WARN = "warn"
    BLOCK = "block"

    ORDER = {PASS: 0, WARN: 1, BLOCK: 2}


@dataclass(frozen=True, slots=True)
class GateDecision:
    """The verdict of a delivery gate."""

    status: str
    blocking: bool
    warnings: tuple
    reminders: tuple

    @property
    def passed(self) -> bool:
        return self.status == GateStatus.PASS


def _check_number(label, value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise DeliveryGateError(f"{label} must be a number")


def evaluate_delivery_gate(
    edit_count,
    disk_free_gb,
    libs_updated,
    growth_log_updated,
    memory_dir_exists=True,
    rationalization_hits=(),
    stop_hook_active=False,
    complex_threshold=3,
    disk_crit_gb=15.0,
    disk_warn_gb=30.0,
    disk_remind_gb=50.0,
) -> GateDecision:
    """Evaluate the delivery gate over the session's machine-verifiable facts.

    ``libs_updated`` maps each learning-library name to whether it was updated
    today. Blocking conditions: disk below ``disk_crit_gb``; or, on a complex
    task (``edit_count >= complex_threshold``), ``>= 3`` libraries stale or
    the growth-log stale. Warnings: disk below ``disk_warn_gb``; some stale
    libraries on a simple task (or fewer than the blocking count on a complex
    one); any rationalization hits. Reminders: disk below ``disk_remind_gb``.
    If ``stop_hook_active`` is true the gate short-circuits to PASS. If the
    memory directory does not exist, the learning checks are skipped (warn only).
    """
    _check_number("edit_count", edit_count)
    _check_number("disk_free_gb", disk_free_gb)
    _check_number("complex_threshold", complex_threshold)
    _check_number("disk_crit_gb", disk_crit_gb)
    _check_number("disk_warn_gb", disk_warn_gb)
    _check_number("disk_remind_gb", disk_remind_gb)
    if not isinstance(memory_dir_exists, bool):
        raise DeliveryGateError("memory_dir_exists must be a boolean")
    if not isinstance(growth_log_updated, bool):
        raise DeliveryGateError("growth_log_updated must be a boolean")
    if not isinstance(stop_hook_active, bool):
        raise DeliveryGateError("stop_hook_active must be a boolean")
    if type(libs_updated) is not dict:
        raise DeliveryGateError("libs_updated must be a dict")
    for name, updated in libs_updated.items():
        if not isinstance(updated, bool):
            raise DeliveryGateError("libs_updated values must be booleans")
    if type(rationalization_hits) is not tuple:
        raise DeliveryGateError("rationalization_hits must be a tuple")

    # A re-run after the agent already continued once cannot trap the session.
    if stop_hook_active:
        return GateDecision(GateStatus.PASS, False, (), ())

    warnings = []
    reminders = []
    blocks = []

    # Disk space.
    if disk_free_gb < disk_crit_gb:
        blocks.append(f"disk space at {disk_free_gb}GB (< {disk_crit_gb}GB)")
    elif disk_free_gb < disk_warn_gb:
        warnings.append(f"disk space at {disk_free_gb}GB (< {disk_warn_gb}GB)")
    elif disk_free_gb < disk_remind_gb:
        reminders.append(f"disk space at {disk_free_gb}GB (< {disk_remind_gb}GB)")

    # Learning-library freshness.
    if memory_dir_exists:
        stale = [name for name, updated in libs_updated.items() if not updated]
        complex_task = edit_count >= complex_threshold
        if complex_task:
            if len(stale) >= 3 or not growth_log_updated:
                reason = (">=3 learning libs stale" if len(stale) >= 3
                          else "growth-log stale")
                blocks.append(f"complex task but {reason}")
            # Fewer than 3 stale with a fresh growth-log is allowed (no warning).
        elif stale:
            warnings.append(f"{len(stale)} stale learning lib(s)")
    else:
        warnings.append("cannot verify learning capture: no memory directory")

    # Rationalization is warning-only.
    if rationalization_hits:
        warnings.append(f"{len(rationalization_hits)} rationalization pattern(s)")

    status = GateStatus.BLOCK if blocks else (
        GateStatus.WARN if warnings else GateStatus.PASS)
    return GateDecision(status, bool(blocks), tuple(warnings), tuple(reminders))
