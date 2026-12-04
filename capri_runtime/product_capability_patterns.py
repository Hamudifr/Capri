"""Product Capability patterns core (S523).

Deterministic, stdlib-only model of ECC's `product-capability` skill:
translating PRD intent, roadmap asks, or product discussions into an
implementation-ready capability plan that exposes constraints,
invariants, interfaces, and unresolved decisions before multi-service
work starts. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> capability area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (invented truth, blurred promises, smoothed
  conflicts, scattered notes, missing constraints, missing non-goals,
  missing open questions, no handoff);
* ``ProductCapabilityReview`` / ``review_product_capability_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_RESTATE", "AREA_CONSTRAINTS", "AREA_CONTRACT", "AREA_NON_GOALS",
    "AREA_OPEN", "AREA_HANDOFF", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ProductCapabilityReview", "review_product_capability_code", "format_review",
"product_capability_patterns_restate_capability_decision", "product_capability_patterns_resolve_constraints_decision", "product_capability_patterns_implementation_contract_decision", "product_capability_patterns_non_goals_decision", "product_capability_patterns_open_questions_decision", "product_capability_patterns_translate_handoff_decision", "product_capability_patterns_anti_invented_truth_decision", "product_capability_patterns_anti_blurred_promises_decision", "product_capability_patterns_anti_smoothed_conflict_decision", "product_capability_patterns_anti_scattered_notes_decision", "product_capability_patterns_anti_missing_constraints_decision", "product_capability_patterns_anti_missing_non_goals_decision", "product_capability_patterns_anti_missing_open_decision", "product_capability_patterns_anti_no_handoff_decision", ]

AREA_RESTATE = "restate_capability"
AREA_CONSTRAINTS = "resolve_constraints"
AREA_CONTRACT = "implementation_contract"
AREA_NON_GOALS = "non_goals"
AREA_OPEN = "open_questions"
AREA_HANDOFF = "translate_handoff"

PATTERN_AREAS: Dict[str, str] = {
    AREA_RESTATE: "Restate the capability: who, what exists, what outcome changes",
    AREA_CONSTRAINTS: "Resolve constraints: rules, invariants, boundaries, lifecycle",
    AREA_CONTRACT: "Implementation contract: actors, surfaces, states, interfaces",
    AREA_NON_GOALS: "Non-goals: what this lane explicitly does not own",
    AREA_OPEN: "Open questions: blockers or product decisions still required",
    AREA_HANDOFF: "Handoff: ready, needs review, needs clarification, next ECC lane",
}

IDIOMS: Dict[str, str] = {
    AREA_RESTATE: "Restate the capability in one precise statement before constraints",
    AREA_CONSTRAINTS: "Extract the constraints that must hold before implementation",
    AREA_CONTRACT: "Produce an SRS-style contract with states, interfaces, and data",
    AREA_NON_GOALS: "State non-goals explicitly; separate promises from implementation",
    AREA_OPEN: "Mark unresolved questions explicitly instead of inventing answers",
    AREA_HANDOFF: "End with the exact handoff and the next ECC-native lane",
}


def _invented_truth(code: str) -> bool:
    return bool(re.search(r"(?i)(capability|product)", code)) and bool(
        re.search(r"(?i)(invent.*truth|assume.*answer|guess.*decision|fabricate)", code)
    ) and not bool(re.search(r"(?i)(mark.*unresolved|explicit.*question)", code))


def _blurred_promises(code: str) -> bool:
    return bool(re.search(r"(?i)(promise|user.?visible)", code)) and bool(
        re.search(r"(?i)(blur.*promise|mix.*impl.*promise|no.*separation)", code)
    ) and not bool(re.search(r"(?i)(separate.*promise|user.?visible.*separate)", code))


def _smoothed_conflict(code: str) -> bool:
    return bool(re.search(r"(?i)(conflict|constraint)", code)) and bool(
        re.search(r"(?i)(smooth.*over|ignore.*conflict|hide.*conflict)", code)
    ) and not bool(re.search(r"(?i)(call.*out.*conflict|state.*conflict)", code))


def _scattered_notes(code: str) -> bool:
    return bool(re.search(r"(?i)(artifact|note|capability)", code)) and bool(
        re.search(r"(?i)(scattered.*notes|ad.?hoc.*notes|no.*reusable.*artifact)", code)
    ) and not bool(re.search(r"(?i)(one.*reusable.*artifact|durable.*artifact)", code))


def _missing_constraints(code: str) -> bool:
    return bool(re.search(r"(?i)(capability|plan)", code)) and bool(
        re.search(r"(?i)(no.*constraint|missing.*constraint|without.*invariant)", code)
    ) and not bool(re.search(r"(?i)(constraint.*defined|invariant.*listed)", code))


def _missing_non_goals(code: str) -> bool:
    return bool(re.search(r"(?i)(non.?goal|scope)", code)) and bool(
        re.search(r"(?i)(no.*non.?goal|missing.*non.?goal|without.*non.?goal)", code)
    ) and not bool(re.search(r"(?i)(non.?goal.*stated|explicit.*non.?goal)", code))


def _missing_open(code: str) -> bool:
    return bool(re.search(r"(?i)(open.?question|blocker)", code)) and bool(
        re.search(r"(?i)(\bno\b.*\bopen\b.*question|missing.*open|without.*open)", code)
    ) and not bool(re.search(r"(?i)(open.*question.*listed|blocker.*marked)", code))


def _no_handoff(code: str) -> bool:
    return bool(re.search(r"(?i)(handoff|next.*lane)", code)) and bool(
        re.search(r"(?i)(\bno\b.*handoff|missing.*handoff|\bno\b.*next.*lane)", code)
    ) and not bool(re.search(r"(?i)(handoff.*defined|next.*ecc.*lane)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "invented_truth": "Inventing product truth instead of marking unresolved questions",
    "blurred_promises": "Blurring user-visible promises into implementation details",
    "smoothed_conflict": "Smoothing over conflicts with existing repo constraints",
    "scattered_notes": "Scattered ad-hoc notes instead of one reusable artifact",
    "missing_constraints": "A capability plan with no explicit constraints or invariants",
    "missing_non_goals": "A capability plan without explicit non-goals",
    "missing_open": "No open questions or blockers marked",
    "no_handoff": "No handoff or next ECC lane defined",
}
_ANTI_CHECKS = {
    "invented_truth": _invented_truth,
    "blurred_promises": _blurred_promises,
    "smoothed_conflict": _smoothed_conflict,
    "scattered_notes": _scattered_notes,
    "missing_constraints": _missing_constraints,
    "missing_non_goals": _missing_non_goals,
    "missing_open": _missing_open,
    "no_handoff": _no_handoff,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_RESTATE: ("restate capability", "restate", "who the user", "outcome changes"),
        AREA_CONSTRAINTS: ("resolve constraints", "constraints", "invariants", "boundaries"),
        AREA_CONTRACT: ("implementation contract", "contract", "actors", "surfaces", "states"),
        AREA_NON_GOALS: ("non goals", "non-goals", "does not own"),
        AREA_OPEN: ("open questions", "blockers", "unresolved"),
        AREA_HANDOFF: ("handoff", "next ecc lane", "translate into execution"),
    }
    for area in (AREA_RESTATE, AREA_CONSTRAINTS, AREA_CONTRACT, AREA_NON_GOALS, AREA_OPEN, AREA_HANDOFF):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_RESTATE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_RESTATE])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def product_capability_patterns_restate_capability_decision(ok: bool) -> dict:
    """Decide the restate_capability decision.

    Grounded in the product_capability_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"restate_capability": bool, "reason": str}``.
    """
    if ok:
        return {"restate_capability": True, "reason": "Restate the capability in one precise statement before constraints"}
    return {"restate_capability": False, "reason": "the restate_capability idiom is not satisfied"}
def product_capability_patterns_resolve_constraints_decision(ok: bool) -> dict:
    """Decide the resolve_constraints decision.

    Grounded in the product_capability_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"resolve_constraints": bool, "reason": str}``.
    """
    if ok:
        return {"resolve_constraints": True, "reason": "Extract the constraints that must hold before implementation"}
    return {"resolve_constraints": False, "reason": "the resolve_constraints idiom is not satisfied"}
def product_capability_patterns_implementation_contract_decision(ok: bool) -> dict:
    """Decide the implementation_contract decision.

    Grounded in the product_capability_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"implementation_contract": bool, "reason": str}``.
    """
    if ok:
        return {"implementation_contract": True, "reason": "Produce an SRS-style contract with states, interfaces, and data"}
    return {"implementation_contract": False, "reason": "the implementation_contract idiom is not satisfied"}
def product_capability_patterns_non_goals_decision(ok: bool) -> dict:
    """Decide the non_goals decision.

    Grounded in the product_capability_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"non_goals": bool, "reason": str}``.
    """
    if ok:
        return {"non_goals": True, "reason": "State non-goals explicitly; separate promises from implementation"}
    return {"non_goals": False, "reason": "the non_goals idiom is not satisfied"}
def product_capability_patterns_open_questions_decision(ok: bool) -> dict:
    """Decide the open_questions decision.

    Grounded in the product_capability_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"open_questions": bool, "reason": str}``.
    """
    if ok:
        return {"open_questions": True, "reason": "Mark unresolved questions explicitly instead of inventing answers"}
    return {"open_questions": False, "reason": "the open_questions idiom is not satisfied"}
def product_capability_patterns_translate_handoff_decision(ok: bool) -> dict:
    """Decide the translate_handoff decision.

    Grounded in the product_capability_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"translate_handoff": bool, "reason": str}``.
    """
    if ok:
        return {"translate_handoff": True, "reason": "End with the exact handoff and the next ECC-native lane"}
    return {"translate_handoff": False, "reason": "the translate_handoff idiom is not satisfied"}
def product_capability_patterns_anti_invented_truth_decision(clean: bool) -> dict:
    """Decide the product_capability_patterns anti-invented_truth decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Inventing product truth instead of marking unresolved questions"}
    return {"clean": False, "reason": "anti-pattern present: Inventing product truth instead of marking unresolved questions"}
