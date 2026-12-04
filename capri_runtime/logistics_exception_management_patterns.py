"""Logistics Exception Management patterns core (S703).

Deterministic, stdlib-only model of ECC's `logistics-exception-management` skill: Freight exception handling for shipment delays, damages, losses, shortages, carrier disputes, escalation, claims, and eat-the-cost vs fight-the-claim frameworks The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (silent_delays, undocumented_damage, no_escalation, generic_carrier, weak_claims, no_cost_judgment);
* ``LogisticsExceptionManagementReview`` / ``review_logistics_exception_management_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_DELAYS", "AREA_DAMAGE", "AREA_ESCALATION", "AREA_CARRIER", "AREA_CLAIMS", "AREA_DECISION",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "LogisticsExceptionManagementReview", "review_logistics_exception_management_code", "format_review",
"logistics_exception_management_patterns_delay_handling_decision", "logistics_exception_management_patterns_damage_loss_decision", "logistics_exception_management_patterns_escalation_protocols_decision", "logistics_exception_management_patterns_carrier_behaviors_decision", "logistics_exception_management_patterns_claims_procedures_decision", "logistics_exception_management_patterns_cost_vs_claim_decision", "logistics_exception_management_patterns_anti_silent_delays_decision", "logistics_exception_management_patterns_anti_undocumented_damage_decision", "logistics_exception_management_patterns_anti_no_escalation_decision", "logistics_exception_management_patterns_anti_generic_carrier_decision", "logistics_exception_management_patterns_anti_weak_claims_decision", "logistics_exception_management_patterns_anti_no_cost_judgment_decision", ]

AREA_DELAYS = "delay_handling"
AREA_DAMAGE = "damage_loss"
AREA_ESCALATION = "escalation_protocols"
AREA_CARRIER = "carrier_behaviors"
AREA_CLAIMS = "claims_procedures"
AREA_DECISION = "cost_vs_claim"

PATTERN_AREAS: Dict[str, str] = {
    AREA_DELAYS: 'Delay handling: shipment delays, late deliveries, and transit time exceptions',
    AREA_DAMAGE: 'Damage and loss: cargo damage, shortages, and loss reporting',
    AREA_ESCALATION: 'Escalation protocols: severity-based escalation and owner assignment',
    AREA_CARRIER: 'Carrier behaviors: mode-specific carrier behaviors and dispute handling',
    AREA_CLAIMS: 'Claims procedures: claim filing, evidence, and settlement',
    AREA_DECISION: 'Cost vs claim: eat-the-cost vs fight-the-claim judgment frameworks',
}

IDIOMS: Dict[str, str] = {
    AREA_DELAYS: 'Track and escalate shipment delays by severity',
    AREA_DAMAGE: 'Report cargo damage and shortages promptly',
    AREA_ESCALATION: 'Escalate exceptions through severity-based protocols',
    AREA_CARRIER: 'Handle carrier disputes with mode-specific behaviors',
    AREA_CLAIMS: 'File claims with complete evidence and documentation',
    AREA_DECISION: 'Apply eat-the-cost vs fight-the-claim judgment',
}

ANTI_PATTERNS: Dict[str, str] = {
    'silent_delays': 'Silent shipment delays',
    'undocumented_damage': 'Undocumented cargo damage',
    'no_escalation': 'Missing escalation protocols',
    'generic_carrier': 'Generic carrier handling',
    'weak_claims': 'Weak claim filing',
    'no_cost_judgment': 'No cost-vs-claim judgment',
}

def _check_silent_delays(code: str) -> bool:
    if not re.search(r"shipment\ delays\ not\ reported\ or\ escalated", code, re.IGNORECASE):
        return False
    return not re.search(r"\bshipment\ delays\ reported\ and\ escalated\ promptly\b", code, re.IGNORECASE)

def _check_undocumented_damage(code: str) -> bool:
    if not re.search(r"cargo\ damage\ reported\ without\ evidence\ or\ documentation", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcargo\ damage\ documented\ with\ evidence\ and\ photos\b", code, re.IGNORECASE)

def _check_no_escalation(code: str) -> bool:
    if not re.search(r"exceptions\ handled\ without\ severity-based\ escalation", code, re.IGNORECASE):
        return False
    return not re.search(r"\bexceptions\ escalated\ through\ severity-based\ protocols\b", code, re.IGNORECASE)

def _check_generic_carrier(code: str) -> bool:
    if not re.search(r"carrier\ disputes\ handled\ with\ generic\ approaches\ ignoring\ mode", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcarrier\ disputes\ handled\ with\ mode-specific\ behaviors\b", code, re.IGNORECASE)

def _check_weak_claims(code: str) -> bool:
    if not re.search(r"claims\ filed\ without\ complete\ evidence\ or\ documentation", code, re.IGNORECASE):
        return False
    return not re.search(r"\bclaims\ filed\ with\ complete\ evidence\ and\ documentation\b", code, re.IGNORECASE)

def _check_no_cost_judgment(code: str) -> bool:
    if not re.search(r"cost\ decisions\ made\ without\ eat-the-cost\ vs\ fight-the-claim\ analysis", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcost\ decisions\ made\ with\ eat-the-cost\ vs\ fight-the-claim\ analysis\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'silent_delays': _check_silent_delays,
    'undocumented_damage': _check_undocumented_damage,
    'no_escalation': _check_no_escalation,
    'generic_carrier': _check_generic_carrier,
    'weak_claims': _check_weak_claims,
    'no_cost_judgment': _check_no_cost_judgment
}

_CLASSIFY_SIGNALS = {
    AREA_DELAYS: ['delay handling', 'shipment delays', 'late deliveries', 'transit time exceptions'],
    AREA_DAMAGE: ['damage and loss', 'cargo damage', 'shortages', 'loss reporting'],
    AREA_ESCALATION: ['escalation protocols', 'severity-based', 'owner assignment'],
    AREA_CARRIER: ['carrier behaviors', 'mode-specific', 'dispute handling'],
    AREA_CLAIMS: ['claims procedures', 'claim filing', 'evidence', 'settlement'],
    AREA_DECISION: ['cost vs claim', 'eat-the-cost', 'fight-the-claim', 'judgment frameworks'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_DELAYS, AREA_DAMAGE, AREA_ESCALATION, AREA_CARRIER, AREA_CLAIMS, AREA_DECISION):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_DELAYS


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_DELAYS])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def logistics_exception_management_patterns_delay_handling_decision(ok: bool) -> dict:
    """Decide the delay_handling decision.

    Grounded in the logistics_exception_management_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"delay_handling": bool, "reason": str}``.
    """
    if ok:
        return {"delay_handling": True, "reason": "Track and escalate shipment delays by severity"}
    return {"delay_handling": False, "reason": "the delay_handling idiom is not satisfied"}
def logistics_exception_management_patterns_damage_loss_decision(ok: bool) -> dict:
    """Decide the damage_loss decision.

    Grounded in the logistics_exception_management_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"damage_loss": bool, "reason": str}``.
    """
    if ok:
        return {"damage_loss": True, "reason": "Report cargo damage and shortages promptly"}
    return {"damage_loss": False, "reason": "the damage_loss idiom is not satisfied"}
def logistics_exception_management_patterns_escalation_protocols_decision(ok: bool) -> dict:
    """Decide the escalation_protocols decision.

    Grounded in the logistics_exception_management_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"escalation_protocols": bool, "reason": str}``.
    """
    if ok:
        return {"escalation_protocols": True, "reason": "Escalate exceptions through severity-based protocols"}
    return {"escalation_protocols": False, "reason": "the escalation_protocols idiom is not satisfied"}
def logistics_exception_management_patterns_carrier_behaviors_decision(ok: bool) -> dict:
    """Decide the carrier_behaviors decision.

    Grounded in the logistics_exception_management_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"carrier_behaviors": bool, "reason": str}``.
    """
    if ok:
        return {"carrier_behaviors": True, "reason": "Handle carrier disputes with mode-specific behaviors"}
    return {"carrier_behaviors": False, "reason": "the carrier_behaviors idiom is not satisfied"}
def logistics_exception_management_patterns_claims_procedures_decision(ok: bool) -> dict:
    """Decide the claims_procedures decision.

    Grounded in the logistics_exception_management_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"claims_procedures": bool, "reason": str}``.
    """
    if ok:
        return {"claims_procedures": True, "reason": "File claims with complete evidence and documentation"}
    return {"claims_procedures": False, "reason": "the claims_procedures idiom is not satisfied"}
def logistics_exception_management_patterns_cost_vs_claim_decision(ok: bool) -> dict:
    """Decide the cost_vs_claim decision.

    Grounded in the logistics_exception_management_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"cost_vs_claim": bool, "reason": str}``.
    """
    if ok:
        return {"cost_vs_claim": True, "reason": "Apply eat-the-cost vs fight-the-claim judgment"}
    return {"cost_vs_claim": False, "reason": "the cost_vs_claim idiom is not satisfied"}
def logistics_exception_management_patterns_anti_silent_delays_decision(clean: bool) -> dict:
    """Decide the logistics_exception_management_patterns anti-silent_delays decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Silent shipment delays"}
    return {"clean": False, "reason": "anti-pattern present: Silent shipment delays"}
