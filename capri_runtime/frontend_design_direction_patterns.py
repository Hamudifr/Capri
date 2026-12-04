"""Frontend design direction patterns core (S598).

Deterministic, stdlib-only model of ECC's `frontend-design-direction`
skill: setting an ECC-specific frontend design direction for
production UI work — purpose, audience, tone, memorable detail,
constraints, evidence contract, content states, and a rendered finish
gate. The adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> direction area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (purple gradient default, card in card, single style
  everywhere, product hidden behind marketing, dependency for flourish,
  features described in UI);
* ``FrontendDesignDirectionReview`` / ``review_frontend_design_direction_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_DIRECTION", "AREA_EVIDENCE", "AREA_STATES", "AREA_BUILD",
    "AREA_ANTI", "AREA_GATE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "FrontendDesignDirectionReview", "review_frontend_design_direction_code",
    "format_review",
"frontend_design_direction_patterns_direction_selection_decision", "frontend_design_direction_patterns_evidence_contract_decision", "frontend_design_direction_patterns_content_states_decision", "frontend_design_direction_patterns_build_from_contract_decision", "frontend_design_direction_patterns_anti_pattern_avoidance_decision", "frontend_design_direction_patterns_finish_gate_decision", "frontend_design_direction_patterns_anti_purple_gradient_default_decision", "frontend_design_direction_patterns_anti_card_in_card_decision", "frontend_design_direction_patterns_anti_single_style_everywhere_decision", "frontend_design_direction_patterns_anti_product_hidden_decision", "frontend_design_direction_patterns_anti_dependency_flourish_decision", "frontend_design_direction_patterns_anti_features_described_decision", ]

AREA_DIRECTION = "direction_selection"
AREA_EVIDENCE = "evidence_contract"
AREA_STATES = "content_states"
AREA_BUILD = "build_from_contract"
AREA_ANTI = "anti_pattern_avoidance"
AREA_GATE = "finish_gate"

PATTERN_AREAS: Dict[str, str] = {
    AREA_DIRECTION: "Direction selection: purpose, audience, tone, memorable detail, and constraints",
    AREA_EVIDENCE: "Evidence contract: record the surface, job, hierarchy, viewports, and reference observations",
    AREA_STATES: "Content states: loading, empty, error, partial, success, and permission with checkable observations",
    AREA_BUILD: "Build from contract: use existing components and tokens before a new visual system",
    AREA_ANTI: "Anti-pattern avoidance: reject generated defaults and domain-mismatched styling",
    AREA_GATE: "Finish gate: inspect the rendered interface at target viewports with a local evidence record",
}

IDIOMS: Dict[str, str] = {
    AREA_DIRECTION: "Choose an explicit direction — purpose, audience, tone, memorable detail, constraints",
    AREA_EVIDENCE: "Record a checkable evidence contract before implementing",
    AREA_STATES: "Give every applicable content state a trigger, feedback, and safe next action",
    AREA_BUILD: "Build from existing components and tokens before introducing a new visual system",
    AREA_ANTI: "Reject generic generated patterns that mismatch the domain",
    AREA_GATE: "Pass the rendered finish gate at the contract's target viewports",
}


def _purple_gradient_default(code: str) -> bool:
    return bool(re.search(r"(?i)(gradient|purple|default|generic)", code)) and bool(
        re.search(r"(?i)(purple.*gradient.*default|generic.*gradient.*default|default.*to.*generated.*patterns)", code)
    ) and not bool(re.search(r"(?i)(generated.*patterns.*rejected|default.*patterns.*avoided)", code))


def _card_in_card(code: str) -> bool:
    return bool(re.search(r"(?i)(card|container|nest)", code)) and bool(
        re.search(r"(?i)(card.*inside.*card|card.*nested.*in.*card|ui.*cards.*in.*cards)", code)
    ) and not bool(re.search(r"(?i)(nested.*cards.*removed|card.*nesting.*avoided)", code))


def _single_style_everywhere(code: str) -> bool:
    return bool(re.search(r"(?i)(style|restraint|domain|single)", code)) and bool(
        re.search(r"(?i)(single.*decorative.*style.*everywhere|one.*style.*for.*everything|style.*not.*matched.*to.*domain|single.*style.*everywhere)", code)
    ) and not bool(re.search(r"(?i)(style.*matched.*to.*domain|restraint.*applied)", code))


def _product_hidden(code: str) -> bool:
    return bool(re.search(r"(?i)(product|tool|workflow|marketing)", code)) and bool(
        re.search(r"(?i)(product.*hidden.*behind.*marketing|tool.*behind.*generic.*sections|workflow.*obscured.*by.*marketing|excludes.*real.*product|product.*excluded.*from.*direction)", code)
    ) and not bool(re.search(r"(?i)(product.*front.*and.*center|workflow.*on.*first.*screen)", code))


def _dependency_flourish(code: str) -> bool:
    return bool(re.search(r"(?i)(dependency|flourish|install|pay)", code)) and bool(
        re.search(r"(?i)(new.*dependency.*for.*flourish|dependency.*added.*for.*design.*flourish|flourish.*not.*paying.*for.*itself|depend.*on.*flourish|flourish.*library.*dependency)", code)
    ) and not bool(re.search(r"(?i)(no.*new.*dependency|dependency.*justified)", code))


def _features_described(code: str) -> bool:
    return bool(re.search(r"(?i)(feature|describe|ui|control)", code)) and bool(
        re.search(r"(?i)(features.*described.*in.*ui|ui.*describes.*its.*own.*features|features.*explained.*in.*ui|features.*described.*not.*built|described.*not.*built)", code)
    ) and not bool(re.search(r"(?i)(controls.*self.*explanatory|features.*not.*described.*in.*ui)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "purple_gradient_default": "Defaulting to common generated patterns — purple gradients, blobs, vague heroes",
    "card_in_card": "Adding UI cards nested inside other cards",
    "single_style_everywhere": "Applying one decorative style everywhere when the domain calls for restraint",
    "product_hidden": "Hiding the primary product, tool, or workflow behind generic marketing sections",
    "dependency_flourish": "Adding a new dependency for a design flourish without justification",
    "features_described": "Describing the UI's features inside the UI when the controls can speak for themselves",
}

_ANTI_CHECKS = {
    "purple_gradient_default": _purple_gradient_default,
    "card_in_card": _card_in_card,
    "single_style_everywhere": _single_style_everywhere,
    "product_hidden": _product_hidden,
    "dependency_flourish": _dependency_flourish,
    "features_described": _features_described,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_DIRECTION: ("direction", "purpose", "audience", "tone", "memorable", "constraint"),
        AREA_EVIDENCE: ("evidence", "contract", "viewport", "reference", "hierarchy"),
        AREA_STATES: ("state", "loading", "empty", "error", "partial", "permission", "success"),
        AREA_BUILD: ("build", "implement", "component", "token", "typography", "palette"),
        AREA_ANTI: ("anti", "pattern", "generic", "default", "avoid"),
        AREA_GATE: ("gate", "finish", "rendered", "screenshot", "inspect", "verify"),
    }
    for area in (AREA_DIRECTION, AREA_EVIDENCE, AREA_STATES,
                 AREA_BUILD, AREA_ANTI, AREA_GATE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_DIRECTION


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_DIRECTION])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def frontend_design_direction_patterns_direction_selection_decision(ok: bool) -> dict:
    """Decide the direction_selection decision.

    Grounded in the frontend_design_direction_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"direction_selection": bool, "reason": str}``.
    """
    if ok:
        return {"direction_selection": True, "reason": "Choose an explicit direction \u2014 purpose, audience, tone, memorable detail, constraints"}
    return {"direction_selection": False, "reason": "the direction_selection idiom is not satisfied"}
def frontend_design_direction_patterns_evidence_contract_decision(ok: bool) -> dict:
    """Decide the evidence_contract decision.

    Grounded in the frontend_design_direction_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"evidence_contract": bool, "reason": str}``.
    """
    if ok:
        return {"evidence_contract": True, "reason": "Record a checkable evidence contract before implementing"}
    return {"evidence_contract": False, "reason": "the evidence_contract idiom is not satisfied"}
def frontend_design_direction_patterns_content_states_decision(ok: bool) -> dict:
    """Decide the content_states decision.

    Grounded in the frontend_design_direction_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"content_states": bool, "reason": str}``.
    """
    if ok:
        return {"content_states": True, "reason": "Give every applicable content state a trigger, feedback, and safe next action"}
    return {"content_states": False, "reason": "the content_states idiom is not satisfied"}
def frontend_design_direction_patterns_build_from_contract_decision(ok: bool) -> dict:
    """Decide the build_from_contract decision.

    Grounded in the frontend_design_direction_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"build_from_contract": bool, "reason": str}``.
    """
    if ok:
        return {"build_from_contract": True, "reason": "Build from existing components and tokens before introducing a new visual system"}
    return {"build_from_contract": False, "reason": "the build_from_contract idiom is not satisfied"}
def frontend_design_direction_patterns_anti_pattern_avoidance_decision(ok: bool) -> dict:
    """Decide the anti_pattern_avoidance decision.

    Grounded in the frontend_design_direction_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"anti_pattern_avoidance": bool, "reason": str}``.
    """
    if ok:
        return {"anti_pattern_avoidance": True, "reason": "Reject generic generated patterns that mismatch the domain"}
    return {"anti_pattern_avoidance": False, "reason": "the anti_pattern_avoidance idiom is not satisfied"}
def frontend_design_direction_patterns_finish_gate_decision(ok: bool) -> dict:
    """Decide the finish_gate decision.

    Grounded in the frontend_design_direction_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"finish_gate": bool, "reason": str}``.
    """
    if ok:
        return {"finish_gate": True, "reason": "Pass the rendered finish gate at the contract's target viewports"}
    return {"finish_gate": False, "reason": "the finish_gate idiom is not satisfied"}
def frontend_design_direction_patterns_anti_purple_gradient_default_decision(clean: bool) -> dict:
    """Decide the frontend_design_direction_patterns anti-purple_gradient_default decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Defaulting to common generated patterns \u2014 purple gradients, blobs, vague heroes"}
    return {"clean": False, "reason": "anti-pattern present: Defaulting to common generated patterns \u2014 purple gradients, blobs, vague heroes"}
