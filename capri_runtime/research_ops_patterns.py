"""Research Ops patterns core (S732).

Deterministic, stdlib-only model of ECC's `research-ops` skill: Evidence-first current-state research workflow with lane classification, lightest-evidence paths, labeled reporting, and monitoring decisions The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (stale_memory_answer, mixed_labels, ignored_context, heavy_lane_default, undated_claims, one_off_forever);
* ``ResearchOpsReview`` / ``review_research_ops_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_EVIDENCE", "AREA_LANE", "AREA_PATH", "AREA_REPORT", "AREA_VERIFY", "AREA_MONITOR",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ResearchOpsReview", "review_research_ops_code", "format_review",
]

AREA_EVIDENCE = "evidence_handling"
AREA_LANE = "lane_classification"
AREA_PATH = "evidence_path"
AREA_REPORT = "reporting_boundaries"
AREA_VERIFY = "verification_labels"
AREA_MONITOR = "monitoring_decision"

PATTERN_AREAS: Dict[str, str] = {
    AREA_EVIDENCE: 'Evidence handling: normalize supplied material into facts, needs-verification, and open questions',
    AREA_LANE: 'Lane classification: pick the right research lane before searching',
    AREA_PATH: 'Evidence path: take the lightest useful evidence path first and escalate when needed',
    AREA_REPORT: 'Reporting boundaries: label sourced facts, user context, inference, and recommendation',
    AREA_VERIFY: 'Verification labels: freshness-sensitive answers carry dates and labeled evidence',
    AREA_MONITOR: 'Monitoring decision: recommend a monitor for recurring research questions',
}

IDIOMS: Dict[str, str] = {
    AREA_EVIDENCE: 'Normalize supplied material into facts needs-verification and open questions',
    AREA_LANE: 'Classify the ask into the right research lane before searching',
    AREA_PATH: 'Take the lightest useful evidence path and escalate only when synthesis matters',
    AREA_REPORT: 'Label sourced facts user context inference and recommendation separately',
    AREA_VERIFY: 'Include dates on freshness-sensitive claims and label the evidence type',
    AREA_MONITOR: 'Recommend a monitor when the same research question will recur',
}

ANTI_PATTERNS: Dict[str, str] = {
    'stale_memory_answer': 'Answering current questions from stale memory',
    'mixed_labels': 'Inference mixed into sourced facts',
    'ignored_context': 'User-provided evidence ignored',
    'heavy_lane_default': 'Heavy research lane for a local answer',
    'undated_claims': 'Freshness-sensitive claims without dates',
    'one_off_forever': 'Recurring question answered as one-off',
}

def _check_stale_memory_answer(code: str) -> bool:
    if not re.search(r"current\ questions\ answered\ from\ stale\ memory\ instead\ of\ fresh\ search", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcurrent\ questions\ answered\ from\ fresh\ search\b", code, re.IGNORECASE)

def _check_mixed_labels(code: str) -> bool:
    if not re.search(r"inference\ mixed\ into\ sourced\ facts\ without\ labeling", code, re.IGNORECASE):
        return False
    return not re.search(r"\binference\ labeled\ separately\ from\ sourced\ facts\b", code, re.IGNORECASE)

def _check_ignored_context(code: str) -> bool:
    if not re.search(r"user\ provided\ evidence\ ignored\ during\ the\ research\ pass", code, re.IGNORECASE):
        return False
    return not re.search(r"\buser\ provided\ evidence\ normalized\ and\ factored\ in\b", code, re.IGNORECASE)

def _check_heavy_lane_default(code: str) -> bool:
    if not re.search(r"heavy\ research\ lane\ used\ for\ a\ question\ local\ context\ can\ answer", code, re.IGNORECASE):
        return False
    return not re.search(r"\blight\ evidence\ path\ used\ for\ a\ question\ local\ context\ can\ answer\b", code, re.IGNORECASE)

def _check_undated_claims(code: str) -> bool:
    if not re.search(r"freshness\ sensitive\ claims\ given\ without\ dates", code, re.IGNORECASE):
        return False
    return not re.search(r"\bfreshness\ sensitive\ claims\ given\ with\ dates\b", code, re.IGNORECASE)

def _check_one_off_forever(code: str) -> bool:
    if not re.search(r"recurring\ research\ question\ answered\ as\ a\ one\ off\ without\ monitor", code, re.IGNORECASE):
        return False
    return not re.search(r"\brecurring\ research\ question\ answered\ with\ a\ monitor\ recommendation\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'stale_memory_answer': _check_stale_memory_answer,
    'mixed_labels': _check_mixed_labels,
    'ignored_context': _check_ignored_context,
    'heavy_lane_default': _check_heavy_lane_default,
    'undated_claims': _check_undated_claims,
    'one_off_forever': _check_one_off_forever
}

_CLASSIFY_SIGNALS = {
    AREA_EVIDENCE: ['evidence handling', 'supplied evidence', 'already evidenced'],
    AREA_LANE: ['lane classification', 'question lane', 'research lane'],
    AREA_PATH: ['evidence path', 'lightest path', 'escalation path'],
    AREA_REPORT: ['reporting boundaries', 'evidence boundaries', 'labeled claims'],
    AREA_VERIFY: ['verification labels', 'freshness dates', 'evidence labels'],
    AREA_MONITOR: ['monitoring decision', 'monitor candidate', 'recurring monitoring'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_EVIDENCE, AREA_LANE, AREA_PATH, AREA_REPORT, AREA_VERIFY, AREA_MONITOR):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_EVIDENCE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_EVIDENCE])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class ResearchOpsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_research_ops_code(code: str) -> ResearchOpsReview:
    area = classify_pattern_area(code)
    return ResearchOpsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: ResearchOpsReview) -> str:
    lines = ["# Research Ops Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
