"""Carrier Relationship Management patterns core (S571).

Deterministic, stdlib-only model of ECC's
`carrier-relationship-management` skill: selecting, qualifying,
negotiating, and exiting freight carriers — FMCSA compliance
verification, insurance and bond checks, carrier selection decision
trees, consolidation vs diversification, spot vs contract decisions,
exit criteria, and escalation protocols. The adoptable deterministic
core is the **classification, idiom selection, anti-pattern detection,
and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> carrier area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (unverified insurance, unrated carrier accepted,
  no service history, trial skipped, exit criteria ignored,
  double-brokering accepted);
* ``CarrierRelationshipManagementReview`` /
  ``review_carrier_relationship_management_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_QUALIFY", "AREA_SELECT", "AREA_CONTRACT", "AREA_PERF", "AREA_EXIT", "AREA_ESCALATE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "CarrierRelationshipManagementReview", "review_carrier_relationship_management_code", "format_review",
"carrier_relationship_management_patterns_carrier_qualification_decision", "carrier_relationship_management_patterns_carrier_selection_decision", "carrier_relationship_management_patterns_contract_spot_decision_decision", "carrier_relationship_management_patterns_performance_review_decision", "carrier_relationship_management_patterns_carrier_exit_decision", "carrier_relationship_management_patterns_escalation_protocols_decision", "carrier_relationship_management_patterns_anti_unverified_insurance_decision", "carrier_relationship_management_patterns_anti_unrated_accepted_decision", "carrier_relationship_management_patterns_anti_no_service_history_decision", "carrier_relationship_management_patterns_anti_trial_skipped_decision", "carrier_relationship_management_patterns_anti_exit_criteria_ignored_decision", "carrier_relationship_management_patterns_anti_double_brokering_accepted_decision", ]

AREA_QUALIFY = "carrier_qualification"
AREA_SELECT = "carrier_selection"
AREA_CONTRACT = "contract_spot_decision"
AREA_PERF = "performance_review"
AREA_EXIT = "carrier_exit"
AREA_ESCALATE = "escalation_protocols"

PATTERN_AREAS: Dict[str, str] = {
    AREA_QUALIFY: "Carrier qualification: FMCSA authority, insurance, safety rating, bond, CSA scores",
    AREA_SELECT: "Carrier selection: incumbent-first decision tree, sourcing, total cost comparison",
    AREA_CONTRACT: "Contract vs spot: spread, volume predictability, lane criticality decisions",
    AREA_PERF: "Performance review: OTD, tender acceptance, invoice accuracy, claims ratio scorecards",
    AREA_EXIT: "Carrier exit: documented thresholds for removal from the routing guide",
    AREA_ESCALATE: "Escalation protocols: automatic triggers with actions and timelines",
}

IDIOMS: Dict[str, str] = {
    AREA_QUALIFY: "Verify authority, insurance, rating, and bond before any commitment",
    AREA_SELECT: "Try incumbents first and compare total cost, not just linehaul",
    AREA_CONTRACT: "Decide contract vs spot from spread, volume, and lane criticality",
    AREA_PERF: "Review carriers against scorecard KPIs, not impressions",
    AREA_EXIT: "Exit only against documented thresholds after corrective action fails",
    AREA_ESCALATE: "Escalate on automatic triggers with a defined action and timeline",
}


def _unverified_insurance(code: str) -> bool:
    return bool(re.search(r"(?i)(insurance|carrier|fmcsa)", code)) and bool(
        re.search(r"(?i)(insurance.*unverified|insurance.*not.*verified|fmcsa.*insurance.*skipped)", code)
    ) and not bool(re.search(r"(?i)(insurance.*verified.*and.*confirmed|fmcsa.*insurance.*checked.*and.*confirmed)", code))


def _unrated_accepted(code: str) -> bool:
    return bool(re.search(r"(?i)(rating|carrier|unrated)", code)) and bool(
        re.search(r"(?i)(unrated.*carrier.*accepted|unrated.*used.*no.*csa|no.*rating.*accepted)", code)
    ) and not bool(re.search(r"(?i)(csa.*scores.*used|unrated.*csa.*checked)", code))


def _no_service_history(code: str) -> bool:
    return bool(re.search(r"(?i)(lane|history|service)", code)) and bool(
        re.search(r"(?i)(no.*service.*history|service.*history.*skipped|lane.*history.*not.*requested)", code)
    ) and not bool(re.search(r"(?i)(service.*history.*requested|12.*month.*history)", code))


def _trial_skipped(code: str) -> bool:
    return bool(re.search(r"(?i)(trial|award|commit)", code)) and bool(
        re.search(r"(?i)(trial.*skipped|award.*without.*trial|30.*day.*trial.*skipped|lock.*in.*no.*trial)", code)
    ) and not bool(re.search(r"(?i)(trial.*period.*awarded|30.*day.*trial.*set)", code))


def _exit_criteria_ignored(code: str) -> bool:
    return bool(re.search(r"(?i)(exit|threshold|remove)", code)) and bool(
        re.search(r"(?i)(exit.*criteria.*ignored|threshold.*ignored.*removal|carrier.*kept.*below.*threshold)", code)
    ) and not bool(re.search(r"(?i)(exit.*criteria.*applied|threshold.*enforced)", code))


def _double_brokering_accepted(code: str) -> bool:
    return bool(re.search(r"(?i)(double.?broker|bol|freight)", code)) and bool(
        re.search(r"(?i)(double.?brokering.*accepted|double.?broker.*load.*accepted|bol.*mismatch.*accepted)", code)
    ) and not bool(re.search(r"(?i)(double.?broker.*suspend|documented.*and.*suspended|rejected)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "unverified_insurance": "Accepting a carrier without verifying FMCSA insurance through the insurance tab",
    "unrated_accepted": "Accepting an unrated carrier without using CSA scores",
    "no_service_history": "Onboarding a carrier without 12-month lane service history",
    "trial_skipped": "Awarding a 12-month commitment without a 30-day trial period",
    "exit_criteria_ignored": "Keeping a carrier below documented exit thresholds",
    "double_brokering_accepted": "Accepting a load with a double-brokered BOL mismatch",
}
_ANTI_CHECKS = {
    "unverified_insurance": _unverified_insurance,
    "unrated_accepted": _unrated_accepted,
    "no_service_history": _no_service_history,
    "trial_skipped": _trial_skipped,
    "exit_criteria_ignored": _exit_criteria_ignored,
    "double_brokering_accepted": _double_brokering_accepted,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_QUALIFY: ("qualif", "fmcsa", "insurance", "bond", "csa", "safety rating"),
        AREA_SELECT: ("select", "sourcing", "lane", "decision tree", "incumbent"),
        AREA_CONTRACT: ("contract", "spot", "spread", "renegotiate", "rate"),
        AREA_PERF: ("performance", "review", "otd", "tender acceptance", "scorecard", "claims"),
        AREA_EXIT: ("exit", "remove", "threshold", "routing guide"),
        AREA_ESCALATE: ("escalat", "trigger", "protocol"),
    }
    for area in (AREA_QUALIFY, AREA_SELECT, AREA_CONTRACT, AREA_PERF, AREA_EXIT, AREA_ESCALATE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_QUALIFY


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_QUALIFY])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def carrier_relationship_management_patterns_carrier_qualification_decision(ok: bool) -> dict:
    """Decide the carrier_qualification decision.

    Grounded in the carrier_relationship_management_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"carrier_qualification": bool, "reason": str}``.
    """
    if ok:
        return {"carrier_qualification": True, "reason": "Verify authority, insurance, rating, and bond before any commitment"}
    return {"carrier_qualification": False, "reason": "the carrier_qualification idiom is not satisfied"}
def carrier_relationship_management_patterns_carrier_selection_decision(ok: bool) -> dict:
    """Decide the carrier_selection decision.

    Grounded in the carrier_relationship_management_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"carrier_selection": bool, "reason": str}``.
    """
    if ok:
        return {"carrier_selection": True, "reason": "Try incumbents first and compare total cost, not just linehaul"}
    return {"carrier_selection": False, "reason": "the carrier_selection idiom is not satisfied"}
def carrier_relationship_management_patterns_contract_spot_decision_decision(ok: bool) -> dict:
    """Decide the contract_spot_decision decision.

    Grounded in the carrier_relationship_management_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"contract_spot_decision": bool, "reason": str}``.
    """
    if ok:
        return {"contract_spot_decision": True, "reason": "Decide contract vs spot from spread, volume, and lane criticality"}
    return {"contract_spot_decision": False, "reason": "the contract_spot_decision idiom is not satisfied"}
def carrier_relationship_management_patterns_performance_review_decision(ok: bool) -> dict:
    """Decide the performance_review decision.

    Grounded in the carrier_relationship_management_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"performance_review": bool, "reason": str}``.
    """
    if ok:
        return {"performance_review": True, "reason": "Review carriers against scorecard KPIs, not impressions"}
    return {"performance_review": False, "reason": "the performance_review idiom is not satisfied"}
def carrier_relationship_management_patterns_carrier_exit_decision(ok: bool) -> dict:
    """Decide the carrier_exit decision.

    Grounded in the carrier_relationship_management_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"carrier_exit": bool, "reason": str}``.
    """
    if ok:
        return {"carrier_exit": True, "reason": "Exit only against documented thresholds after corrective action fails"}
    return {"carrier_exit": False, "reason": "the carrier_exit idiom is not satisfied"}
def carrier_relationship_management_patterns_escalation_protocols_decision(ok: bool) -> dict:
    """Decide the escalation_protocols decision.

    Grounded in the carrier_relationship_management_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"escalation_protocols": bool, "reason": str}``.
    """
    if ok:
        return {"escalation_protocols": True, "reason": "Escalate on automatic triggers with a defined action and timeline"}
    return {"escalation_protocols": False, "reason": "the escalation_protocols idiom is not satisfied"}
def carrier_relationship_management_patterns_anti_unverified_insurance_decision(clean: bool) -> dict:
    """Decide the carrier_relationship_management_patterns anti-unverified_insurance decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Accepting a carrier without verifying FMCSA insurance through the insurance tab"}
    return {"clean": False, "reason": "anti-pattern present: Accepting a carrier without verifying FMCSA insurance through the insurance tab"}
