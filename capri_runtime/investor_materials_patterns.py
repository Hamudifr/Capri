"""Deterministic pattern rules for the investor-materials skill (S605).

Adopts the investor-materials ECC skill: investor-facing documents that
stay consistent, credible, and easy to defend across pitch decks,
memos, models, and applications.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_FACTS", "AREA_ASSUMPTIONS", "AREA_ASSET", "AREA_DRAFT",
    "AREA_CHECK", "AREA_GATE",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "InvestorMaterialsReview", "review_investor_materials_code",
    "format_review",
"investor_materials_patterns_facts_inventory_decision", "investor_materials_patterns_assumptions_check_decision", "investor_materials_patterns_asset_selection_decision", "investor_materials_patterns_drafting_decision", "investor_materials_patterns_cross_check_decision", "investor_materials_patterns_delivery_gate_decision", "investor_materials_patterns_anti_unverifiable_claims_decision", "investor_materials_patterns_anti_fuzzy_sizing_decision", "investor_materials_patterns_anti_inconsistent_roles_decision", "investor_materials_patterns_anti_revenue_math_broken_decision", "investor_materials_patterns_anti_inflated_certainty_decision", "investor_materials_patterns_anti_source_of_truth_missing_decision", ]

AREA_FACTS = "facts_inventory"
AREA_ASSUMPTIONS = "assumptions_check"
AREA_ASSET = "asset_selection"
AREA_DRAFT = "drafting"
AREA_CHECK = "cross_check"
AREA_GATE = "delivery_gate"

PATTERN_AREAS: Dict[str, str] = {
    AREA_FACTS: "Facts inventory: establish a single source of truth for traction, pricing, raise, and team",
    AREA_ASSUMPTIONS: "Assumptions: identify missing assumptions and make them visible, not buried",
    AREA_ASSET: "Asset selection: choose the asset type and follow its recommended structure",
    AREA_DRAFT: "Drafting: draft the asset with explicit logic and layer-by-layer revenue reasoning",
    AREA_CHECK: "Cross-check: verify every number against the source of truth before delivery",
    AREA_GATE: "Delivery gate: confirm the asset is defensible in a partner meeting",
}

IDIOMS: Dict[str, str] = {
    AREA_FACTS: "Inventory the canonical facts and resolve conflicts before drafting",
    AREA_ASSUMPTIONS: "Make assumptions explicit and sensitivity-test the decisions that hinge on them",
    AREA_ASSET: "Pick the asset type and follow its recommended flow",
    AREA_DRAFT: "Draft with explicit logic and clean, summing revenue layers",
    AREA_CHECK: "Cross-check every number against the single source of truth",
    AREA_GATE: "Deliver only assets that hold up in a partner meeting without hype",
}


def _unverifiable_claims(code: str) -> bool:
    return bool(re.search(r"(?i)(claim|metric|traction)", code)) and bool(
        re.search(r"(?i)(unverifiable.*claim|claim.*without.*proof|metric.*unverified)", code)
    ) and not bool(re.search(r"(?i)(claim.*verified|proof.*attached)", code))


def _fuzzy_sizing(code: str) -> bool:
    return bool(re.search(r"(?i)(market|sizing|taom)", code)) and bool(
        re.search(r"(?i)(fuzzy.*market.*sizing|sizing.*without.*assumptions|top.*down.*guess)", code)
    ) and not bool(re.search(r"(?i)(assumptions.*stated|sizing.*grounded)", code))


def _inconsistent_roles(code: str) -> bool:
    return bool(re.search(r"(?i)(team|role|title)", code)) and bool(
        re.search(r"(?i)(inconsistent.*roles|title.*conflict|role.*mismatch)", code)
    ) and not bool(re.search(r"(?i)(roles.*aligned|titles.*consistent)", code))


def _revenue_math_broken(code: str) -> bool:
    return bool(re.search(r"(?i)(revenue|math|sum)", code)) and bool(
        re.search(r"(?i)(revenue.*math.*not.*sum|layers.*don.*t.*add|math.*broken)", code)
    ) and not bool(re.search(r"(?i)(math.*verified|layers.*sum)", code))


def _inflated_certainty(code: str) -> bool:
    return bool(re.search(r"(?i)(certain|assumption|projection)", code)) and bool(
        re.search(r"(?i)(inflated.*certainty|certainty.*fragile|assumption.*fragile.*certain)", code)
    ) and not bool(re.search(r"(?i)(certainty.*bounded|assumption.*flagged)", code))


def _source_of_truth_missing(code: str) -> bool:
    return bool(re.search(r"(?i)(source|truth|consistency)", code)) and bool(
        re.search(r"(?i)(no.*source.*of.*truth|source.*of.*truth.*skipped|conflict.*ignored)", code)
    ) and not bool(re.search(r"(?i)(source.*of.*truth.*confirmed|single.*source)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "unverifiable_claims": "Claims appear without verifiable proof points",
    "fuzzy_sizing": "Market sizing is fuzzy and unsupported by explicit assumptions",
    "inconsistent_roles": "Team roles or titles are inconsistent across assets",
    "revenue_math_broken": "Revenue math does not sum cleanly across layers",
    "inflated_certainty": "Certainty is inflated where assumptions are fragile",
    "source_of_truth_missing": "No single source of truth is established before drafting",
}

_ANTI_CHECKS = {
    "unverifiable_claims": _unverifiable_claims,
    "fuzzy_sizing": _fuzzy_sizing,
    "inconsistent_roles": _inconsistent_roles,
    "revenue_math_broken": _revenue_math_broken,
    "inflated_certainty": _inflated_certainty,
    "source_of_truth_missing": _source_of_truth_missing,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_FACTS: ("fact", "traction", "source of truth", "inventory"),
        AREA_ASSUMPTIONS: ("assumption", "missing", "sensitivity"),
        AREA_ASSET: ("asset", "deck", "memo", "model", "application"),
        AREA_DRAFT: ("draft", "pitch", "revenue logic"),
        AREA_CHECK: ("cross-check", "verify", "number"),
        AREA_GATE: ("gate", "deliver", "defensible"),
    }
    for area in (AREA_FACTS, AREA_ASSUMPTIONS, AREA_ASSET,
                 AREA_DRAFT, AREA_CHECK, AREA_GATE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_FACTS


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_FACTS])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def investor_materials_patterns_facts_inventory_decision(ok: bool) -> dict:
    """Decide the facts_inventory decision.

    Grounded in the investor_materials_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"facts_inventory": bool, "reason": str}``.
    """
    if ok:
        return {"facts_inventory": True, "reason": "Inventory the canonical facts and resolve conflicts before drafting"}
    return {"facts_inventory": False, "reason": "the facts_inventory idiom is not satisfied"}
def investor_materials_patterns_assumptions_check_decision(ok: bool) -> dict:
    """Decide the assumptions_check decision.

    Grounded in the investor_materials_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"assumptions_check": bool, "reason": str}``.
    """
    if ok:
        return {"assumptions_check": True, "reason": "Make assumptions explicit and sensitivity-test the decisions that hinge on them"}
    return {"assumptions_check": False, "reason": "the assumptions_check idiom is not satisfied"}
def investor_materials_patterns_asset_selection_decision(ok: bool) -> dict:
    """Decide the asset_selection decision.

    Grounded in the investor_materials_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"asset_selection": bool, "reason": str}``.
    """
    if ok:
        return {"asset_selection": True, "reason": "Pick the asset type and follow its recommended flow"}
    return {"asset_selection": False, "reason": "the asset_selection idiom is not satisfied"}
def investor_materials_patterns_drafting_decision(ok: bool) -> dict:
    """Decide the drafting decision.

    Grounded in the investor_materials_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"drafting": bool, "reason": str}``.
    """
    if ok:
        return {"drafting": True, "reason": "Draft with explicit logic and clean, summing revenue layers"}
    return {"drafting": False, "reason": "the drafting idiom is not satisfied"}
def investor_materials_patterns_cross_check_decision(ok: bool) -> dict:
    """Decide the cross_check decision.

    Grounded in the investor_materials_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"cross_check": bool, "reason": str}``.
    """
    if ok:
        return {"cross_check": True, "reason": "Cross-check every number against the single source of truth"}
    return {"cross_check": False, "reason": "the cross_check idiom is not satisfied"}
def investor_materials_patterns_delivery_gate_decision(ok: bool) -> dict:
    """Decide the delivery_gate decision.

    Grounded in the investor_materials_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"delivery_gate": bool, "reason": str}``.
    """
    if ok:
        return {"delivery_gate": True, "reason": "Deliver only assets that hold up in a partner meeting without hype"}
    return {"delivery_gate": False, "reason": "the delivery_gate idiom is not satisfied"}
def investor_materials_patterns_anti_unverifiable_claims_decision(clean: bool) -> dict:
    """Decide the investor_materials_patterns anti-unverifiable_claims decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Claims appear without verifiable proof points"}
    return {"clean": False, "reason": "anti-pattern present: Claims appear without verifiable proof points"}
