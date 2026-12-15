"""Production audit core (S381).

Deterministic, stdlib-only model of ECC's production-audit skill: local-evidence
production-readiness audit for shipped apps, pre-launch reviews, and
"what breaks in prod?" checks. The skill ships risk lenses, a scoring table
with hard caps, and an output format; the adoptable deterministic core is the
**lens classification, scoring, capping, and recommendation machinery**:

* ``RISK_LENSES`` / ``classify_lens(concern)`` -> the risk lens a concern
  belongs to (security/auth, data integrity, payments/webhooks, operations,
  user experience);
* ``SCORING_BANDS`` / ``score_band(score)`` -> the readiness band from a
  numeric score (Blocked / Risky / Launchable With Caveats / Strong);
* ``HARD_CAP_69_FLAGS`` / ``HARD_CAP_84_FLAGS`` / ``apply_caps(score, ...)`` ->
  the deterministic hard caps (cap at 69 for critical gaps, cap at 84 for
  CI/test gaps);
* ``ProductionAudit`` / ``audit_production(...)`` -> the audit report with a
  capped score, band, and blockers/high-value-fixes;
* ``format_report(report)`` -> render the report.

Scoring forces prioritization; it does not imply mathematical certainty.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List

__all__ = [
    "RISK_LENSES",
    "SCORING_BANDS",
    "HARD_CAP_69_FLAGS",
    "HARD_CAP_84_FLAGS",
    "classify_lens",
    "score_band",
    "apply_caps",
    "ProductionAudit",
    "audit_production",
    "format_report",
]

RISK_LENSES: Dict[str, str] = {
    "security_auth": "Security and auth (routes, server-side enforcement, secrets)",
    "data_integrity": "Data integrity (migrations, backfills, idempotent writes)",
    "payments_webhooks": "Payments and webhooks (signatures, idempotency, replay)",
    "operations": "Operations (clean startup, env validation, health, rollback)",
    "user_experience": "User experience (launch paths, mobile, error states)",
}

# Scoring bands (min_score -> band name).
SCORING_BANDS: List[tuple] = [
    (85, "Strong"),
    (70, "Launchable With Caveats"),
    (50, "Risky"),
    (0, "Blocked"),
]

# Flags that cap the score at 69 (critical gaps).
HARD_CAP_69_FLAGS: List[str] = [
    "auth_missing",
    "webhooks_not_idempotent",
    "migrations_unsafe",
    "secrets_exposed",
    "no_rollback_path",
]

# Flags that cap the score at 84 (CI/test gaps).
HARD_CAP_84_FLAGS: List[str] = [
    "ci_not_green",
    "launch_path_not_tested",
]


def classify_lens(concern: str) -> str:
    """Classify a production concern into a risk lens.

    Matches keyword signals; defaults to operations for unrecognized input.
    """
    c = concern.strip().lower()
    signals = {
        "security_auth": ("auth", "secret", "cors", "csrf", "rate limit", "prompt injection", "route"),
        "data_integrity": ("migration", "backfill", "data", "idempotent", "tenancy", "grant"),
        "payments_webhooks": ("payment", "webhook", "stripe", "subscription", "fulfillment", "replay"),
        "operations": ("startup", "environment", "health", "rollback", "deploy", "log", "incident"),
        "user_experience": ("mobile", "form", "loading", "empty state", "error state", "ux", "launch path"),
    }
    for lens in ("security_auth", "data_integrity", "payments_webhooks",
                 "operations", "user_experience"):
        if any(sig in c for sig in signals[lens]):
            return lens
    return "operations"


def score_band(score: int) -> str:
    """Return the readiness band for a numeric score."""
    for threshold, band in SCORING_BANDS:
        if score >= threshold:
            return band
    return "Blocked"


def apply_caps(
    score: int, cap69_flags: List[str], cap84_flags: List[str]
) -> int:
    """Apply the deterministic hard caps to a base score.

    Caps at 69 if any critical-gap flag is set; otherwise caps at 84 if any
    CI/test-gap flag is set. The most restrictive applicable cap wins.
    """
    if any(flag in cap69_flags for flag in HARD_CAP_69_FLAGS):
        return min(score, 69)
    if any(flag in cap84_flags for flag in HARD_CAP_84_FLAGS):
        return min(score, 84)
    return score


@dataclass(frozen=True, slots=True)
class ProductionAudit:
    """A deterministic production-readiness audit."""

    score: int
    band: str
    blockers: List[str] = field(default_factory=list)
    high_value_fixes: List[str] = field(default_factory=list)


def audit_production(
    base_score: int,
    cap69_flags: List[str] = (),
    cap84_flags: List[str] = (),
    blockers: List[str] = (),
    high_value_fixes: List[str] = (),
) -> ProductionAudit:
    """Produce a production audit: cap the score, derive the band."""
    score = apply_caps(base_score, list(cap69_flags), list(cap84_flags))
    return ProductionAudit(
        score=score,
        band=score_band(score),
        blockers=list(blockers),
        high_value_fixes=list(high_value_fixes),
    )


def format_report(report: ProductionAudit) -> str:
    """Render the production audit report."""
    lines = [
        f"Production audit: {report.score}/100, {report.band}.",
        "",
    ]
    if report.blockers:
        lines.append("Blockers:")
        for b in report.blockers:
            lines.append(f"  - {b}")
        lines.append("")
    if report.high_value_fixes:
        lines.append("High-value fixes:")
        for h in report.high_value_fixes:
            lines.append(f"  - {h}")
        lines.append("")
    return "\n".join(lines) + "\n"