def product_capability_patterns_anti_blurred_promises_decision(clean: bool) -> dict:
    """Decide the product_capability_patterns anti-blurred_promises decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Blurring user-visible promises into implementation details"}
    return {"clean": False, "reason": "anti-pattern present: Blurring user-visible promises into implementation details"}
def product_capability_patterns_anti_smoothed_conflict_decision(clean: bool) -> dict:
    """Decide the product_capability_patterns anti-smoothed_conflict decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Smoothing over conflicts with existing repo constraints"}
    return {"clean": False, "reason": "anti-pattern present: Smoothing over conflicts with existing repo constraints"}
def product_capability_patterns_anti_scattered_notes_decision(clean: bool) -> dict:
    """Decide the product_capability_patterns anti-scattered_notes decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Scattered ad-hoc notes instead of one reusable artifact"}
    return {"clean": False, "reason": "anti-pattern present: Scattered ad-hoc notes instead of one reusable artifact"}
def product_capability_patterns_anti_missing_constraints_decision(clean: bool) -> dict:
    """Decide the product_capability_patterns anti-missing_constraints decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A capability plan with no explicit constraints or invariants"}
    return {"clean": False, "reason": "anti-pattern present: A capability plan with no explicit constraints or invariants"}
def product_capability_patterns_anti_missing_non_goals_decision(clean: bool) -> dict:
    """Decide the product_capability_patterns anti-missing_non_goals decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A capability plan without explicit non-goals"}
    return {"clean": False, "reason": "anti-pattern present: A capability plan without explicit non-goals"}
def product_capability_patterns_anti_missing_open_decision(clean: bool) -> dict:
    """Decide the product_capability_patterns anti-missing_open decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No open questions or blockers marked"}
    return {"clean": False, "reason": "anti-pattern present: No open questions or blockers marked"}
def product_capability_patterns_anti_no_handoff_decision(clean: bool) -> dict:
    """Decide the product_capability_patterns anti-no_handoff decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No handoff or next ECC lane defined"}
    return {"clean": False, "reason": "anti-pattern present: No handoff or next ECC lane defined"}


@dataclass(frozen=True)
class ProductCapabilityReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_product_capability_code(code: str) -> ProductCapabilityReview:
    area = classify_pattern_area(code)
    return ProductCapabilityReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: ProductCapabilityReview) -> str:
    lines = ["# Product Capability Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
