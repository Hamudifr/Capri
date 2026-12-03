"""Unified Notifications Ops patterns core (S531).

Deterministic, stdlib-only model of ECC's `unified-notifications-ops`
skill: designing and maintaining a unified notification system with a
severity model, routing rules, dedup, and auditability. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> notification area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (one severity, no routing, no dedup, no
  suppression, no quiet hours, dedup overlong, no audit, no
  fallback);
* ``UnifiedNotificationsOpsReview`` / ``review_unified_notifications_ops_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_SEVERITY", "AREA_ROUTING", "AREA_DEDUP", "AREA_SUPPRESSION", "AREA_QUIET", "AREA_AUDIT",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "UnifiedNotificationsOpsReview", "review_unified_notifications_ops_code", "format_review",
]

AREA_SEVERITY = "severity_model"
AREA_ROUTING = "routing_rules"
AREA_DEDUP = "deduplication"
AREA_SUPPRESSION = "suppression"
AREA_QUIET = "quiet_hours"
AREA_AUDIT = "auditability"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SEVERITY: "Severity model: every event is classified, never just 'info'",
    AREA_ROUTING: "Routing rules: severity + channel + audience decides the destination",
    AREA_DEDUP: "Deduplication: group repeats into one notification with a count",
    AREA_SUPPRESSION: "Suppression: suppress known-noisy events at the source",
    AREA_QUIET: "Quiet hours: respect quiet hours for non-urgent events",
    AREA_AUDIT: "Auditability: every delivered and suppressed notification is recorded",
}

IDIOMS: Dict[str, str] = {
    AREA_SEVERITY: "Define and apply a severity model to every event",
    AREA_ROUTING: "Route by severity, channel, and audience",
    AREA_DEDUP: "Deduplicate repeats into one notification with a count",
    AREA_SUPPRESSION: "Suppress known-noisy events at the source",
    AREA_QUIET: "Honour quiet hours for non-urgent events",
    AREA_AUDIT: "Record every delivered and suppressed notification",
}


def _one_severity(code: str) -> bool:
    return bool(re.search(r"(?i)(severity|level)", code)) and bool(
        re.search(r"(?i)(one.*severity|single.*severity|all.*info)", code)
    ) and not bool(re.search(r"(?i)(severity.*model|multi.*level)", code))


def _no_routing(code: str) -> bool:
    return bool(re.search(r"(?i)(routing|channel)", code)) and bool(
        re.search(r"(?i)(no.*routing|routing.*omitted|no.*channel.*rule)", code)
    ) and not bool(re.search(r"(?i)(routing.*rule|route.*by)", code))


def _no_dedup(code: str) -> bool:
    return bool(re.search(r"(?i)(dedup|repeat)", code)) and bool(
        re.search(r"(?i)(no.*dedup|dedup.*omitted|no.*grouping)", code)
    ) and not bool(re.search(r"(?i)(dedup.*apply|group.*count)", code))


def _no_suppression(code: str) -> bool:
    return bool(re.search(r"(?i)(suppress|noise)", code)) and bool(
        re.search(r"(?i)(no.*suppress|suppression.*omitted|noise.*unhandled)", code)
    ) and not bool(re.search(r"(?i)(suppress.*at.*source|suppression.*applied)", code))


def _no_quiet_hours(code: str) -> bool:
    return bool(re.search(r"(?i)(quiet|hours)", code)) and bool(
        re.search(r"(?i)(no.*quiet.*hours|ignore.*quiet|quiet.*omitted)", code)
    ) and not bool(re.search(r"(?i)(respect.*quiet|quiet.*hours.*honour)", code))


def _dedup_overlong(code: str) -> bool:
    return bool(re.search(r"(?i)(dedup|window)", code)) and bool(
        re.search(r"(?i)(dedup.*overlong|too.*long.*window|no.*window.*bound)", code)
    ) and not bool(re.search(r"(?i)(bounded.*window|window.*defined)", code))


def _no_audit(code: str) -> bool:
    return bool(re.search(r"(?i)(audit|record)", code)) and bool(
        re.search(r"(?i)(no.*audit|audit.*omitted|no.*record)", code)
    ) and not bool(re.search(r"(?i)(audit.*record.*kept|audit.*log.*kept|record.*kept)", code))


def _no_fallback(code: str) -> bool:
    return bool(re.search(r"(?i)(fallback|degrade)", code)) and bool(
        re.search(r"(?i)(no.*fallback|fallback.*omitted)", code)
    ) and not bool(re.search(r"(?i)(fallback.*defined|degraded.*path)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "one_severity": "Every event at one severity instead of a severity model",
    "no_routing": "Notifications with no routing rules",
    "no_dedup": "Missing deduplication of repeat events",
    "no_suppression": "Known-noisy events not suppressed at the source",
    "no_quiet_hours": "No quiet-hours handling for non-urgent events",
    "dedup_overlong": "Overlong deduplication window without a bound",
    "no_audit": "No audit record for delivered or suppressed notifications",
    "no_fallback": "No fallback path when a channel fails or degrades",
}
_ANTI_CHECKS = {
    "one_severity": _one_severity,
    "no_routing": _no_routing,
    "no_dedup": _no_dedup,
    "no_suppression": _no_suppression,
    "no_quiet_hours": _no_quiet_hours,
    "dedup_overlong": _dedup_overlong,
    "no_audit": _no_audit,
    "no_fallback": _no_fallback,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_SEVERITY: ("severity model", "severity", "classified"),
        AREA_ROUTING: ("routing rules", "routing", "channel"),
        AREA_DEDUP: ("deduplication", "dedup", "group repeats"),
        AREA_SUPPRESSION: ("suppression", "suppress", "noisy"),
        AREA_QUIET: ("quiet hours", "quiet", "hours"),
        AREA_AUDIT: ("auditability", "audit", "recorded"),
    }
    for area in (AREA_SEVERITY, AREA_ROUTING, AREA_DEDUP, AREA_SUPPRESSION, AREA_QUIET, AREA_AUDIT):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SEVERITY


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SEVERITY])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class UnifiedNotificationsOpsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_unified_notifications_ops_code(code: str) -> UnifiedNotificationsOpsReview:
    area = classify_pattern_area(code)
    return UnifiedNotificationsOpsReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: UnifiedNotificationsOpsReview) -> str:
    lines = ["# Unified Notifications Ops Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
