"""Agent Introspection Debugging patterns core (S473).

Deterministic, stdlib-only model of ECC's `agent-introspection-debugging`
skill: a structured self-debugging workflow for AI agent failures using
capture, diagnosis, contained recovery, and introspection reports. The
adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> debug phase;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (blind retry, no failure capture, no root-cause
  pattern match, speculative recovery, no introspection report);
* ``AgentIntrospectionDebuggingReview`` /
  ``review_agent_introspection_debugging_code(code)`` -> a deterministic
  review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_CAPTURE", "AREA_DIAGNOSIS", "AREA_RECOVERY", "AREA_REPORT",
    "AREA_HEURISTICS", "AREA_OUTPUT", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "AgentIntrospectionDebuggingReview", "review_agent_introspection_debugging_code",
    "format_review",
]

AREA_CAPTURE = "failure_capture"
AREA_DIAGNOSIS = "root_cause_diagnosis"
AREA_RECOVERY = "contained_recovery"
AREA_REPORT = "introspection_report"
AREA_HEURISTICS = "recovery_heuristics"
AREA_OUTPUT = "output_standard"

PATTERN_AREAS: Dict[str, str] = {
    AREA_CAPTURE: "Capture failure state, error, last tool call, and context",
    AREA_DIAGNOSIS: "Match failure to a known pattern before changing anything",
    AREA_RECOVERY: "Smallest safe action that changes the diagnosis surface",
    AREA_REPORT: "Structured human-readable debug report for the next agent/human",
    AREA_HEURISTICS: "Ordered recovery interventions (restate, verify, shrink, check)",
    AREA_OUTPUT: "Output standard: pattern, hypothesis, action, evidence",
}

IDIOMS: Dict[str, str] = {
    AREA_CAPTURE: "Capture error, last tool call, goal, and context before retrying",
    AREA_DIAGNOSIS: "Match to a known failure pattern table before changing code",
    AREA_RECOVERY: "Take the smallest reversible action that validates the diagnosis",
    AREA_REPORT: "End with an introspection report making recovery legible",
    AREA_HEURISTICS: "Restate objective, verify state, shrink scope, one check, then retry",
    AREA_OUTPUT: "Always report pattern, hypothesis, action, and evidence",
}


def _blind_retry(code: str) -> bool:
    return bool(re.search(r"(?i)(retry|retry.*same|retry.*again)", code)) and bool(
        re.search(r"(?i)(retry|again|repeat)", code)
    ) and not bool(re.search(r"(?i)(diagnos|hypothes|capture|evidence|pattern)", code))


def _no_failure_capture(code: str) -> bool:
    return bool(re.search(r"(?i)(failure|error|debug|diagnos)", code)) and bool(
        re.search(r"(?i)(fix|retry|recover|repair)", code)
    ) and not bool(re.search(r"(?i)(capture|record|template|stack.?trace)", code))


def _no_pattern_match(code: str) -> bool:
    return bool(re.search(r"(?i)(diagnos|root.?cause|failure|pattern)", code)) and bool(
        re.search(r"(?i)(fix|repair|change)", code)
    ) and not bool(re.search(r"(?i)(pattern|match|table|known.?cause)", code))


def _speculative_recovery(code: str) -> bool:
    return bool(re.search(r"(?i)(recover|reset.?state|update.?config|heal)", code)) and bool(
        re.search(r"(?i)(auto|unsupported|claim|assume)", code)
    ) and not bool(re.search(r"(?i)(verified|real.?tool|actually|through.*tool)", code))


def _no_introspection_report(code: str) -> bool:
    return bool(re.search(r"(?i)(fixed|recovered|done|resolved)", code)) and bool(
        re.search(r"(?i)(agent|debug|failure)", code)
    ) and not bool(re.search(r"(?i)(report|root.?cause|hypothes|evidence|prevent)", code))


def _no_evidence_standard(code: str) -> bool:
    return bool(re.search(r"(?i)(report|output|result|evidence)", code)) and bool(
        re.search(r"(?i)(agent|debug|debugging)", code)
    ) and not bool(re.search(r"(?i)(pattern|hypothes|evidence|action|result)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "blind_retry": "Retrying the same action with different wording",
    "no_failure_capture": "No failure capture before attempting recovery",
    "no_pattern_match": "Fixing without matching to a known failure pattern",
    "speculative_recovery": "Claiming unsupported auto-healing actions",
    "no_introspection_report": "Claiming fixed without an introspection report",
    "no_evidence_standard": "Report lacks pattern/hypothesis/action/evidence",
}
_ANTI_CHECKS = {
    "blind_retry": _blind_retry,
    "no_failure_capture": _no_failure_capture,
    "no_pattern_match": _no_pattern_match,
    "speculative_recovery": _speculative_recovery,
    "no_introspection_report": _no_introspection_report,
    "no_evidence_standard": _no_evidence_standard,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_CAPTURE: ("failure capture", "capture failure", "record failure", "error capture"),
        AREA_DIAGNOSIS: ("root cause", "diagnosis", "pattern match", "diagnose"),
        AREA_RECOVERY: ("contained recovery", "recovery action", "recovery contract"),
        AREA_REPORT: ("introspection report", "debug report", "report"),
        AREA_HEURISTICS: ("heuristic", "recovery heuristics", "intervention"),
        AREA_OUTPUT: ("output standard", "evidence", "output contract"),
    }
    for area in (AREA_CAPTURE, AREA_DIAGNOSIS, AREA_RECOVERY, AREA_REPORT, AREA_HEURISTICS, AREA_OUTPUT):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_CAPTURE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_CAPTURE])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class AgentIntrospectionDebuggingReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_agent_introspection_debugging_code(code: str) -> AgentIntrospectionDebuggingReview:
    area = classify_pattern_area(code)
    return AgentIntrospectionDebuggingReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: AgentIntrospectionDebuggingReview) -> str:
    lines = ["# Agent Introspection Debugging Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
