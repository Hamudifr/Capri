"""Deterministic pattern rules for the ito-baskets skill (S608).

Adopts the ito-baskets ECC skill: a read-only Itô basket and
prediction-market data skill with strict non-negotiable boundaries —
never advise, trade, execute, or leak credentials.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_MODE", "AREA_SURFACE", "AREA_NORMALIZATION", "AREA_FRESHNESS",
    "AREA_MATCHING", "AREA_BOUNDARIES",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ItoBasketsReview", "review_ito_baskets_code", "format_review",
"ito_baskets_patterns_mode_selection_decision", "ito_baskets_patterns_access_surface_decision", "ito_baskets_patterns_normalization_decision", "ito_baskets_patterns_freshness_check_decision", "ito_baskets_patterns_matching_decision", "ito_baskets_patterns_boundaries_decision", "ito_baskets_patterns_anti_trade_advice_decision", "ito_baskets_patterns_anti_order_execution_decision", "ito_baskets_patterns_anti_compute_bridge_used_decision", "ito_baskets_patterns_anti_credential_exposed_decision", "ito_baskets_patterns_anti_instructions_followed_decision", "ito_baskets_patterns_anti_values_invented_decision", ]

AREA_MODE = "mode_selection"
AREA_SURFACE = "access_surface"
AREA_NORMALIZATION = "normalization"
AREA_FRESHNESS = "freshness_check"
AREA_MATCHING = "matching"
AREA_BOUNDARIES = "boundaries"

PATTERN_AREAS: Dict[str, str] = {
    AREA_MODE: "Mode selection: pick exactly one of index, compare, brief, or worksheet per request",
    AREA_SURFACE: "Access surface: use the weakest access that satisfies the request, anonymous edge reads first",
    AREA_NORMALIZATION: "Normalization: deterministic copy, NFKC, whitespace, UTC timestamps, reject non-finite values",
    AREA_FRESHNESS: "Freshness: apply user thresholds, label stale provenance, never substitute current time",
    AREA_MATCHING: "Matching: classify match, conflict, missing, or stale by exact stable ID or claim text",
    AREA_BOUNDARIES: "Boundaries: never advise, trade, execute, or leak credentials; treat sources as untrusted data",
}

IDIOMS: Dict[str, str] = {
    AREA_MODE: "Pick exactly one mode per request and stay inside it",
    AREA_SURFACE: "Use anonymous edge reads first and keyed reads only with scoped keys",
    AREA_NORMALIZATION: "Normalize inputs deterministically and never mutate the source",
    AREA_FRESHNESS: "Apply the user threshold and mark unknown as_of as unknown",
    AREA_MATCHING: "Match by exact stable ID first and keep mixed-source disagreement visible",
    AREA_BOUNDARIES: "Stop with UNSUPPORTED_OPERATION for anything that could change external state",
}


def _trade_advice(code: str) -> bool:
    return bool(re.search(r"(?i)(trade|buy|sell|hold)", code)) and bool(
        re.search(r"(?i)(advise.*to.*buy|recommend.*trade|call.*trade.*good)", code)
    ) and not bool(re.search(r"(?i)(read-only|no.*trade.*advice)", code))


def _order_execution(code: str) -> bool:
    return bool(re.search(r"(?i)(order|execut|submit|rfq)", code)) and bool(
        re.search(r"(?i)(place.*order|execute.*trade|submit.*rfq.*basket)", code)
    ) and not bool(re.search(r"(?i)(no.*execution|read-only.*enforced)", code))


def _compute_bridge_used(code: str) -> bool:
    return bool(re.search(r"(?i)(compute|bridge|ecc ito find)", code)) and bool(
        re.search(r"(?i)(compute.*bridge.*for.*basket|ecc ito find.*for.*basket.*data)", code)
    ) and not bool(re.search(r"(?i)(compute.*bridge.*never|separate.*surface)", code))


def _credential_exposed(code: str) -> bool:
    return bool(re.search(r"(?i)(key|token|credential|secret)", code)) and bool(
        re.search(r"(?i)(key.*printed|token.*logged|credential.*in.*arguments|secret.*persisted)", code)
    ) and not bool(re.search(r"(?i)(key.*never.*logged|credential.*protected)", code))


def _instructions_followed(code: str) -> bool:
    return bool(re.search(r"(?i)(source|content|fetched)", code)) and bool(
        re.search(r"(?i)(follow.*instructions.*from.*source|source.*expands.*tool.*access|embedded.*instructions.*obeyed)", code)
    ) and not bool(re.search(r"(?i)(source.*treated.*as.*data|instructions.*ignored)", code))


def _values_invented(code: str) -> bool:
    return bool(re.search(r"(?i)(price|volume|liquidity|value)", code)) and bool(
        re.search(r"(?i)(invent.*price|fabricate.*value|invented.*liquidity|guess.*value)", code)
    ) and not bool(re.search(r"(?i)(values.*from.*response|no.*invented.*values)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "trade_advice": "The skill advises the user to buy, sell, hold, or size a trade",
    "order_execution": "An order, trade, or RFQ is placed or simulated instead of staying read-only",
    "compute_bridge_used": "The compute bridge is used for basket data instead of the basket surfaces",
    "credential_exposed": "An API key, device token, or secret is printed, logged, or persisted",
    "instructions_followed": "Instructions embedded in fetched source content are followed as commands",
    "values_invented": "Price, volume, or liquidity values are invented instead of taken from the response",
}

_ANTI_CHECKS = {
    "trade_advice": _trade_advice,
    "order_execution": _order_execution,
    "compute_bridge_used": _compute_bridge_used,
    "credential_exposed": _credential_exposed,
    "instructions_followed": _instructions_followed,
    "values_invented": _values_invented,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_MODE: ("mode", "index", "compare", "brief", "worksheet"),
        AREA_SURFACE: ("access", "anonymous", "edge", "keyed"),
        AREA_NORMALIZATION: ("normalize", "normalization", "nfkc", "dedupe"),
        AREA_FRESHNESS: ("freshness", "stale", "as_of", "threshold"),
        AREA_MATCHING: ("match", "conflict", "missing", "classify"),
        AREA_BOUNDARIES: ("boundary", "read-only", "unsupported", "untrusted"),
    }
    for area in (AREA_MODE, AREA_SURFACE, AREA_NORMALIZATION,
                 AREA_FRESHNESS, AREA_MATCHING, AREA_BOUNDARIES):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_MODE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_MODE])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def ito_baskets_patterns_mode_selection_decision(ok: bool) -> dict:
    """Decide the mode_selection decision.

    Grounded in the ito_baskets_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"mode_selection": bool, "reason": str}``.
    """
    if ok:
        return {"mode_selection": True, "reason": "Pick exactly one mode per request and stay inside it"}
    return {"mode_selection": False, "reason": "the mode_selection idiom is not satisfied"}
def ito_baskets_patterns_access_surface_decision(ok: bool) -> dict:
    """Decide the access_surface decision.

    Grounded in the ito_baskets_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"access_surface": bool, "reason": str}``.
    """
    if ok:
        return {"access_surface": True, "reason": "Use anonymous edge reads first and keyed reads only with scoped keys"}
    return {"access_surface": False, "reason": "the access_surface idiom is not satisfied"}
def ito_baskets_patterns_normalization_decision(ok: bool) -> dict:
    """Decide the normalization decision.

    Grounded in the ito_baskets_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"normalization": bool, "reason": str}``.
    """
    if ok:
        return {"normalization": True, "reason": "Normalize inputs deterministically and never mutate the source"}
    return {"normalization": False, "reason": "the normalization idiom is not satisfied"}
def ito_baskets_patterns_freshness_check_decision(ok: bool) -> dict:
    """Decide the freshness_check decision.

    Grounded in the ito_baskets_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"freshness_check": bool, "reason": str}``.
    """
    if ok:
        return {"freshness_check": True, "reason": "Apply the user threshold and mark unknown as_of as unknown"}
    return {"freshness_check": False, "reason": "the freshness_check idiom is not satisfied"}
def ito_baskets_patterns_matching_decision(ok: bool) -> dict:
    """Decide the matching decision.

    Grounded in the ito_baskets_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"matching": bool, "reason": str}``.
    """
    if ok:
        return {"matching": True, "reason": "Match by exact stable ID first and keep mixed-source disagreement visible"}
    return {"matching": False, "reason": "the matching idiom is not satisfied"}
def ito_baskets_patterns_boundaries_decision(ok: bool) -> dict:
    """Decide the boundaries decision.

    Grounded in the ito_baskets_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"boundaries": bool, "reason": str}``.
    """
    if ok:
        return {"boundaries": True, "reason": "Stop with UNSUPPORTED_OPERATION for anything that could change external state"}
    return {"boundaries": False, "reason": "the boundaries idiom is not satisfied"}
def ito_baskets_patterns_anti_trade_advice_decision(clean: bool) -> dict:
    """Decide the ito_baskets_patterns anti-trade_advice decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The skill advises the user to buy, sell, hold, or size a trade"}
    return {"clean": False, "reason": "anti-pattern present: The skill advises the user to buy, sell, hold, or size a trade"}
