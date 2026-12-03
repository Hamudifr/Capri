"""Automation Audit Ops patterns core (S524).

Deterministic, stdlib-only model of ECC's `automation-audit-ops`
skill: scoring every automation in a project against purpose,
coverage, reliability, failure handling, and value, then acting on
the result — keep, merge, cut, or fix next. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> audit area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (score without classify, unactionable actions,
  no failure handling, every score at 3, skip findings, ignore
  evidence, no retrieval loop, no double record),
* ``AutomationAuditOpsReview`` / ``review_automation_audit_ops_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_SCORE", "AREA_CLASSIFY", "AREA_ACTION", "AREA_HOTSPOTS", "AREA_LOOP", "AREA_RECORDS",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "AutomationAuditOpsReview", "review_automation_audit_ops_code", "format_review",
]

AREA_SCORE = "score"
AREA_CLASSIFY = "classify_actions"
AREA_ACTION = "resolve_hotspots"
AREA_HOTSPOTS = "hotspots"
AREA_LOOP = "retrieval_loop"
AREA_RECORDS = "records"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SCORE: "Score each automation: purpose, coverage, reliability, failure handling, value",
    AREA_CLASSIFY: "Classify each score into keep, merge, cut, or fix next",
    AREA_ACTION: "Resolve hotspots: high-effort automations with low value first",
    AREA_HOTSPOTS: "Hotspots: automations that fail silently or break user expectations",
    AREA_LOOP: "Retrieval loop: read existing config, scripts, session logs before changing",
    AREA_RECORDS: "Records: one change record per fix or removal; never re-score unneeded",
}

IDIOMS: Dict[str, str] = {
    AREA_SCORE: "Score each automation on the five dimensions before acting",
    AREA_CLASSIFY: "Classify every score into keep, merge, cut, or fix next",
    AREA_ACTION: "Resolve hotspots and highest-effort low-value automations first",
    AREA_HOTSPOTS: "Treat silent failures and expectation-breaking automations as hotspots",
    AREA_LOOP: "Read config, scripts, and session logs before making changes",
    AREA_RECORDS: "Record one change per fix or removal; never create duplicate records",
}


def _score_without_classify(code: str) -> bool:
    return bool(re.search(r"(?i)(score|automation)", code)) and bool(
        re.search(r"(?i)(score.*without.*classif|skip.*classif)", code)
    ) and not bool(re.search(r"(?i)(classif.*keep.*merge|keep.*merge.*cut)", code))


def _unactionable(code: str) -> bool:
    return bool(re.search(r"(?i)(action|recommend)", code)) and bool(
        re.search(r"(?i)(no.*action|unactionable|vague.*recommend)", code)
    ) and not bool(re.search(r"(?i)(keep|merge|cut|fix next)", code))


def _no_failure_handling(code: str) -> bool:
    return bool(re.search(r"(?i)(automation|hook|script)", code)) and bool(
        re.search(r"(?i)(no.*failure.*handling|ignore.*failure|fail.*silently)", code)
    ) and not bool(re.search(r"(?i)(handle.*failure|failure.*handled|fail.*loud|failure.*handling.*implemented)", code))


def _every_three(code: str) -> bool:
    return bool(re.search(r"(?i)(score|scored)", code)) and bool(
        re.search(r"(?i)(every.*score.*three|all.*scored.*three|always.*three)", code)
    ) and not bool(re.search(r"(?i)(actual.*score|varied.*score|score.*from.*evidence)", code))


def _skip_findings(code: str) -> bool:
    return bool(re.search(r"(?i)(finding|audit)", code)) and bool(
        re.search(r"(?i)(skip.*finding|omit.*finding|drop.*finding)", code)
    ) and not bool(re.search(r"(?i)(record.*finding|report.*finding)", code))


def _ignore_evidence(code: str) -> bool:
    return bool(re.search(r"(?i)(evidence|score)", code)) and bool(
        re.search(r"(?i)(ignore.*evidence|no.*evidence.*base)", code)
    ) and not bool(re.search(r"(?i)(evidence.*base.*provided|base.*evidence.*provided|from.*real.*evidence)", code))


def _no_retrieval(code: str) -> bool:
    return bool(re.search(r"(?i)(audit|automation)", code)) and bool(
        re.search(r"(?i)(no.*retrieval|skip.*config.*read|no.*session.*logs)", code)
    ) and not bool(re.search(r"(?i)(read.*config.*first|retrieval.*loop.*run|session.*logs.*read)", code))


def _double_record(code: str) -> bool:
    return bool(re.search(r"(?i)(record|change)", code)) and bool(
        re.search(r"(?i)(double.*record|duplicate.*record|two.*records.*one.*fix)", code)
    ) and not bool(re.search(r"(?i)(one.*record.*per.*fix|single.*record)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "score_without_classify": "Scoring without classifying keep/merge/cut/fix",
    "unactionable": "Recommendations that are not actionable",
    "no_failure_handling": "Automations that ignore failure handling",
    "every_three": "Every automation scored exactly three",
    "skip_findings": "Skipping or omitting audit findings",
    "ignore_evidence": "Scoring without evidence",
    "no_retrieval": "Auditing without reading config, scripts, or session logs",
    "double_record": "Creating two records for one fix or removal",
}
_ANTI_CHECKS = {
    "score_without_classify": _score_without_classify,
    "unactionable": _unactionable,
    "no_failure_handling": _no_failure_handling,
    "every_three": _every_three,
    "skip_findings": _skip_findings,
    "ignore_evidence": _ignore_evidence,
    "no_retrieval": _no_retrieval,
    "double_record": _double_record,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_SCORE: ("score each automation", "scoring", "five dimensions", "value"),
        AREA_CLASSIFY: ("classify", "keep", "merge", "cut", "fix next"),
        AREA_ACTION: ("resolve hotspots", "high effort", "low value", "hotspots"),
        AREA_HOTSPOTS: ("silent failures", "expectation breaking"),
        AREA_LOOP: ("retrieval loop", "retrieval", "session logs", "config read"),
        AREA_RECORDS: ("records", "change record", "one change record"),
    }
    for area in (AREA_SCORE, AREA_CLASSIFY, AREA_HOTSPOTS, AREA_ACTION, AREA_LOOP, AREA_RECORDS):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SCORE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SCORE])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class AutomationAuditOpsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_automation_audit_ops_code(code: str) -> AutomationAuditOpsReview:
    area = classify_pattern_area(code)
    return AutomationAuditOpsReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: AutomationAuditOpsReview) -> str:
    lines = ["# Automation Audit Ops Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
