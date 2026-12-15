"""Context Budget patterns core (S670).

Deterministic, stdlib-only model of ECC's `context-budget` skill: measuring Claude Code context overhead by routing live requests to the native meter and auditing static configuration on opt-in The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (scan_on_live_request, estimate_as_exact, audit_without_optin, body_in_baseline, unbounded_file_read, claim_realized_savings);
* ``ContextBudgetReview`` / ``review_context_budget_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_LIVE", "AREA_ROUTE", "AREA_AUDIT", "AREA_CLASSES", "AREA_ASSUMPTIONS", "AREA_NATIVE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ContextBudgetReview", "review_context_budget_code", "format_review",
"context_budget_patterns_live_meter_decision", "context_budget_patterns_harness_routing_decision", "context_budget_patterns_static_audit_decision", "context_budget_patterns_component_classes_decision", "context_budget_patterns_assumptions_decision", "context_budget_patterns_native_command_decision", "context_budget_patterns_anti_scan_on_live_request_decision", "context_budget_patterns_anti_estimate_as_exact_decision", "context_budget_patterns_anti_audit_without_optin_decision", "context_budget_patterns_anti_body_in_baseline_decision", "context_budget_patterns_anti_unbounded_file_read_decision", "context_budget_patterns_anti_claim_realized_savings_decision", ]

AREA_LIVE = "live_meter"
AREA_ROUTE = "harness_routing"
AREA_AUDIT = "static_audit"
AREA_CLASSES = "component_classes"
AREA_ASSUMPTIONS = "assumptions"
AREA_NATIVE = "native_command"

PATTERN_AREAS: Dict[str, str] = {
    AREA_LIVE: 'Live meter: answer a live context request from the native meter',
    AREA_ROUTE: 'Harness routing: route the request by the active harness',
    AREA_AUDIT: 'Static audit: perform the static audit only on explicit opt-in',
    AREA_CLASSES: 'Component classes: report eager overhead by component class',
    AREA_ASSUMPTIONS: 'Assumptions: report assumptions and unavailable measurements',
    AREA_NATIVE: 'Native command: direct the user to the native live-context command',
}

IDIOMS: Dict[str, str] = {
    AREA_LIVE: 'Answer live requests from the native meter, not a scan',
    AREA_ROUTE: 'Route the request by the active harness',
    AREA_AUDIT: 'Run the static audit only on explicit opt-in',
    AREA_CLASSES: 'Report eager overhead by component class',
    AREA_ASSUMPTIONS: 'Report assumptions and unavailable measurements',
    AREA_NATIVE: 'Direct users to the native live-context command',
}

ANTI_PATTERNS: Dict[str, str] = {
    'scan_on_live_request': 'Scan files on a live context request',
    'estimate_as_exact': 'Present a static estimate as exact live usage',
    'audit_without_optin': 'Run the static installation audit without explicit opt-in',
    'body_in_baseline': 'Add full skill and rule bodies to the session baseline',
    'unbounded_file_read': 'Run a selected-record diagnostic on an unbounded growing file',
    'claim_realized_savings': 'Claim estimated savings as realized context savings',
}

def _check_scan_on_live_request(code: str) -> bool:
    if not re.search(r"files\ scanned\ on\ a\ live\ context\ request", code, re.IGNORECASE):
        return False
    return not re.search(r"\blive\ context\ answered\ from\ the\ native\ meter\ only\b", code, re.IGNORECASE)

def _check_estimate_as_exact(code: str) -> bool:
    if not re.search(r"a\ static\ estimate\ presented\ as\ exact\ live\ usage", code, re.IGNORECASE):
        return False
    return not re.search(r"\bestimates\ labeled\ as\ estimates,\ not\ live\ usage\b", code, re.IGNORECASE)

def _check_audit_without_optin(code: str) -> bool:
    if not re.search(r"the\ static\ installation\ audit\ run\ without\ explicit\ opt\-in", code, re.IGNORECASE):
        return False
    return not re.search(r"\bstatic\ audit\ run\ only\ on\ explicit\ opt\-in\b", code, re.IGNORECASE)

def _check_body_in_baseline(code: str) -> bool:
    if not re.search(r"full\ skill\ and\ rule\ bodies\ added\ to\ the\ session\ baseline", code, re.IGNORECASE):
        return False
    return not re.search(r"\bbodies\ reported\ separately\ from\ eager\ overhead\b", code, re.IGNORECASE)

def _check_unbounded_file_read(code: str) -> bool:
    if not re.search(r"a\ selected\ record\ diagnostic\ run\ on\ an\ unbounded\ growing\ file", code, re.IGNORECASE):
        return False
    return not re.search(r"\bdiagnostics\ run\ only\ on\ explicitly\ selected\ stable\ files\b", code, re.IGNORECASE)

def _check_claim_realized_savings(code: str) -> bool:
    if not re.search(r"estimated\ savings\ claimed\ as\ realized\ context\ savings", code, re.IGNORECASE):
        return False
    return not re.search(r"\bestimates\ directed\ back\ to\ the\ native\ live\-context\ command\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'scan_on_live_request': _check_scan_on_live_request,
    'estimate_as_exact': _check_estimate_as_exact,
    'audit_without_optin': _check_audit_without_optin,
    'body_in_baseline': _check_body_in_baseline,
    'unbounded_file_read': _check_unbounded_file_read,
    'claim_realized_savings': _check_claim_realized_savings
}

_CLASSIFY_SIGNALS = {
    AREA_LIVE: ['native meter', 'from the native meter'],
    AREA_ROUTE: ['active harness', 'by the active'],
    AREA_AUDIT: ['explicit opt-in', 'only on explicit'],
    AREA_CLASSES: ['component class', 'eager overhead'],
    AREA_ASSUMPTIONS: ['unavailable measurements', 'assumptions and'],
    AREA_NATIVE: ['native live-context', 'native-context command'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_LIVE, AREA_ROUTE, AREA_AUDIT, AREA_CLASSES, AREA_ASSUMPTIONS, AREA_NATIVE):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_LIVE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_LIVE])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def context_budget_patterns_live_meter_decision(ok: bool) -> dict:
    """Decide the live_meter decision.

    Grounded in the context_budget_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"live_meter": bool, "reason": str}``.
    """
    if ok:
        return {"live_meter": True, "reason": "Answer live requests from the native meter, not a scan"}
    return {"live_meter": False, "reason": "the live_meter idiom is not satisfied"}
def context_budget_patterns_harness_routing_decision(ok: bool) -> dict:
    """Decide the harness_routing decision.

    Grounded in the context_budget_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"harness_routing": bool, "reason": str}``.
    """
    if ok:
        return {"harness_routing": True, "reason": "Route the request by the active harness"}
    return {"harness_routing": False, "reason": "the harness_routing idiom is not satisfied"}
def context_budget_patterns_static_audit_decision(ok: bool) -> dict:
    """Decide the static_audit decision.

    Grounded in the context_budget_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"static_audit": bool, "reason": str}``.
    """
    if ok:
        return {"static_audit": True, "reason": "Run the static audit only on explicit opt-in"}
    return {"static_audit": False, "reason": "the static_audit idiom is not satisfied"}
def context_budget_patterns_component_classes_decision(ok: bool) -> dict:
    """Decide the component_classes decision.

    Grounded in the context_budget_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"component_classes": bool, "reason": str}``.
    """
    if ok:
        return {"component_classes": True, "reason": "Report eager overhead by component class"}
    return {"component_classes": False, "reason": "the component_classes idiom is not satisfied"}
def context_budget_patterns_assumptions_decision(ok: bool) -> dict:
    """Decide the assumptions decision.

    Grounded in the context_budget_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"assumptions": bool, "reason": str}``.
    """
    if ok:
        return {"assumptions": True, "reason": "Report assumptions and unavailable measurements"}
    return {"assumptions": False, "reason": "the assumptions idiom is not satisfied"}
def context_budget_patterns_native_command_decision(ok: bool) -> dict:
    """Decide the native_command decision.

    Grounded in the context_budget_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"native_command": bool, "reason": str}``.
    """
    if ok:
        return {"native_command": True, "reason": "Direct users to the native live-context command"}
    return {"native_command": False, "reason": "the native_command idiom is not satisfied"}
def context_budget_patterns_anti_scan_on_live_request_decision(clean: bool) -> dict:
    """Decide the context_budget_patterns anti-scan_on_live_request decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Scan files on a live context request"}
    return {"clean": False, "reason": "anti-pattern present: Scan files on a live context request"}