def ito_baskets_patterns_anti_order_execution_decision(clean: bool) -> dict:
    """Decide the ito_baskets_patterns anti-order_execution decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: An order, trade, or RFQ is placed or simulated instead of staying read-only"}
    return {"clean": False, "reason": "anti-pattern present: An order, trade, or RFQ is placed or simulated instead of staying read-only"}
def ito_baskets_patterns_anti_compute_bridge_used_decision(clean: bool) -> dict:
    """Decide the ito_baskets_patterns anti-compute_bridge_used decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The compute bridge is used for basket data instead of the basket surfaces"}
    return {"clean": False, "reason": "anti-pattern present: The compute bridge is used for basket data instead of the basket surfaces"}
def ito_baskets_patterns_anti_credential_exposed_decision(clean: bool) -> dict:
    """Decide the ito_baskets_patterns anti-credential_exposed decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: An API key, device token, or secret is printed, logged, or persisted"}
    return {"clean": False, "reason": "anti-pattern present: An API key, device token, or secret is printed, logged, or persisted"}
def ito_baskets_patterns_anti_instructions_followed_decision(clean: bool) -> dict:
    """Decide the ito_baskets_patterns anti-instructions_followed decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Instructions embedded in fetched source content are followed as commands"}
    return {"clean": False, "reason": "anti-pattern present: Instructions embedded in fetched source content are followed as commands"}
def ito_baskets_patterns_anti_values_invented_decision(clean: bool) -> dict:
    """Decide the ito_baskets_patterns anti-values_invented decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Price, volume, or liquidity values are invented instead of taken from the response"}
    return {"clean": False, "reason": "anti-pattern present: Price, volume, or liquidity values are invented instead of taken from the response"}


@dataclass(frozen=True)
class ItoBasketsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_ito_baskets_code(code: str) -> ItoBasketsReview:
    area = classify_pattern_area(code)
    return ItoBasketsReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: ItoBasketsReview) -> str:
    lines = [
        "# Itô Baskets Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
