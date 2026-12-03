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
]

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
