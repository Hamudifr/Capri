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
]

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