def carrier_relationship_management_patterns_anti_unrated_accepted_decision(clean: bool) -> dict:
    """Decide the carrier_relationship_management_patterns anti-unrated_accepted decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Accepting an unrated carrier without using CSA scores"}
    return {"clean": False, "reason": "anti-pattern present: Accepting an unrated carrier without using CSA scores"}
def carrier_relationship_management_patterns_anti_no_service_history_decision(clean: bool) -> dict:
    """Decide the carrier_relationship_management_patterns anti-no_service_history decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Onboarding a carrier without 12-month lane service history"}
    return {"clean": False, "reason": "anti-pattern present: Onboarding a carrier without 12-month lane service history"}
def carrier_relationship_management_patterns_anti_trial_skipped_decision(clean: bool) -> dict:
    """Decide the carrier_relationship_management_patterns anti-trial_skipped decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Awarding a 12-month commitment without a 30-day trial period"}
    return {"clean": False, "reason": "anti-pattern present: Awarding a 12-month commitment without a 30-day trial period"}
def carrier_relationship_management_patterns_anti_exit_criteria_ignored_decision(clean: bool) -> dict:
    """Decide the carrier_relationship_management_patterns anti-exit_criteria_ignored decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Keeping a carrier below documented exit thresholds"}
    return {"clean": False, "reason": "anti-pattern present: Keeping a carrier below documented exit thresholds"}
def carrier_relationship_management_patterns_anti_double_brokering_accepted_decision(clean: bool) -> dict:
    """Decide the carrier_relationship_management_patterns anti-double_brokering_accepted decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Accepting a load with a double-brokered BOL mismatch"}
    return {"clean": False, "reason": "anti-pattern present: Accepting a load with a double-brokered BOL mismatch"}


@dataclass(frozen=True)
class CarrierRelationshipManagementReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_carrier_relationship_management_code(code: str) -> CarrierRelationshipManagementReview:
    area = classify_pattern_area(code)
    return CarrierRelationshipManagementReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: CarrierRelationshipManagementReview) -> str:
    lines = ["# Carrier Relationship Management Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