def frontend_design_direction_patterns_anti_card_in_card_decision(clean: bool) -> dict:
    """Decide the frontend_design_direction_patterns anti-card_in_card decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Adding UI cards nested inside other cards"}
    return {"clean": False, "reason": "anti-pattern present: Adding UI cards nested inside other cards"}
def frontend_design_direction_patterns_anti_single_style_everywhere_decision(clean: bool) -> dict:
    """Decide the frontend_design_direction_patterns anti-single_style_everywhere decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Applying one decorative style everywhere when the domain calls for restraint"}
    return {"clean": False, "reason": "anti-pattern present: Applying one decorative style everywhere when the domain calls for restraint"}
def frontend_design_direction_patterns_anti_product_hidden_decision(clean: bool) -> dict:
    """Decide the frontend_design_direction_patterns anti-product_hidden decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Hiding the primary product, tool, or workflow behind generic marketing sections"}
    return {"clean": False, "reason": "anti-pattern present: Hiding the primary product, tool, or workflow behind generic marketing sections"}
def frontend_design_direction_patterns_anti_dependency_flourish_decision(clean: bool) -> dict:
    """Decide the frontend_design_direction_patterns anti-dependency_flourish decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Adding a new dependency for a design flourish without justification"}
    return {"clean": False, "reason": "anti-pattern present: Adding a new dependency for a design flourish without justification"}
def frontend_design_direction_patterns_anti_features_described_decision(clean: bool) -> dict:
    """Decide the frontend_design_direction_patterns anti-features_described decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Describing the UI's features inside the UI when the controls can speak for themselves"}
    return {"clean": False, "reason": "anti-pattern present: Describing the UI's features inside the UI when the controls can speak for themselves"}


@dataclass(frozen=True)
class FrontendDesignDirectionReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_frontend_design_direction_code(code: str) -> FrontendDesignDirectionReview:
    area = classify_pattern_area(code)
    return FrontendDesignDirectionReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: FrontendDesignDirectionReview) -> str:
    lines = [
        "# Frontend Design Direction Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
