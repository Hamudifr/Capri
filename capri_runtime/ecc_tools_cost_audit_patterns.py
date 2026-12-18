"""ECC Tools Cost Audit patterns core (S526).

Deterministic, stdlib-only model of ECC's `ecc-tools-cost-audit`
skill: tracing webhook input through hook -> queue -> worker (or CLI
invocation) -> billed request, finding expensive tool calls, applying
fix priority, and giving the operator the cheapest accurate fix. The
adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> audit area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (blind invocation, skip tracing, cost-only fix,
  ignore duplicate, bypass queue, omit root cause, wrong priority,
  ignore degradation),
* ``EccToolsCostAuditReview`` / ``review_ecc_tools_cost_audit_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_TRACE", "AREA_INPUT", "AREA_WIDTH", "AREA_FIX", "AREA_DUP", "AREA_PRIORITY",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "EccToolsCostAuditReview", "review_ecc_tools_cost_audit_code", "format_review",
"ecc_tools_cost_audit_patterns_full_path_trace_decision", "ecc_tools_cost_audit_patterns_input_minimisation_decision", "ecc_tools_cost_audit_patterns_request_width_decision", "ecc_tools_cost_audit_patterns_fix_selection_decision", "ecc_tools_cost_audit_patterns_duplicate_handling_decision", "ecc_tools_cost_audit_patterns_fix_priority_decision", "ecc_tools_cost_audit_patterns_anti_blind_invocation_decision", "ecc_tools_cost_audit_patterns_anti_skip_tracing_decision", "ecc_tools_cost_audit_patterns_anti_cost_only_fix_decision", "ecc_tools_cost_audit_patterns_anti_ignore_duplicate_decision", "ecc_tools_cost_audit_patterns_anti_bypass_queue_decision", "ecc_tools_cost_audit_patterns_anti_omit_root_cause_decision", "ecc_tools_cost_audit_patterns_anti_wrong_priority_decision", "ecc_tools_cost_audit_patterns_anti_ignore_degradation_decision", ]

AREA_TRACE = "full_path_trace"
AREA_INPUT = "input_minimisation"
AREA_WIDTH = "request_width"
AREA_FIX = "fix_selection"
AREA_DUP = "duplicate_handling"
AREA_PRIORITY = "fix_priority"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TRACE: "Full path trace: webhook -> hook -> queue -> worker -> billed request",
    AREA_INPUT: "Input minimisation: drop keys and fields not needed by the request",
    AREA_WIDTH: "Request width: the rule is 'smallest request that achieves the outcome'",
    AREA_FIX: "Fix selection: cheapest fix that solves the cost root cause",
    AREA_DUP: "Duplicate handling: separate same-issued noise from genuinely new duplication",
    AREA_PRIORITY: "Fix priority: apply fix priority before listing fixes",
}

IDIOMS: Dict[str, str] = {
    AREA_TRACE: "Trace the webhook all the way to the billed request before any fix",
    AREA_INPUT: "Minimise the input before changing the request itself",
    AREA_WIDTH: "Choose the smallest request that achieves the outcome",
    AREA_FIX: "Present the cheapest accurate fix, not the most thorough one",
    AREA_DUP: "Distinguish same-issue noise from genuinely new duplicate work",
    AREA_PRIORITY: "Order fixes by priority and apply the priority order",
}


def _blind_invocation(code: str) -> bool:
    return bool(re.search(r"(?i)(hook|worker|tool)", code)) and bool(
        re.search(r"(?i)(invoke.*blind|call.*without.*trace|no.*trace.*first)", code)
    ) and not bool(re.search(r"(?i)(trace.*first|trace.*before.*fix)", code))


def _skip_tracing(code: str) -> bool:
    return bool(re.search(r"(?i)(cost|audit)", code)) and bool(
        re.search(r"(?i)(skip.*tracing|no.*tracing|trace.*not.*needed)", code)
    ) and not bool(re.search(r"(?i)(trace.*path|full.*trace)", code))


def _cost_only_fix(code: str) -> bool:
    return bool(re.search(r"(?i)(fix|solution)", code)) and bool(
        re.search(r"(?i)(cost.*only.*fix|cheapest.*regardless|fix.*cost.*root.*ignored)", code)
    ) and not bool(re.search(r"(?i)(cheapest.*accurate|root.*cause.*fix)", code))


def _ignore_duplicate(code: str) -> bool:
    return bool(re.search(r"(?i)(duplicate|noise)", code)) and bool(
        re.search(r"(?i)(ignore.*duplicate|skip.*duplicate|no.*duplicate.*check)", code)
    ) and not bool(re.search(r"(?i)(distinguish.*duplicate|separate.*noise)", code))


def _bypass_queue(code: str) -> bool:
    return bool(re.search(r"(?i)(queue|worker)", code)) and bool(
        re.search(r"(?i)(bypass.*queue|skip.*queue|direct.*invocation.*queue)", code)
    ) and not bool(re.search(r"(?i)(queue.*path.*used|scheduled.*through.*queue|routed.*through.*queue)", code))


def _omit_root_cause(code: str) -> bool:
    return bool(re.search(r"(?i)(root.?cause|fix)", code)) and bool(
        re.search(r"(?i)(omit.*root.*cause|ignore.*root.*cause|no.*root.*cause)", code)
    ) and not bool(re.search(r"(?i)(root.*cause.*addressed|root.*cause.*fixed)", code))


def _wrong_priority(code: str) -> bool:
    return bool(re.search(r"(?i)(priority|fix)", code)) and bool(
        re.search(r"(?i)(wrong.*priority|ignore.*priority|priority.*misordered)", code)
    ) and not bool(re.search(r"(?i)(apply.*priority|priority.*order)", code))


def _ignore_degradation(code: str) -> bool:
    return bool(re.search(r"(?i)(degradation|degrade)", code)) and bool(
        re.search(r"(?i)(ignore.*degradation|no.*degradation.*note|accept.*degradation)", code)
    ) and not bool(re.search(r"(?i)(note.*degradation|degradation.*acknowledged)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "blind_invocation": "Invoking hooks or workers without tracing first",
    "skip_tracing": "Fixing costs without tracing webhook to billed request",
    "cost_only_fix": "Choosing a fix for cost alone without solving the root cause",
    "ignore_duplicate": "Ignoring duplicate handling and same-issue noise",
    "bypass_queue": "Bypassing the queue path for direct invocation",
    "omit_root_cause": "Omitting the root cause from the fix plan",
    "wrong_priority": "Applying fixes in the wrong priority order",
    "ignore_degradation": "Ignoring or accepting degradation without noting it",
}
_ANTI_CHECKS = {
    "blind_invocation": _blind_invocation,
    "skip_tracing": _skip_tracing,
    "cost_only_fix": _cost_only_fix,
    "ignore_duplicate": _ignore_duplicate,
    "bypass_queue": _bypass_queue,
    "omit_root_cause": _omit_root_cause,
    "wrong_priority": _wrong_priority,
    "ignore_degradation": _ignore_degradation,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_TRACE: ("full path trace", "tracing", "webhook", "queue", "billed request"),
        AREA_INPUT: ("input minimisation", "minimise input", "drop keys"),
        AREA_WIDTH: ("request width", "smallest request", "smallest"),
        AREA_FIX: ("fix selection", "cheapest accurate fix"),
        AREA_DUP: ("duplicate handling", "duplicate", "noise"),
        AREA_PRIORITY: ("fix priority", "priority", "apply priority"),
    }
    for area in (AREA_TRACE, AREA_INPUT, AREA_WIDTH, AREA_DUP, AREA_PRIORITY, AREA_FIX):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_TRACE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_TRACE])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def ecc_tools_cost_audit_patterns_full_path_trace_decision(ok: bool) -> dict:
    """Decide the full_path_trace decision.

    Grounded in the ecc_tools_cost_audit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"full_path_trace": bool, "reason": str}``.
    """
    if ok:
        return {"full_path_trace": True, "reason": "Trace the webhook all the way to the billed request before any fix"}
    return {"full_path_trace": False, "reason": "the full_path_trace idiom is not satisfied"}
def ecc_tools_cost_audit_patterns_input_minimisation_decision(ok: bool) -> dict:
    """Decide the input_minimisation decision.

    Grounded in the ecc_tools_cost_audit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"input_minimisation": bool, "reason": str}``.
    """
    if ok:
        return {"input_minimisation": True, "reason": "Minimise the input before changing the request itself"}
    return {"input_minimisation": False, "reason": "the input_minimisation idiom is not satisfied"}
def ecc_tools_cost_audit_patterns_request_width_decision(ok: bool) -> dict:
    """Decide the request_width decision.

    Grounded in the ecc_tools_cost_audit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"request_width": bool, "reason": str}``.
    """
    if ok:
        return {"request_width": True, "reason": "Choose the smallest request that achieves the outcome"}
    return {"request_width": False, "reason": "the request_width idiom is not satisfied"}
def ecc_tools_cost_audit_patterns_fix_selection_decision(ok: bool) -> dict:
    """Decide the fix_selection decision.

    Grounded in the ecc_tools_cost_audit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"fix_selection": bool, "reason": str}``.
    """
    if ok:
        return {"fix_selection": True, "reason": "Present the cheapest accurate fix, not the most thorough one"}
    return {"fix_selection": False, "reason": "the fix_selection idiom is not satisfied"}
def ecc_tools_cost_audit_patterns_duplicate_handling_decision(ok: bool) -> dict:
    """Decide the duplicate_handling decision.

    Grounded in the ecc_tools_cost_audit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"duplicate_handling": bool, "reason": str}``.
    """
    if ok:
        return {"duplicate_handling": True, "reason": "Distinguish same-issue noise from genuinely new duplicate work"}
    return {"duplicate_handling": False, "reason": "the duplicate_handling idiom is not satisfied"}
def ecc_tools_cost_audit_patterns_fix_priority_decision(ok: bool) -> dict:
    """Decide the fix_priority decision.

    Grounded in the ecc_tools_cost_audit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"fix_priority": bool, "reason": str}``.
    """
    if ok:
        return {"fix_priority": True, "reason": "Order fixes by priority and apply the priority order"}
    return {"fix_priority": False, "reason": "the fix_priority idiom is not satisfied"}
def ecc_tools_cost_audit_patterns_anti_blind_invocation_decision(clean: bool) -> dict:
    """Decide the ecc_tools_cost_audit_patterns anti-blind_invocation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Invoking hooks or workers without tracing first"}
    return {"clean": False, "reason": "anti-pattern present: Invoking hooks or workers without tracing first"}
