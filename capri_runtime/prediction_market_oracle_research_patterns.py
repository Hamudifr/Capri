"""Deterministic pattern rules for the prediction-market-oracle-research skill (S629).

Adopts the prediction-market-oracle-research ECC skill: evaluating
prediction markets as data sources or oracle signals — guardrails,
workflow, signal quality, comparison, and integration recommendations
without investment advice.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_GUARDRAILS", "AREA_WORKFLOW", "AREA_DISCOVERY", "AREA_QUALITY",
    "AREA_COMPARISON", "AREA_RECOMMENDATION",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "PredictionMarketOracleResearchReview",
    "review_prediction_market_oracle_research_code", "format_review",
]

AREA_GUARDRAILS = "guardrails"
AREA_WORKFLOW = "workflow_definition"
AREA_DISCOVERY = "market_discovery"
AREA_QUALITY = "signal_quality"
AREA_COMPARISON = "comparison"
AREA_RECOMMENDATION = "integration_recommendation"

PATTERN_AREAS: Dict[str, str] = {
    AREA_GUARDRAILS: "Guardrails: no investment advice, mechanics separated from signal, manipulation flagged",
    AREA_WORKFLOW: "Workflow definition: define the decision the signal is meant to inform first",
    AREA_DISCOVERY: "Market discovery: find relevant markets and record implied probabilities with sources",
    AREA_QUALITY: "Signal quality: evaluate liquidity, spread, market age, and resolution authority",
    AREA_COMPARISON: "Comparison: compare against non-market sources such as filings, news, and internal KPIs",
    AREA_RECOMMENDATION: "Integration recommendation: recommend usable, weak, or unsuitable with caveats",
}

IDIOMS: Dict[str, str] = {
    AREA_GUARDRAILS: "Treat market prices as signals, not truth, and flag manipulation and thin liquidity",
    AREA_WORKFLOW: "Define the decision the signal informs before collecting markets",
    AREA_DISCOVERY: "Record market-implied probabilities with timestamps and source links",
    AREA_QUALITY: "Evaluate liquidity, spread, market age, and resolution authority",
    AREA_COMPARISON: "Compare market signals against independent non-market sources",
    AREA_RECOMMENDATION: "Recommend usable, weak, or unsuitable with explicit caveats",
}


def _price_as_truth(code: str) -> bool:
    return bool(re.search(r"(?i)(price|probability|truth)", code)) and bool(
        re.search(r"(?i)(price.*treated.*as.*truth|probability.*as.*objective.*truth|price.*as.*fact)", code)
    ) and not bool(re.search(r"(?i)(price.*as.*signal|probability.*as.*input)", code))


def _investment_advice(code: str) -> bool:
    return bool(re.search(r"(?i)(advice|recommend|trade|invest)", code)) and bool(
        re.search(r"(?i)(investment.*advice.*given|trading.*recommendation|advise.*to.*trade)", code)
    ) and not bool(re.search(r"(?i)(no.*investment.*advice|informational.*only)", code))


def _mechanics_as_signal(code: str) -> bool:
    return bool(re.search(r"(?i)(mechanic|liquidity|incentive|resolution)", code)) and bool(
        re.search(r"(?i)(mechanics.*as.*signal|venue.*mechanics.*not.*separated|liquidity.*as.*implied.*signal)", code)
    ) and not bool(re.search(r"(?i)(mechanics.*separated|venue.*mechanics.*separated)", code))


def _stale_market_ignored(code: str) -> bool:
    return bool(re.search(r"(?i)(market|stale|age)", code)) and bool(
        re.search(r"(?i)(stale.*market.*ignored|market.*age.*not.*checked|old.*market.*used)", code)
    ) and not bool(re.search(r"(?i)(market.*age.*checked|stale.*flagged)", code))


def _manipulation_unflagged(code: str) -> bool:
    return bool(re.search(r"(?i)(manipulation|thin.?liquidity|ambiguous)", code)) and bool(
        re.search(r"(?i)(manipulation.*not.*flagged|thin.*liquidity.*ignored|ambiguous.*outcome.*ignored)", code)
    ) and not bool(re.search(r"(?i)(manipulation.*flagged|thin.*liquidity.*called.*out)", code))


def _advice_without_disclaimer(code: str) -> bool:
    return bool(re.search(r"(?i)(advice|recommend|signal)", code)) and bool(
        re.search(r"(?i)(advice.*without.*disclaimer|recommendation.*without.*caveat|signal.*without.*not.*advice)", code)
    ) and not bool(re.search(r"(?i)(disclaimer.*included|not.*investment.*advice.*stated)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "price_as_truth": "Market prices are treated as objective truth",
    "investment_advice": "Investment advice or trading recommendations are given",
    "mechanics_as_signal": "Venue mechanics and liquidity are not separated from the implied signal",
    "stale_market_ignored": "Stale markets are used without flagging their age",
    "manipulation_unflagged": "Manipulation, thin liquidity, or ambiguous outcomes are not flagged",
    "advice_without_disclaimer": "Recommendations ship without the informational-only disclaimer",
}

_ANTI_CHECKS = {
    "price_as_truth": _price_as_truth,
    "investment_advice": _investment_advice,
    "mechanics_as_signal": _mechanics_as_signal,
    "stale_market_ignored": _stale_market_ignored,
    "manipulation_unflagged": _manipulation_unflagged,
    "advice_without_disclaimer": _advice_without_disclaimer,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_GUARDRAILS: ("guardrail", "advice", "manipulation"),
        AREA_WORKFLOW: ("workflow", "decision", "define"),
        AREA_DISCOVERY: ("discovery", "market", "find", "record"),
        AREA_QUALITY: ("quality", "liquidity", "spread", "resolution"),
        AREA_COMPARISON: ("comparison", "compare", "non-market"),
        AREA_RECOMMENDATION: ("recommendation", "integration", "usable", "unsuitable"),
    }
    for area in (AREA_GUARDRAILS, AREA_WORKFLOW, AREA_DISCOVERY, AREA_QUALITY,
                 AREA_COMPARISON, AREA_RECOMMENDATION):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_GUARDRAILS


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_GUARDRAILS])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


@dataclass(frozen=True)
class PredictionMarketOracleResearchReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_prediction_market_oracle_research_code(code: str) -> PredictionMarketOracleResearchReview:
    area = classify_pattern_area(code)
    return PredictionMarketOracleResearchReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: PredictionMarketOracleResearchReview) -> str:
    lines = [
        "# Prediction Market Oracle Research Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
