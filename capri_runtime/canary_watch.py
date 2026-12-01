"""Canary watch - the post-deploy threshold watchdog, made deterministic.

ECC's ``canary-watch`` skill monitors a deployed URL after releases by checking
HTTP endpoints, console errors, performance metrics, static assets, and SSE
streams, and flags regressions against critical / warning / info thresholds.
Its buildable core is that **threshold evaluation**: each check has an observed
value and a baseline, and the watchdog compares the value against configured
rules, computing the delta, and rolls the checks up into an overall verdict
(``HEALTHY`` / ``WARNING`` / ``CRITICAL``) with the offending checks reported.

This module turns that into a deterministic, offline evaluator. `CanaryCheck`
captures one check's observed value and baseline (with a ``delta``); the rule
ops cover the skill's thresholds - greater/less/equal/not-equal, a **delta**
rule (value minus baseline above a threshold, e.g. "LCP increased > 500ms"), a
**ratio** rule (value above a factor of baseline, e.g. "response time > 2x
baseline"), and an **is_none** rule (e.g. an SSE stream that cannot connect).
`DEFAULT_RULES` encodes the skill's critical/warning thresholds. `watch_canary`
applies the rules to each check, returns the highest matching level, and rolls
the checks up into a `CanaryReport` whose ``status`` is CRITICAL if any check
is critical, WARNING if any is warning, else HEALTHY.

The point is that "is this deploy clean?" becomes a computed verdict from
observed checks against explicit thresholds. Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from capri_core.validation import contains_surrogate


class CanaryWatchError(ValueError):
    """Canary-watch input violates the contract."""


class CheckLevel:
    """The severity levels a check can carry."""

    HEALTHY = "healthy"
    WARNING = "warning"
    CRITICAL = "critical"

    ORDER = {HEALTHY: 0, WARNING: 1, CRITICAL: 2}


class RuleOp:
    """The comparison operators a threshold rule can use."""

    GT = "gt"          # value > threshold
    LT = "lt"          # value < threshold
    GTE = "gte"        # value >= threshold
    LTE = "lte"        # value <= threshold
    NE = "ne"          # value != threshold
    EQ = "eq"          # value == threshold
    DELTA_GT = "delta_gt"   # (value - baseline) > threshold
    RATIO_GT = "ratio_gt"   # value > threshold * baseline
    IS_NONE = "is_none"     # value is None

    ALL = frozenset((GT, LT, GTE, LTE, NE, EQ, DELTA_GT, RATIO_GT, IS_NONE))


def _apply_op(op, value, baseline, threshold):
    if op == RuleOp.IS_NONE:
        return value is None
    if value is None:
        return False
    if op == RuleOp.GT:
        return value > threshold
    if op == RuleOp.LT:
        return value < threshold
    if op == RuleOp.GTE:
        return value >= threshold
    if op == RuleOp.LTE:
        return value <= threshold
    if op == RuleOp.NE:
        return value != threshold
    if op == RuleOp.EQ:
        return value == threshold
    if op == RuleOp.DELTA_GT:
        return baseline is not None and (value - baseline) > threshold
    if op == RuleOp.RATIO_GT:
        return baseline not in (None, 0) and value > threshold * baseline
    return False


@dataclass(frozen=True, slots=True)
class CanaryRule:
    """One threshold rule: check name, level, operator, threshold."""

    check: str
    level: str
    op: str
    threshold: float

    def __post_init__(self) -> None:
        if type(self.check) is not str or not self.check.strip() or len(self.check) > 128:
            raise CanaryWatchError("check is invalid")
        if contains_surrogate(self.check):
            raise CanaryWatchError("check contains invalid Unicode")
        if self.level not in CheckLevel.ORDER:
            raise CanaryWatchError("level is invalid")
        if self.op not in RuleOp.ALL:
            raise CanaryWatchError("op is invalid")
        if op_needs_threshold(self.op) and (
                isinstance(self.threshold, bool)
                or not isinstance(self.threshold, (int, float))):
            raise CanaryWatchError("threshold must be a number")


def op_needs_threshold(op):
    return op != RuleOp.IS_NONE


@dataclass(frozen=True, slots=True)
class CanaryCheck:
    """One observed check with its baseline."""

    name: str
    value: float | None
    baseline: float | None = None

    def __post_init__(self) -> None:
        if type(self.name) is not str or not self.name.strip() or len(self.name) > 128:
            raise CanaryWatchError("name is invalid")
        if contains_surrogate(self.name):
            raise CanaryWatchError("name contains invalid Unicode")
        if self.value is not None and (isinstance(self.value, bool)
                                       or not isinstance(self.value, (int, float))):
            raise CanaryWatchError("value must be a number or None")
        if self.baseline is not None and (isinstance(self.baseline, bool)
                                          or not isinstance(self.baseline, (int, float))):
            raise CanaryWatchError("baseline must be a number or None")

    @property
    def delta(self) -> float | None:
        if self.value is None or self.baseline is None:
            return None
        return self.value - self.baseline


@dataclass(frozen=True, slots=True)
class CheckResult:
    """A check with its resolved level and the rule that triggered it."""

    check: CanaryCheck
    level: str
    rule: CanaryRule | None

    @property
    def is_critical(self) -> bool:
        return self.level == CheckLevel.CRITICAL

    @property
    def is_warning(self) -> bool:
        return self.level == CheckLevel.WARNING


@dataclass(frozen=True, slots=True)
class CanaryReport:
    """The rolled-up canary verdict."""

    status: str
    results: tuple

    def __post_init__(self) -> None:
        if self.status not in CheckLevel.ORDER:
            raise CanaryWatchError("status is invalid")
        if type(self.results) is not tuple or any(
                type(r) is not CheckResult for r in self.results):
            raise CanaryWatchError("results must be a tuple of CheckResult")

    @property
    def critical_checks(self) -> tuple:
        return tuple(r for r in self.results if r.is_critical)

    @property
    def warning_checks(self) -> tuple:
        return tuple(r for r in self.results if r.is_warning)

    @property
    def is_healthy(self) -> bool:
        return self.status == CheckLevel.HEALTHY


# The skill's thresholds, encoded as rules.
DEFAULT_RULES = (
    # HTTP status: critical unless 200.
    CanaryRule("http_status", CheckLevel.CRITICAL, RuleOp.NE, 200),
    # Console errors: critical > 5; any new error is a warning.
    CanaryRule("console_errors", CheckLevel.CRITICAL, RuleOp.GT, 5),
    CanaryRule("console_errors", CheckLevel.WARNING, RuleOp.GT, 0),
    # LCP (seconds): critical > 4; delta > 0.5s is a warning.
    CanaryRule("lcp_seconds", CheckLevel.CRITICAL, RuleOp.GT, 4.0),
    CanaryRule("lcp_seconds", CheckLevel.WARNING, RuleOp.DELTA_GT, 0.5),
    # CLS: warning > 0.1.
    CanaryRule("cls", CheckLevel.WARNING, RuleOp.GT, 0.1),
    # API latency (ms): warning > 2x baseline.
    CanaryRule("api_latency_ms", CheckLevel.WARNING, RuleOp.RATIO_GT, 2.0),
    # API status: critical unless 200.
    CanaryRule("api_status", CheckLevel.CRITICAL, RuleOp.NE, 200),
    # Static assets: critical if any bad (> 0).
    CanaryRule("static_asset_errors", CheckLevel.CRITICAL, RuleOp.GT, 0),
    # SSE heartbeat (ms): warning > 2x baseline; not connected is critical.
    CanaryRule("sse_heartbeat_ms", CheckLevel.WARNING, RuleOp.RATIO_GT, 2.0),
    CanaryRule("sse_heartbeat_ms", CheckLevel.CRITICAL, RuleOp.IS_NONE, 0.0),
)


def evaluate_check(check: CanaryCheck, rules) -> CheckResult:
    """Return the highest-level rule that `check` matches (HEALTHY if none)."""
    if type(check) is not CanaryCheck:
        raise CanaryWatchError("check must be a CanaryCheck")
    matched = None
    for rule in rules:
        if rule.check != check.name:
            continue
        if _apply_op(rule.op, check.value, check.baseline, rule.threshold):
            if matched is None or CheckLevel.ORDER[rule.level] > CheckLevel.ORDER[matched.level]:
                matched = rule
    level = matched.level if matched else CheckLevel.HEALTHY
    return CheckResult(check, level, matched)


def watch_canary(checks, rules=DEFAULT_RULES) -> CanaryReport:
    """Evaluate checks against rules and roll up the overall verdict.

    Status is CRITICAL if any check is critical, WARNING if any is warning,
    else HEALTHY.
    """
    if type(checks) is not tuple or not checks or any(
            type(c) is not CanaryCheck for c in checks):
        raise CanaryWatchError("checks must be a non-empty tuple of CanaryCheck")
    results = tuple(evaluate_check(c, rules) for c in checks)
    highest = CheckLevel.HEALTHY
    for r in results:
        if CheckLevel.ORDER[r.level] > CheckLevel.ORDER[highest]:
            highest = r.level
    return CanaryReport(highest, results)