def ecc_tools_cost_audit_patterns_anti_skip_tracing_decision(clean: bool) -> dict:
    """Decide the ecc_tools_cost_audit_patterns anti-skip_tracing decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Fixing costs without tracing webhook to billed request"}
    return {"clean": False, "reason": "anti-pattern present: Fixing costs without tracing webhook to billed request"}
def ecc_tools_cost_audit_patterns_anti_cost_only_fix_decision(clean: bool) -> dict:
    """Decide the ecc_tools_cost_audit_patterns anti-cost_only_fix decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Choosing a fix for cost alone without solving the root cause"}
    return {"clean": False, "reason": "anti-pattern present: Choosing a fix for cost alone without solving the root cause"}
def ecc_tools_cost_audit_patterns_anti_ignore_duplicate_decision(clean: bool) -> dict:
    """Decide the ecc_tools_cost_audit_patterns anti-ignore_duplicate decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Ignoring duplicate handling and same-issue noise"}
    return {"clean": False, "reason": "anti-pattern present: Ignoring duplicate handling and same-issue noise"}
def ecc_tools_cost_audit_patterns_anti_bypass_queue_decision(clean: bool) -> dict:
    """Decide the ecc_tools_cost_audit_patterns anti-bypass_queue decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Bypassing the queue path for direct invocation"}
    return {"clean": False, "reason": "anti-pattern present: Bypassing the queue path for direct invocation"}
