"""AI regression testing - the golden-snapshot + parity checker, made deterministic.

ECC's ``ai-regression-testing`` skill catches regressions in AI-assisted code,
where the same model writes and reviews a change and carries the same blind
spots into both. Its buildable core is **deterministic regression checking over
AI output**: a set of fields that must be present in a response, a golden
snapshot to compare new output against (with numeric tolerance), and a
sandbox/production parity check that two outputs have the same shape. The
skill's signature finding is the **sandbox/production path mismatch** - a fix
applied to one path but not the other.

This module turns that into a deterministic checker. `check_required_fields`
returns the required fields missing from a payload; `check_parity` returns the
fields present in one of two outputs but not the other (the symmetric
difference - the shape drift that signals a path mismatch); and
`RegressionSuite` records golden snapshots by name and `check` compares a new
output against the baseline, reporting `Drift` entries for missing fields,
value mismatches (numbers compared within a tolerance), and extra fields.

The point is that "did this AI change regress the output?" becomes a computed
comparison against a recorded baseline rather than a self-review that shares
the writer's blind spots. Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from capri_core.validation import contains_surrogate


class AiRegressionError(ValueError):
    """AI-regression-testing input violates the contract."""


@dataclass(frozen=True, slots=True)
class Drift:
    """One snapshot drift: a field and its kind."""

    field: str
    kind: str
    expected: object
    actual: object


@dataclass(frozen=True, slots=True)
class SnapshotReport:
    """The result of checking an output against a golden snapshot."""

    name: str
    matched: bool
    drift: tuple

    @property
    def clean(self) -> bool:
        return not self.drift


def _validate_name(name):
    if type(name) is not str or not name.strip() or len(name) > 128:
        raise AiRegressionError("name is invalid")
    if contains_surrogate(name):
        raise AiRegressionError("name contains invalid Unicode")


def _validate_payload(payload, label):
    if type(payload) is not dict:
        raise AiRegressionError(f"{label} must be a dict")
    for key in payload:
        if type(key) is not str or not key.strip() or len(key) > 128:
            raise AiRegressionError(f"{label} has an invalid field name")
        if contains_surrogate(key):
            raise AiRegressionError(f"{label} field name contains invalid Unicode")


def check_required_fields(payload, required) -> tuple:
    """Return the required fields missing from ``payload``."""
    _validate_payload(payload, "payload")
    if type(required) is not tuple or not required or any(
            type(r) is not str for r in required):
        raise AiRegressionError("required must be a non-empty tuple of str")
    for r in required:
        _validate_name(r)
    return tuple(r for r in required if r not in payload)


def check_parity(output_a, output_b) -> tuple:
    """Return fields present in exactly one of two outputs (shape drift)."""
    _validate_payload(output_a, "output_a")
    _validate_payload(output_b, "output_b")
    a, b = set(output_a), set(output_b)
    return tuple(sorted(a ^ b))


@dataclass(slots=True)
class RegressionSuite:
    """A bounded FIFO of golden snapshots for regression checking."""

    max_snapshots: int = 64
    _snapshots: dict = field(default_factory=dict)
    _order: list = field(default_factory=list)

    def __post_init__(self) -> None:
        if isinstance(self.max_snapshots, bool) or not isinstance(self.max_snapshots, int) \
                or not 1 <= self.max_snapshots <= 256:
            raise AiRegressionError("max_snapshots must be an integer from 1 through 256")

    @property
    def snapshots(self) -> tuple:
        return tuple(self._order)

    @property
    def count(self) -> int:
        return len(self._order)

    def record(self, name, baseline) -> None:
        """Record a golden baseline snapshot under ``name``."""
        _validate_name(name)
        _validate_payload(baseline, "baseline")
        if name in self._snapshots:
            raise AiRegressionError(f"snapshot '{name}' already exists")
        self._snapshots[name] = dict(baseline)
        self._order.append(name)
        if len(self._order) > self.max_snapshots:
            old = self._order.pop(0)
            self._snapshots.pop(old, None)

    def check(self, name, output, numeric_tolerance=0.0) -> SnapshotReport:
        """Compare ``output`` against the golden snapshot ``name``.

        Reports drift for missing fields, value mismatches (numbers compared
        within ``numeric_tolerance``), and extra fields present in the output
        but not in the baseline.
        """
        _validate_name(name)
        if name not in self._snapshots:
            raise AiRegressionError(f"snapshot '{name}' does not exist")
        _validate_payload(output, "output")
        if isinstance(numeric_tolerance, bool) or not isinstance(
                numeric_tolerance, (int, float)) or numeric_tolerance < 0:
            raise AiRegressionError("numeric_tolerance must be a non-negative number")

        baseline = self._snapshots[name]
        drift = []
        for f, expected in baseline.items():
            if f not in output:
                drift.append(Drift(f, "missing", expected, None))
                continue
            actual = output[f]
            if isinstance(expected, (int, float)) and not isinstance(expected, bool) \
                    and isinstance(actual, (int, float)) and not isinstance(actual, bool):
                if abs(actual - expected) > numeric_tolerance:
                    drift.append(Drift(f, "value", expected, actual))
            elif expected != actual:
                drift.append(Drift(f, "value", expected, actual))
        for f in output:
            if f not in baseline:
                drift.append(Drift(f, "extra", None, output[f]))
        return SnapshotReport(name, not drift, tuple(drift))
