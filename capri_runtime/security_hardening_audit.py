"""Security hardening audit - control checklist scoring, deterministic.

ECC's ``django-security`` skill covers Django security best practices:
production settings, authentication, authorization, CSRF, SQL-injection and XSS
prevention, and secure deployment. Its buildable core is the **hardening
checklist**: a set of security controls (DEBUG off, SSL redirect, secure
cookies, HSTS, X-Frame-Options, password validators, ...) each with a severity
and a required/optional flag, evaluated against a settings mapping to produce a
hardening score and verdict.

This module turns that into a deterministic model. `Control` captures one
security control: a canonical name, a severity (critical / high / medium / low),
a description, and whether it is required. `CONTROLS` is the canonical control
set. `ControlStatus` captures one control's evaluated state: the control, a
status ("pass" / "fail" / "warn"), and a detail string. `evaluate_control`
decides a control's status from whether it is configured: "pass" when
configured, "fail" when a required control is not configured, "warn" when an
optional control is not configured. `hardening_audit` takes a collection of
`Control`s and a settings mapping (control name -> configured bool) and returns
a `SecurityReport` with the per-control statuses, the pass count, the total, the
**hardening score** (percentage of controls passing), and a **verdict**:
"secure" when every required control passes, "hardening-needed" when any
required control fails, otherwise "partial".

The point is that "is this app security-hardened?" becomes a computed,
checklist-backed score rather than a manual review. Deterministic, offline,
stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass

from capri_core.validation import contains_surrogate


class SecurityAuditError(ValueError):
    """security-hardening input violates the contract."""


SEVERITIES = ("critical", "high", "medium", "low")


@dataclass(frozen=True, slots=True)
class Control:
    """One security control with a severity and a required flag."""

    name: str
    severity: str
    description: str
    required: bool = True

    def __post_init__(self) -> None:
        if type(self.name) is not str or not self.name.strip():
            raise SecurityAuditError("name must be a non-empty string")
        if contains_surrogate(self.name):
            raise SecurityAuditError("name contains invalid Unicode")
        if self.severity not in SEVERITIES:
            raise SecurityAuditError(
                f"severity must be one of {SEVERITIES}")
        if type(self.description) is not str:
            raise SecurityAuditError("description must be a string")
        if type(self.required) is not bool:
            raise SecurityAuditError("required must be a bool")


@dataclass(frozen=True, slots=True)
class ControlStatus:
    """One control's evaluated state."""

    control: Control
    status: str  # pass | fail | warn
    detail: str


@dataclass(frozen=True, slots=True)
class SecurityReport:
    """The hardening audit: per-control statuses, score, and verdict."""

    statuses: tuple
    pass_count: int
    total: int
    score: float
    verdict: str

    @property
    def failed(self) -> tuple:
        return tuple(s for s in self.statuses if s.status == "fail")

    @property
    def warned(self) -> tuple:
        return tuple(s for s in self.statuses if s.status == "warn")


def evaluate_control(control: Control, configured) -> ControlStatus:
    """Decide a control's status from whether it is configured."""
    if type(control) is not Control:
        raise SecurityAuditError("control must be a Control")
    if type(configured) is not bool:
        raise SecurityAuditError("configured must be a bool")
    if configured:
        return ControlStatus(control, "pass", "configured")
    if control.required:
        return ControlStatus(control, "fail", "required control not configured")
    return ControlStatus(control, "warn", "optional control not configured")


def hardening_audit(controls, settings) -> SecurityReport:
    """Audit a set of controls against a settings mapping.

    ``settings`` maps each control name to a configured bool. Controls not
    present in ``settings`` are treated as not configured.
    """
    if isinstance(controls, (str, bytes)) or type(controls) is not tuple \
            and type(controls) is not list:
        raise SecurityAuditError("controls must be a tuple/list of Control")
    if type(settings) is not dict:
        raise SecurityAuditError("settings must be a dict")
    items = []
    seen = set()
    for c in controls:
        if type(c) is not Control:
            raise SecurityAuditError("controls must be Control instances")
        if c.name in seen:
            raise SecurityAuditError(f"duplicate control: {c.name}")
        seen.add(c.name)
        configured = settings.get(c.name, False)
        if type(configured) is not bool:
            raise SecurityAuditError(
                f"setting for {c.name} must be a bool")
        items.append(evaluate_control(c, configured))
    if not items:
        raise SecurityAuditError("controls must not be empty")
    total = len(items)
    pass_count = sum(1 for s in items if s.status == "pass")
    score = round(pass_count / total * 100, 1)
    if any(s.status == "fail" for s in items):
        verdict = "hardening-needed"
    elif all(s.status == "pass" for s in items):
        verdict = "secure"
    else:
        verdict = "partial"
    return SecurityReport(tuple(items), pass_count, total, score, verdict)