def investor_materials_patterns_anti_fuzzy_sizing_decision(clean: bool) -> dict:
    """Decide the investor_materials_patterns anti-fuzzy_sizing decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Market sizing is fuzzy and unsupported by explicit assumptions"}
    return {"clean": False, "reason": "anti-pattern present: Market sizing is fuzzy and unsupported by explicit assumptions"}
def investor_materials_patterns_anti_inconsistent_roles_decision(clean: bool) -> dict:
    """Decide the investor_materials_patterns anti-inconsistent_roles decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Team roles or titles are inconsistent across assets"}
    return {"clean": False, "reason": "anti-pattern present: Team roles or titles are inconsistent across assets"}
def investor_materials_patterns_anti_revenue_math_broken_decision(clean: bool) -> dict:
    """Decide the investor_materials_patterns anti-revenue_math_broken decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Revenue math does not sum cleanly across layers"}
    return {"clean": False, "reason": "anti-pattern present: Revenue math does not sum cleanly across layers"}
def investor_materials_patterns_anti_inflated_certainty_decision(clean: bool) -> dict:
    """Decide the investor_materials_patterns anti-inflated_certainty decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Certainty is inflated where assumptions are fragile"}
    return {"clean": False, "reason": "anti-pattern present: Certainty is inflated where assumptions are fragile"}
def investor_materials_patterns_anti_source_of_truth_missing_decision(clean: bool) -> dict:
    """Decide the investor_materials_patterns anti-source_of_truth_missing decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No single source of truth is established before drafting"}
    return {"clean": False, "reason": "anti-pattern present: No single source of truth is established before drafting"}


@dataclass(frozen=True)
class InvestorMaterialsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_investor_materials_code(code: str) -> InvestorMaterialsReview:
    area = classify_pattern_area(code)
    return InvestorMaterialsReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: InvestorMaterialsReview) -> str:
    lines = [
        "# Investor Materials Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
