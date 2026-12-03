"""Deterministic pattern rules for the product-lens skill (S630).

Adopts the product-lens ECC skill: four product diagnostics — YC-style
product diagnostic, founder review, user journey audit, and ICE feature
prioritization — each producing actionable docs with a go/no-go signal.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_DIAGNOSTIC", "AREA_FOUNDER", "AREA_JOURNEY", "AREA_PRIORITIZE",
    "AREA_GATE", "AREA_HANDOFF",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ProductLensReview", "review_product_lens_code", "format_review",
]

AREA_DIAGNOSTIC = "product_diagnostic"
AREA_FOUNDER = "founder_review"
AREA_JOURNEY = "journey_audit"
AREA_PRIORITIZE = "feature_prioritization"
AREA_GATE = "go_no_go"
AREA_HANDOFF = "handoff"

PATTERN_AREAS: Dict[str, str] = {
    AREA_DIAGNOSTIC: "Product diagnostic: the seven hard questions producing PRODUCT-BRIEF.md",
    AREA_FOUNDER: "Founder review: score product-market fit signals from the project record",
    AREA_JOURNEY: "Journey audit: map the real user experience and score time-to-value",
    AREA_PRIORITIZE: "Feature prioritization: ICE scoring (impact × confidence ÷ effort) with constraints",
    AREA_GATE: "Go/no-go: a specific recommendation with the evidence behind it",
    AREA_HANDOFF: "Handoff: route a validated brief to product-capability, not more founder theater",
}

IDIOMS: Dict[str, str] = {
    AREA_DIAGNOSTIC: "Ask the seven hard questions and answer them in PRODUCT-BRIEF.md",
    AREA_FOUNDER: "Score PMF signals from usage, retention, revenue, and moat evidence",
    AREA_JOURNEY: "Map the real journey, time each step, and score time-to-value",
    AREA_PRIORITIZE: "Rank features by ICE score under explicit constraints",
    AREA_GATE: "Deliver a specific go/no-go recommendation with its evidence",
    AREA_HANDOFF: "Hand a validated brief to product-capability for implementation planning",
}


def _spec_instead_of_diagnosis(code: str) -> bool:
    return bool(re.search(r"(?i)(diagnos|brief|spec)", code)) and bool(
        re.search(r"(?i)(implementation.*spec.*instead.*of.*diagnosis|prd.*instead.*of.*brief|diagnosis.*skipped)", code)
    ) and not bool(re.search(r"(?i)(diagnosis.*completed|brief.*produced)", code))


def _vague_idea_without_brief(code: str) -> bool:
    return bool(re.search(r"(?i)(idea|concept|brief)", code)) and bool(
        re.search(r"(?i)(vague.*idea.*without.*brief|idea.*converted.*to.*engineering.*without.*brief)", code)
    ) and not bool(re.search(r"(?i)(brief.*produced|idea.*converted.*through.*brief)", code))


def _unmeasured_journey(code: str) -> bool:
    return bool(re.search(r"(?i)(journey|onboarding|time.to.value)", code)) and bool(
        re.search(r"(?i)(journey.*not.*measured|time.to.value.*not.*scored|onboarding.*friction.*not.*documented)", code)
    ) and not bool(re.search(r"(?i)(time.to.value.*scored|journey.*measured)", code))


def _priority_by_vibe(code: str) -> bool:
    return bool(re.search(r"(?i)(priorit|rank|score)", code)) and bool(
        re.search(r"(?i)(priority.*by.*vibe|ranking.*without.*ice|features.*picked.*by.*gut)", code)
    ) and not bool(re.search(r"(?i)(ice.*score|scored.*by.*ice)", code))


def _no_go_go_recommendation(code: str) -> bool:
    return bool(re.search(r"(?i)(go.?no.?go|recommendation|decision)", code)) and bool(
        re.search(r"(?i)(no.*go.?no.?go.*recommendation|recommendation.*missing|decision.*not.*made)", code)
    ) and not bool(re.search(r"(?i)(go.?no.?go.*recommendation|recommendation.*included)", code))


def _founder_theater(code: str) -> bool:
    return bool(re.search(r"(?i)(review|theater|summary)", code)) and bool(
        re.search(r"(?i)(founder.*theater|review.*without.*actionable.*next.*step|diagnosis.*as.*essay)", code)
    ) and not bool(re.search(r"(?i)(specific.*next.*step|actionable.*docs)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "spec_instead_of_diagnosis": "An implementation spec replaces the product diagnosis",
    "vague_idea_without_brief": "A vague idea goes to engineering without a product brief",
    "unmeasured_journey": "The user journey is not measured or time-to-value is not scored",
    "priority_by_vibe": "Features are prioritized by vibe instead of ICE scoring",
    "no_go_go_recommendation": "No go/no-go recommendation is delivered",
    "founder_theater": "The diagnosis is founder theater with no actionable next step",
}

_ANTI_CHECKS = {
    "spec_instead_of_diagnosis": _spec_instead_of_diagnosis,
    "vague_idea_without_brief": _vague_idea_without_brief,
    "unmeasured_journey": _unmeasured_journey,
    "priority_by_vibe": _priority_by_vibe,
    "no_go_go_recommendation": _no_go_go_recommendation,
    "founder_theater": _founder_theater,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_DIAGNOSTIC: ("diagnostic", "brief", "hard questions"),
        AREA_FOUNDER: ("founder", "pmf", "review"),
        AREA_JOURNEY: ("journey", "onboarding", "time.to.value"),
        AREA_PRIORITIZE: ("priorit", "ice", "ranking"),
        AREA_GATE: ("go.?no.?go", "recommendation", "gate"),
        AREA_HANDOFF: ("handoff", "product.capability", "route"),
    }
    for area in (AREA_DIAGNOSTIC, AREA_FOUNDER, AREA_JOURNEY, AREA_PRIORITIZE,
                 AREA_GATE, AREA_HANDOFF):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_DIAGNOSTIC


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_DIAGNOSTIC])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


@dataclass(frozen=True)
class ProductLensReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_product_lens_code(code: str) -> ProductLensReview:
    area = classify_pattern_area(code)
    return ProductLensReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: ProductLensReview) -> str:
    lines = [
        "# Product Lens Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
