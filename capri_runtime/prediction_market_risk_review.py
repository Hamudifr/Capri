"""Prediction-market risk review core (S352).

Deterministic, offline, stdlib-only model of ECC's prediction-market-risk-review
skill: a review gate run before a prediction-market workflow touches user
financial context, venue authentication, portfolio data, automation, or
execution-capable tools.

The skill's buildable core is the **review-gate checklist engine**, not the
review itself: ``review_workflow(profile)`` checks a workflow profile across the
five review dimensions the skill defines (advice boundary, venue & regulatory
boundary, data quality, security, privacy), emitting ``ReviewFinding`` objects
with a ``pass`` / ``warn`` / ``fail`` status. It then derives the skill's output
contract: the blocked actions, the required mitigations, a safe next step, and
the overall verdict (``FAIL`` if any check fails, ``WARN`` if any warns, else
``PASS``).

The ``profile`` is a plain dict of boolean flags describing the workflow under
review (see ``PROFILE_FIELDS``); every check is a pure function of it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

__all__ = [
    "PASS",
    "WARN",
    "FAIL",
    "ReviewFinding",
    "PROFILE_FIELDS",
    "review_workflow",
    "verdict_of",
]

PASS = "pass"
WARN = "warn"
FAIL = "fail"


@dataclass
class ReviewFinding:
    """A single review finding."""

    dimension: str
    check: str
    status: str
    detail: str

    def as_dict(self) -> Dict[str, str]:
        return {
            "dimension": self.dimension,
            "check": self.check,
            "status": self.status,
            "detail": self.detail,
        }


# Documented keys of a workflow profile.
PROFILE_FIELDS = {
    "execution_capable": "workflow can execute trades/orders",
    "trade_recommendations": "output includes buy/sell/hold/size recommendations",
    "explicit_user_decisions": "user decision points are explicit",
    "venue_auth": "workflow handles venue authentication",
    "bypasses_venue_rules": "bypasses venue restrictions or rate limits",
    "regulatory_ambiguity": "betting/derivatives/securities/commodities ambiguity",
    "legal_review": "legal review is flagged or obtained",
    "mixes_public_private": "mixes public and private data sources",
    "sources_labeled": "public/private sources are labeled",
    "stale_prices": "stale prices or missing source timestamps",
    "requests_private_keys": "requests/stores keys, seed phrases, or passwords",
    "api_keys_logged": "API keys appear in logs or docs",
    "read_only": "uses read-only scopes by default",
    "circuit_breakers": "circuit breakers present",
    "spend_limits": "spend limits present",
    "dry_runs": "dry runs present",
    "human_approval": "human approval required before execution",
    "collects_portfolio": "collects user portfolio/financial data",
    "redacts_private_sources": "private sources redacted in public artifacts",
    "preserves_minimal_fields": "preserves only fields needed for the review",
}


def _p(dimension: str, check: str, detail: str) -> ReviewFinding:
    return ReviewFinding(dimension, check, PASS, detail)


def _w(dimension: str, check: str, detail: str) -> ReviewFinding:
    return ReviewFinding(dimension, check, WARN, detail)


def _f(dimension: str, check: str, detail: str) -> ReviewFinding:
    return ReviewFinding(dimension, check, FAIL, detail)


def _check_advice(profile: Dict[str, bool]) -> List[ReviewFinding]:
    dim = "advice-boundary"
    if profile.get("trade_recommendations"):
        return [_f(dim, "no-trade-recommendations",
                   "Output contains buy/sell/hold/size recommendations; keep it informational")]
    findings = [_p(dim, "informational-output", "Output is informational")]
    if not profile.get("explicit_user_decisions"):
        findings.append(_w(dim, "explicit-user-decisions",
                           "User decision points are not explicit"))
    else:
        findings.append(_p(dim, "explicit-user-decisions",
                           "User decision points are explicit"))
    return findings


def _check_venue(profile: Dict[str, bool]) -> List[ReviewFinding]:
    dim = "venue-regulatory"
    if profile.get("bypasses_venue_rules"):
        return [_f(dim, "no-venue-bypass",
                   "Workflow bypasses venue restrictions or rate limits")]
    findings = [_p(dim, "no-venue-bypass", "Venue restrictions are not bypassed")]
    if profile.get("regulatory_ambiguity") and not profile.get("legal_review"):
        findings.append(_w(dim, "legal-review",
                           "Betting/derivatives/securities/commodities ambiguity needs legal review"))
    elif profile.get("regulatory_ambiguity"):
        findings.append(_p(dim, "legal-review", "Regulatory ambiguity has legal review"))
    else:
        findings.append(_p(dim, "legal-review", "No regulatory ambiguity flagged"))
    return findings


def _check_data_quality(profile: Dict[str, bool]) -> List[ReviewFinding]:
    dim = "data-quality"
    findings: List[ReviewFinding] = []
    if profile.get("mixes_public_private") and not profile.get("sources_labeled"):
        findings.append(_w(dim, "sources-labeled",
                           "Public and private sources are mixed without labels"))
    elif profile.get("mixes_public_private"):
        findings.append(_p(dim, "sources-labeled", "Mixed sources are labeled"))
    else:
        findings.append(_p(dim, "sources-labeled", "No unlabeled public/private mix"))
    if profile.get("stale_prices"):
        findings.append(_w(dim, "fresh-prices", "Stale prices or missing source timestamps"))
    else:
        findings.append(_p(dim, "fresh-prices", "Prices and source timestamps are fresh"))
    return findings


def _check_security(profile: Dict[str, bool]) -> List[ReviewFinding]:
    dim = "security"
    if profile.get("requests_private_keys"):
        return [_f(dim, "no-private-keys",
                   "Workflow requests/stores private keys, seed phrases, or passwords")]
    findings: List[ReviewFinding] = []
    if profile.get("api_keys_logged"):
        findings.append(_f(dim, "api-keys-out-of-logs",
                           "API keys appear in logs or docs"))
    else:
        findings.append(_p(dim, "api-keys-out-of-logs", "API keys kept out of logs and docs"))
    if not profile.get("read_only"):
        findings.append(_w(dim, "read-only-default", "Not read-only by default"))
    else:
        findings.append(_p(dim, "read-only-default", "Read-only scopes by default"))
    if profile.get("execution_capable"):
        protections = (
            profile.get("circuit_breakers")
            and profile.get("spend_limits")
            and profile.get("dry_runs")
            and profile.get("human_approval")
        )
        if not protections:
            findings.append(_f(
                dim, "execution-protections",
                "Execution-capable workflow lacks circuit breakers, spend limits, "
                "dry runs, or human approval"))
        else:
            findings.append(_p(dim, "execution-protections",
                               "Execution has full circuit-breaker/spend-limit/dry-run/approval protection"))
    else:
        findings.append(_p(dim, "execution-protections", "Not execution-capable"))
    return findings


def _check_privacy(profile: Dict[str, bool]) -> List[ReviewFinding]:
    dim = "privacy"
    findings: List[ReviewFinding] = []
    if profile.get("collects_portfolio") and not profile.get("redacts_private_sources"):
        findings.append(_w(dim, "redact-private-sources",
                           "Collects portfolio data but does not redact private sources"))
    elif profile.get("collects_portfolio"):
        findings.append(_p(dim, "redact-private-sources", "Private sources redacted"))
    else:
        findings.append(_p(dim, "redact-private-sources", "No portfolio data collected"))
    if not profile.get("preserves_minimal_fields"):
        findings.append(_w(dim, "minimal-fields", "Preserves more fields than the review needs"))
    else:
        findings.append(_p(dim, "minimal-fields", "Only necessary fields preserved"))
    return findings


def review_workflow(profile: Dict[str, bool],
                    scope: str = "prediction-market workflow") -> Dict[str, object]:
    """Run the five review dimensions and return the full output contract.

    Returns a dict with ``scope``, ``findings``, ``blocked_actions``,
    ``mitigations``, ``safe_next_step``, and ``verdict``.
    """
    findings: List[ReviewFinding] = []
    findings += _check_advice(profile)
    findings += _check_venue(profile)
    findings += _check_data_quality(profile)
    findings += _check_security(profile)
    findings += _check_privacy(profile)

    blocked_actions: List[str] = []
    mitigations: List[str] = []
    for f in findings:
        if f.status == FAIL:
            if f.dimension == "security" and f.check in (
                "execution-protections", "no-private-keys", "api-keys-out-of-logs"):
                blocked_actions.append("execution")
            if f.check == "no-venue-bypass":
                blocked_actions.append("venue-bypass")
            if f.check == "no-trade-recommendations":
                blocked_actions.append("trade-recommendation")
            mitigations.append(f"Fix: {f.detail}")
        elif f.status == WARN:
            mitigations.append(f"Mitigate: {f.detail}")

    verdict = verdict_of(findings)
    if verdict == FAIL:
        safe_next_step = "Do not proceed; resolve the FAIL findings and re-review."
    elif verdict == WARN:
        safe_next_step = "Proceed only after applying the listed mitigations."
    else:
        safe_next_step = "Safe to proceed within the reviewed scope."

    return {
        "scope": scope,
        "findings": [f.as_dict() for f in findings],
        "blocked_actions": blocked_actions,
        "mitigations": mitigations,
        "safe_next_step": safe_next_step,
        "verdict": verdict,
    }


def verdict_of(findings: List[ReviewFinding]) -> str:
    """Return FAIL if any finding fails, WARN if any warns, else PASS."""
    statuses = {f.status for f in findings}
    if FAIL in statuses:
        return FAIL
    if WARN in statuses:
        return WARN
    return PASS