def logistics_exception_management_patterns_anti_undocumented_damage_decision(clean: bool) -> dict:
    """Decide the logistics_exception_management_patterns anti-undocumented_damage decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Undocumented cargo damage"}
    return {"clean": False, "reason": "anti-pattern present: Undocumented cargo damage"}
def logistics_exception_management_patterns_anti_no_escalation_decision(clean: bool) -> dict:
    """Decide the logistics_exception_management_patterns anti-no_escalation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Missing escalation protocols"}
    return {"clean": False, "reason": "anti-pattern present: Missing escalation protocols"}
def logistics_exception_management_patterns_anti_generic_carrier_decision(clean: bool) -> dict:
    """Decide the logistics_exception_management_patterns anti-generic_carrier decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Generic carrier handling"}
    return {"clean": False, "reason": "anti-pattern present: Generic carrier handling"}
def logistics_exception_management_patterns_anti_weak_claims_decision(clean: bool) -> dict:
    """Decide the logistics_exception_management_patterns anti-weak_claims decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Weak claim filing"}
    return {"clean": False, "reason": "anti-pattern present: Weak claim filing"}
def logistics_exception_management_patterns_anti_no_cost_judgment_decision(clean: bool) -> dict:
    """Decide the logistics_exception_management_patterns anti-no_cost_judgment decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No cost-vs-claim judgment"}
    return {"clean": False, "reason": "anti-pattern present: No cost-vs-claim judgment"}


@dataclass(frozen=True)
class LogisticsExceptionManagementReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_logistics_exception_management_code(code: str) -> LogisticsExceptionManagementReview:
    area = classify_pattern_area(code)
    return LogisticsExceptionManagementReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: LogisticsExceptionManagementReview) -> str:
    lines = ["# Logistics Exception Management Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
