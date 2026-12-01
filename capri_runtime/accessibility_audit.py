"""Accessibility audit report — the WCAG 2.2 check contract, made bounded.

ECC's ``accessibility`` skill ensures digital interfaces are Perceivable,
Operable, Understandable, and Robust (POUR) per WCAG 2.2 Level AA, with
measurable success criteria: text contrast (4.5:1 normal, 3:1 large/UI),
minimum target size (24x24 CSS pixels), visible focus, and more. Its buildable
core is the **audit checklist** turned into measurable checks.

This module turns that checklist into a deterministic, count-backed audit.
`AccessibilityCheck` captures one WCAG success criterion with its required
threshold, the measured value, and the unit, and computes pass/fail (a check
passes when the measured value meets the requirement). `AccessibilityAudit`
aggregates checks into a compliance report: a computed compliance rate, the
list of failing checks, and an overall pass (all checks pass).

The point is that "this UI is accessible" becomes a measurable, checkable
claim against explicit WCAG thresholds, not a vague impression. Deterministic,
offline, stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from capri_core.validation import contains_surrogate


class AccessibilityAuditError(ValueError):
    """Accessibility audit input violates the bounded contract."""


def _text(value, field_name, maximum, *, empty=False):
    if type(value) is not str or len(value) > maximum or (
        not empty and not value.strip()
    ):
        raise AccessibilityAuditError(f"{field_name} is invalid")
    if contains_surrogate(value):
        raise AccessibilityAuditError(f"{field_name} contains invalid Unicode")
    return value


@dataclass(frozen=True, slots=True)
class AccessibilityCheck:
    """One WCAG success criterion with its required threshold and measured value.

    A check passes when ``measured`` meets ``required`` for the given
    ``comparison``: ``"at_least"`` (measured >= required, the common case for
    contrast and target size) or ``"at_most"`` (measured <= required).
    """

    criterion: str
    description: str
    required: float
    measured: float
    unit: str
    comparison: str = "at_least"

    def __post_init__(self) -> None:
        _text(self.criterion, "criterion", 128)
        _text(self.description, "description", 512)
        if isinstance(self.required, bool) or not isinstance(self.required, (int, float)):
            raise AccessibilityAuditError("required must be a number")
        if isinstance(self.measured, bool) or not isinstance(self.measured, (int, float)):
            raise AccessibilityAuditError("measured must be a number")
        _text(self.unit, "unit", 32, empty=True)
        if self.comparison not in ("at_least", "at_most"):
            raise AccessibilityAuditError("comparison must be 'at_least' or 'at_most'")

    @property
    def passed(self) -> bool:
        if self.comparison == "at_least":
            return self.measured >= self.required
        return self.measured <= self.required


@dataclass(frozen=True, slots=True)
class AccessibilityAudit:
    """A WCAG 2.2 accessibility audit: a set of checks and a compliance report."""

    target: str
    checks: tuple

    def __post_init__(self) -> None:
        _text(self.target, "target", 256)
        if type(self.checks) is not tuple or any(
                type(c) is not AccessibilityCheck for c in self.checks):
            raise AccessibilityAuditError("checks must be a tuple of AccessibilityCheck")

    @property
    def passed_checks(self) -> tuple:
        return tuple(c for c in self.checks if c.passed)

    @property
    def failing_checks(self) -> tuple:
        return tuple(c for c in self.checks if not c.passed)

    @property
    def compliance_rate(self) -> float:
        """Fraction of checks that pass (0.0 when there are no checks)."""
        if not self.checks:
            return 0.0
        return len(self.passed_checks) / len(self.checks)

    @property
    def passed(self) -> bool:
        """True only when every check passes (and there is at least one)."""
        return bool(self.checks) and not self.failing_checks


def build_audit(target, checks) -> AccessibilityAudit:
    """Construct an :class:`AccessibilityAudit`, validating the inputs."""
    if type(target) is not str or not target.strip() or len(target) > 256:
        raise AccessibilityAuditError("target is invalid")
    if contains_surrogate(target):
        raise AccessibilityAuditError("target contains invalid Unicode")
    if type(checks) is not tuple or any(type(c) is not AccessibilityCheck for c in checks):
        raise AccessibilityAuditError("checks must be a tuple of AccessibilityCheck")
    return AccessibilityAudit(target, checks)


@dataclass(slots=True)
class AccessibilityLedger:
    """A bounded FIFO history of accessibility audits."""

    max_size: int = 16
    _audits: list = field(default_factory=list)

    def __post_init__(self) -> None:
        if isinstance(self.max_size, bool) or not isinstance(self.max_size, int) \
                or not 1 <= self.max_size <= 64:
            raise AccessibilityAuditError("max_size must be an integer from 1 through 64")

    def record(self, target, checks) -> AccessibilityAudit:
        """Build and record an audit, evicting the oldest if bounded."""
        audit = build_audit(target, checks)
        self._audits.append(audit)
        if len(self._audits) > self.max_size:
            del self._audits[: len(self._audits) - self.max_size]
        return audit

    def all(self) -> tuple:
        return tuple(self._audits)

    def count(self) -> int:
        return len(self._audits)