def ecc_tools_cost_audit_patterns_anti_omit_root_cause_decision(clean: bool) -> dict:
    """Decide the ecc_tools_cost_audit_patterns anti-omit_root_cause decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Omitting the root cause from the fix plan"}
    return {"clean": False, "reason": "anti-pattern present: Omitting the root cause from the fix plan"}
def ecc_tools_cost_audit_patterns_anti_wrong_priority_decision(clean: bool) -> dict:
    """Decide the ecc_tools_cost_audit_patterns anti-wrong_priority decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Applying fixes in the wrong priority order"}
    return {"clean": False, "reason": "anti-pattern present: Applying fixes in the wrong priority order"}
def ecc_tools_cost_audit_patterns_anti_ignore_degradation_decision(clean: bool) -> dict:
    """Decide the ecc_tools_cost_audit_patterns anti-ignore_degradation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Ignoring or accepting degradation without noting it"}
    return {"clean": False, "reason": "anti-pattern present: Ignoring or accepting degradation without noting it"}


@dataclass(frozen=True)
class EccToolsCostAuditReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_ecc_tools_cost_audit_code(code: str) -> EccToolsCostAuditReview:
    area = classify_pattern_area(code)
    return EccToolsCostAuditReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: EccToolsCostAuditReview) -> str:
    lines = ["# ECC Tools Cost Audit Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
