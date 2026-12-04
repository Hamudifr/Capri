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
"agent_introspection_debugging_patterns_failure_capture_decision", "agent_introspection_debugging_patterns_root_cause_diagnosis_decision", "agent_introspection_debugging_patterns_contained_recovery_decision", "agent_introspection_debugging_patterns_introspection_report_decision", "agent_introspection_debugging_patterns_recovery_heuristics_decision", "agent_introspection_debugging_patterns_output_standard_decision", "agent_introspection_debugging_patterns_anti_blind_retry_decision", "agent_introspection_debugging_patterns_anti_no_failure_capture_decision", "agent_introspection_debugging_patterns_anti_no_pattern_match_decision", "agent_introspection_debugging_patterns_anti_speculative_recovery_decision", "agent_introspection_debugging_patterns_anti_no_introspection_report_decision", "agent_introspection_debugging_patterns_anti_no_evidence_standard_decision", ]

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


def agent_introspection_debugging_patterns_failure_capture_decision(ok: bool) -> dict:
    """Decide the failure_capture decision.

    Grounded in the agent_introspection_debugging_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"failure_capture": bool, "reason": str}``.
    """
    if ok:
        return {"failure_capture": True, "reason": "Capture error, last tool call, goal, and context before retrying"}
    return {"failure_capture": False, "reason": "the failure_capture idiom is not satisfied"}
def agent_introspection_debugging_patterns_root_cause_diagnosis_decision(ok: bool) -> dict:
    """Decide the root_cause_diagnosis decision.

    Grounded in the agent_introspection_debugging_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"root_cause_diagnosis": bool, "reason": str}``.
    """
    if ok:
        return {"root_cause_diagnosis": True, "reason": "Match to a known failure pattern table before changing code"}
    return {"root_cause_diagnosis": False, "reason": "the root_cause_diagnosis idiom is not satisfied"}
def agent_introspection_debugging_patterns_contained_recovery_decision(ok: bool) -> dict:
    """Decide the contained_recovery decision.

    Grounded in the agent_introspection_debugging_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"contained_recovery": bool, "reason": str}``.
    """
    if ok:
        return {"contained_recovery": True, "reason": "Take the smallest reversible action that validates the diagnosis"}
    return {"contained_recovery": False, "reason": "the contained_recovery idiom is not satisfied"}
def agent_introspection_debugging_patterns_introspection_report_decision(ok: bool) -> dict:
    """Decide the introspection_report decision.

    Grounded in the agent_introspection_debugging_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"introspection_report": bool, "reason": str}``.
    """
    if ok:
        return {"introspection_report": True, "reason": "End with an introspection report making recovery legible"}
    return {"introspection_report": False, "reason": "the introspection_report idiom is not satisfied"}
def agent_introspection_debugging_patterns_recovery_heuristics_decision(ok: bool) -> dict:
    """Decide the recovery_heuristics decision.

    Grounded in the agent_introspection_debugging_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"recovery_heuristics": bool, "reason": str}``.
    """
    if ok:
        return {"recovery_heuristics": True, "reason": "Restate objective, verify state, shrink scope, one check, then retry"}
    return {"recovery_heuristics": False, "reason": "the recovery_heuristics idiom is not satisfied"}
def agent_introspection_debugging_patterns_output_standard_decision(ok: bool) -> dict:
    """Decide the output_standard decision.

    Grounded in the agent_introspection_debugging_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"output_standard": bool, "reason": str}``.
    """
    if ok:
        return {"output_standard": True, "reason": "Always report pattern, hypothesis, action, and evidence"}
    return {"output_standard": False, "reason": "the output_standard idiom is not satisfied"}
def agent_introspection_debugging_patterns_anti_blind_retry_decision(clean: bool) -> dict:
    """Decide the agent_introspection_debugging_patterns anti-blind_retry decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Retrying the same action with different wording"}
    return {"clean": False, "reason": "anti-pattern present: Retrying the same action with different wording"}
def agent_introspection_debugging_patterns_anti_no_failure_capture_decision(clean: bool) -> dict:
    """Decide the agent_introspection_debugging_patterns anti-no_failure_capture decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No failure capture before attempting recovery"}
    return {"clean": False, "reason": "anti-pattern present: No failure capture before attempting recovery"}
def agent_introspection_debugging_patterns_anti_no_pattern_match_decision(clean: bool) -> dict:
    """Decide the agent_introspection_debugging_patterns anti-no_pattern_match decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Fixing without matching to a known failure pattern"}
    return {"clean": False, "reason": "anti-pattern present: Fixing without matching to a known failure pattern"}
def agent_introspection_debugging_patterns_anti_speculative_recovery_decision(clean: bool) -> dict:
    """Decide the agent_introspection_debugging_patterns anti-speculative_recovery decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Claiming unsupported auto-healing actions"}
    return {"clean": False, "reason": "anti-pattern present: Claiming unsupported auto-healing actions"}
def agent_introspection_debugging_patterns_anti_no_introspection_report_decision(clean: bool) -> dict:
    """Decide the agent_introspection_debugging_patterns anti-no_introspection_report decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Claiming fixed without an introspection report"}
    return {"clean": False, "reason": "anti-pattern present: Claiming fixed without an introspection report"}
def agent_introspection_debugging_patterns_anti_no_evidence_standard_decision(clean: bool) -> dict:
    """Decide the agent_introspection_debugging_patterns anti-no_evidence_standard decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Report lacks pattern/hypothesis/action/evidence"}
    return {"clean": False, "reason": "anti-pattern present: Report lacks pattern/hypothesis/action/evidence"}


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
