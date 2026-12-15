"""S166: vulnerability disclosure and bug-bounty security.

Encodes the disclosure object model: findings, disclosure timelines,
safe-harbor posture, coordinated-disclosure states, bounty
eligibility, and disclosure risk scoring.

Dependency-free (stdlib only).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

__all__ = [
    "VulnerabilityFinding",
    "DisclosurePolicy",
    "DisclosureTimeline",
    "DisclosureError",
    "FindingVerdict",
    "PolicyVerdict",
    "TimelineVerdict",
    "DisclosureRisk",
    "check_finding",
    "check_policy",
    "check_timeline",
    "score_disclosure_risk",
]


class DisclosureError(ValueError):
    """Raised on invalid disclosure-model input."""


@dataclass(frozen=True)
class VulnerabilityFinding:
    finding_id: str
    severity: str
    reporter_trusted: bool
    reproduces: bool
    details_complete: bool

    def __post_init__(self) -> None:
        if not self.finding_id:
            raise DisclosureError("finding_id is required")
        if self.severity not in ("low", "medium", "high", "critical"):
            raise DisclosureError("invalid finding severity")


@dataclass(frozen=True)
class DisclosurePolicy:
    policy_id: str
    safe_harbor_enabled: bool
    coordinated_disclosure: bool
    allow_public_after_fix: bool
    fix_window_days: float


@dataclass(frozen=True)
class DisclosureTimeline:
    timeline_id: str
    finding_id: str
    reported_day: float
    fixed_day: float
    disclosed_day: float


@dataclass(frozen=True)
class FindingVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class PolicyVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class TimelineVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class DisclosureRisk:
    score: float
    level: str
    factors: Tuple[str, ...] = ()


def check_finding(finding: VulnerabilityFinding) -> FindingVerdict:
    """Check a finding's report quality and trust posture."""
    reasons: List[str] = []
    if not finding.reporter_trusted:
        reasons.append("reporter-untrusted")
    if not finding.reproduces:
        reasons.append("finding-not-reproducible")
    if not finding.details_complete:
        reasons.append("finding-details-incomplete")
    return FindingVerdict(safe=not reasons, reasons=tuple(reasons))


def check_policy(policy: DisclosurePolicy) -> PolicyVerdict:
    """Check a disclosure policy's safe-harbor and timeline
    posture."""
    reasons: List[str] = []
    if not policy.safe_harbor_enabled:
        reasons.append("no-safe-harbor")
    if not policy.coordinated_disclosure:
        reasons.append("no-coordinated-disclosure")
    if not policy.allow_public_after_fix:
        reasons.append("no-public-disclosure-path")
    if policy.fix_window_days < 30.0:
        reasons.append("fix-window-too-short")
    return PolicyVerdict(safe=not reasons, reasons=tuple(reasons))


def check_timeline(timeline: DisclosureTimeline,
                   fix_window_days: float) -> TimelineVerdict:
    """Check a disclosure timeline's fix and disclosure timing."""
    reasons: List[str] = []
    if timeline.fixed_day < timeline.reported_day:
        reasons.append("fix-before-report")
    if timeline.disclosed_day < timeline.fixed_day:
        reasons.append("disclosed-before-fixed")
    if timeline.fixed_day - timeline.reported_day > fix_window_days:
        reasons.append("fix-overdue")
    return TimelineVerdict(safe=not reasons, reasons=tuple(reasons))


def score_disclosure_risk(finding: FindingVerdict,
                          policy: PolicyVerdict,
                          timeline: TimelineVerdict,
                          public_before_fix: bool) -> DisclosureRisk:
    """Score disclosure risk from finding, policy, timeline, and
    premature-public posture."""
    score = 0.0
    factors: List[str] = []
    if public_before_fix:
        score += 30.0
        factors.append("public-before-fix")
    if not policy.safe:
        score += 25.0
        factors.extend(policy.reasons)
    if not timeline.safe:
        score += 25.0
        factors.extend(timeline.reasons)
    if not finding.safe:
        score += 20.0
        factors.extend(finding.reasons)
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return DisclosureRisk(score, level, tuple(factors))