def context_budget_patterns_anti_estimate_as_exact_decision(clean: bool) -> dict:
    """Decide the context_budget_patterns anti-estimate_as_exact decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Present a static estimate as exact live usage"}
    return {"clean": False, "reason": "anti-pattern present: Present a static estimate as exact live usage"}
def context_budget_patterns_anti_audit_without_optin_decision(clean: bool) -> dict:
    """Decide the context_budget_patterns anti-audit_without_optin decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Run the static installation audit without explicit opt-in"}
    return {"clean": False, "reason": "anti-pattern present: Run the static installation audit without explicit opt-in"}
def context_budget_patterns_anti_body_in_baseline_decision(clean: bool) -> dict:
    """Decide the context_budget_patterns anti-body_in_baseline decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Add full skill and rule bodies to the session baseline"}
    return {"clean": False, "reason": "anti-pattern present: Add full skill and rule bodies to the session baseline"}
def context_budget_patterns_anti_unbounded_file_read_decision(clean: bool) -> dict:
    """Decide the context_budget_patterns anti-unbounded_file_read decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Run a selected-record diagnostic on an unbounded growing file"}
    return {"clean": False, "reason": "anti-pattern present: Run a selected-record diagnostic on an unbounded growing file"}
def context_budget_patterns_anti_claim_realized_savings_decision(clean: bool) -> dict:
    """Decide the context_budget_patterns anti-claim_realized_savings decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Claim estimated savings as realized context savings"}
    return {"clean": False, "reason": "anti-pattern present: Claim estimated savings as realized context savings"}


@dataclass(frozen=True)
class ContextBudgetReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_context_budget_code(code: str) -> ContextBudgetReview:
    area = classify_pattern_area(code)
    return ContextBudgetReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: ContextBudgetReview) -> str:
    lines = ["# Context Budget Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
