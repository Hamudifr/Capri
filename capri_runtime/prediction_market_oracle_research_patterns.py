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
"prediction_market_oracle_research_patterns_guardrails_decision", "prediction_market_oracle_research_patterns_workflow_definition_decision", "prediction_market_oracle_research_patterns_market_discovery_decision", "prediction_market_oracle_research_patterns_signal_quality_decision", "prediction_market_oracle_research_patterns_comparison_decision", "prediction_market_oracle_research_patterns_integration_recommendation_decision", "prediction_market_oracle_research_patterns_anti_price_as_truth_decision", "prediction_market_oracle_research_patterns_anti_investment_advice_decision", "prediction_market_oracle_research_patterns_anti_mechanics_as_signal_decision", "prediction_market_oracle_research_patterns_anti_stale_market_ignored_decision", "prediction_market_oracle_research_patterns_anti_manipulation_unflagged_decision", "prediction_market_oracle_research_patterns_anti_advice_without_disclaimer_decision", ]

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


def prediction_market_oracle_research_patterns_guardrails_decision(ok: bool) -> dict:
    """Decide the guardrails decision.

    Grounded in the prediction_market_oracle_research_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"guardrails": bool, "reason": str}``.
    """
    if ok:
        return {"guardrails": True, "reason": "Treat market prices as signals, not truth, and flag manipulation and thin liquidity"}
    return {"guardrails": False, "reason": "the guardrails idiom is not satisfied"}
def prediction_market_oracle_research_patterns_workflow_definition_decision(ok: bool) -> dict:
    """Decide the workflow_definition decision.

    Grounded in the prediction_market_oracle_research_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"workflow_definition": bool, "reason": str}``.
    """
    if ok:
        return {"workflow_definition": True, "reason": "Define the decision the signal informs before collecting markets"}
    return {"workflow_definition": False, "reason": "the workflow_definition idiom is not satisfied"}
def prediction_market_oracle_research_patterns_market_discovery_decision(ok: bool) -> dict:
    """Decide the market_discovery decision.

    Grounded in the prediction_market_oracle_research_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"market_discovery": bool, "reason": str}``.
    """
    if ok:
        return {"market_discovery": True, "reason": "Record market-implied probabilities with timestamps and source links"}
    return {"market_discovery": False, "reason": "the market_discovery idiom is not satisfied"}
def prediction_market_oracle_research_patterns_signal_quality_decision(ok: bool) -> dict:
    """Decide the signal_quality decision.

    Grounded in the prediction_market_oracle_research_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"signal_quality": bool, "reason": str}``.
    """
    if ok:
        return {"signal_quality": True, "reason": "Evaluate liquidity, spread, market age, and resolution authority"}
    return {"signal_quality": False, "reason": "the signal_quality idiom is not satisfied"}
def prediction_market_oracle_research_patterns_comparison_decision(ok: bool) -> dict:
    """Decide the comparison decision.

    Grounded in the prediction_market_oracle_research_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"comparison": bool, "reason": str}``.
    """
    if ok:
        return {"comparison": True, "reason": "Compare market signals against independent non-market sources"}
    return {"comparison": False, "reason": "the comparison idiom is not satisfied"}
def prediction_market_oracle_research_patterns_integration_recommendation_decision(ok: bool) -> dict:
    """Decide the integration_recommendation decision.

    Grounded in the prediction_market_oracle_research_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"integration_recommendation": bool, "reason": str}``.
    """
    if ok:
        return {"integration_recommendation": True, "reason": "Recommend usable, weak, or unsuitable with explicit caveats"}
    return {"integration_recommendation": False, "reason": "the integration_recommendation idiom is not satisfied"}
def prediction_market_oracle_research_patterns_anti_price_as_truth_decision(clean: bool) -> dict:
    """Decide the prediction_market_oracle_research_patterns anti-price_as_truth decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Market prices are treated as objective truth"}
    return {"clean": False, "reason": "anti-pattern present: Market prices are treated as objective truth"}
def prediction_market_oracle_research_patterns_anti_investment_advice_decision(clean: bool) -> dict:
    """Decide the prediction_market_oracle_research_patterns anti-investment_advice decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Investment advice or trading recommendations are given"}
    return {"clean": False, "reason": "anti-pattern present: Investment advice or trading recommendations are given"}
def prediction_market_oracle_research_patterns_anti_mechanics_as_signal_decision(clean: bool) -> dict:
    """Decide the prediction_market_oracle_research_patterns anti-mechanics_as_signal decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Venue mechanics and liquidity are not separated from the implied signal"}
    return {"clean": False, "reason": "anti-pattern present: Venue mechanics and liquidity are not separated from the implied signal"}
def prediction_market_oracle_research_patterns_anti_stale_market_ignored_decision(clean: bool) -> dict:
    """Decide the prediction_market_oracle_research_patterns anti-stale_market_ignored decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Stale markets are used without flagging their age"}
    return {"clean": False, "reason": "anti-pattern present: Stale markets are used without flagging their age"}
def prediction_market_oracle_research_patterns_anti_manipulation_unflagged_decision(clean: bool) -> dict:
    """Decide the prediction_market_oracle_research_patterns anti-manipulation_unflagged decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Manipulation, thin liquidity, or ambiguous outcomes are not flagged"}
    return {"clean": False, "reason": "anti-pattern present: Manipulation, thin liquidity, or ambiguous outcomes are not flagged"}
def prediction_market_oracle_research_patterns_anti_advice_without_disclaimer_decision(clean: bool) -> dict:
    """Decide the prediction_market_oracle_research_patterns anti-advice_without_disclaimer decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Recommendations ship without the informational-only disclaimer"}
    return {"clean": False, "reason": "anti-pattern present: Recommendations ship without the informational-only disclaimer"}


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
