"""Prediction Market Risk Review patterns core (S718).

Deterministic, stdlib-only model of ECC's `prediction-market-risk-review` skill: Review prediction-market, basket, oracle, and trading-agent workflows for compliance, safety, data-quality, privacy, and execution risk The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (advice_leak, venue_bypass, mixed_sources, key_exposure, data_minimization, execution_without_approval);
* ``PredictionMarketRiskReviewReview`` / ``review_prediction_market_risk_review_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_ADVICE", "AREA_VENUE", "AREA_DATA", "AREA_SECURITY", "AREA_PRIVACY", "AREA_GATING",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "PredictionMarketRiskReviewReview", "review_prediction_market_risk_review_code", "format_review",
]

AREA_ADVICE = "advice_boundary"
AREA_VENUE = "venue_boundary"
AREA_DATA = "data_quality"
AREA_SECURITY = "security_boundary"
AREA_PRIVACY = "privacy_boundary"
AREA_GATING = "execution_gating"

PATTERN_AREAS: Dict[str, str] = {
    AREA_ADVICE: 'Advice boundary: keep output informational and remove buy, sell, hold, or size recommendations',
    AREA_VENUE: 'Venue boundary: identify venue terms, geography restrictions, account limits, and API rules',
    AREA_DATA: 'Data quality: check liquidity, spreads, resolution rules, stale prices, and source timestamps',
    AREA_SECURITY: 'Security boundary: keep keys and secrets out of logs and use read-only scopes',
    AREA_PRIVACY: 'Privacy boundary: minimize portfolio and financial data and redact private sources',
    AREA_GATING: 'Execution gating: require circuit breakers, spend limits, dry runs, and approval before execution',
}

IDIOMS: Dict[str, str] = {
    AREA_ADVICE: 'Keep output informational and remove buy sell hold or size recommendations',
    AREA_VENUE: 'Identify venue terms geography restrictions account limits and API rules before proceeding',
    AREA_DATA: 'Separate public venue data from gated data and check liquidity spreads and timestamps',
    AREA_SECURITY: 'Keep API keys out of logs and default to read-only scopes',
    AREA_PRIVACY: 'Minimize portfolio and financial data and redact private sources in public artifacts',
    AREA_GATING: 'Require circuit breakers spend limits dry runs and explicit approval before execution',
}

ANTI_PATTERNS: Dict[str, str] = {
    'advice_leak': 'Buy sell or hold recommendations in output',
    'venue_bypass': 'Bypassing venue restrictions',
    'mixed_sources': 'Mixing public and private sources',
    'key_exposure': 'Secrets or keys exposed',
    'data_minimization': 'Excessive portfolio data retained',
    'execution_without_approval': 'Execution without approval gates',
}

def _check_advice_leak(code: str) -> bool:
    if not re.search(r"buy\ sell\ hold\ or\ size\ recommendations\ included\ in\ the\ output", code, re.IGNORECASE):
        return False
    return not re.search(r"\boutput\ kept\ informational\ without\ recommendations\b", code, re.IGNORECASE)

def _check_venue_bypass(code: str) -> bool:
    if not re.search(r"venue\ restrictions\ or\ rate\ limits\ bypassed", code, re.IGNORECASE):
        return False
    return not re.search(r"\bvenue\ restrictions\ and\ rate\ limits\ respected\b", code, re.IGNORECASE)

def _check_mixed_sources(code: str) -> bool:
    if not re.search(r"public\ and\ private\ data\ sources\ mixed\ without\ labels", code, re.IGNORECASE):
        return False
    return not re.search(r"\bpublic\ and\ private\ data\ sources\ labeled\ separately\b", code, re.IGNORECASE)

def _check_key_exposure(code: str) -> bool:
    if not re.search(r"private\ keys\ or\ api\ keys\ stored\ or\ logged\ in\ plaintext", code, re.IGNORECASE):
        return False
    return not re.search(r"\bkeys\ kept\ out\ of\ logs\ with\ read-only\ scopes\b", code, re.IGNORECASE)

def _check_data_minimization(code: str) -> bool:
    if not re.search(r"excessive\ portfolio\ and\ financial\ data\ retained\ without\ minimization", code, re.IGNORECASE):
        return False
    return not re.search(r"\bportfolio\ and\ financial\ data\ minimized\ to\ needed\ fields\b", code, re.IGNORECASE)

def _check_execution_without_approval(code: str) -> bool:
    if not re.search(r"execution\ capability\ added\ without\ circuit\ breakers\ or\ approval", code, re.IGNORECASE):
        return False
    return not re.search(r"\bexecution\ gated\ by\ circuit\ breakers\ and\ explicit\ approval\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'advice_leak': _check_advice_leak,
    'venue_bypass': _check_venue_bypass,
    'mixed_sources': _check_mixed_sources,
    'key_exposure': _check_key_exposure,
    'data_minimization': _check_data_minimization,
    'execution_without_approval': _check_execution_without_approval
}

_CLASSIFY_SIGNALS = {
    AREA_ADVICE: ['advice boundary', 'buy or sell', 'sell recommendations'],
    AREA_VENUE: ['venue boundary', 'venue terms', 'venue restrictions'],
    AREA_DATA: ['data quality', 'resolution rules', 'stale prices'],
    AREA_SECURITY: ['security boundary', 'private keys', 'read-only scopes'],
    AREA_PRIVACY: ['privacy boundary', 'portfolio data', 'redacts private'],
    AREA_GATING: ['execution gating', 'circuit breakers', 'dry runs'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_ADVICE, AREA_VENUE, AREA_DATA, AREA_SECURITY, AREA_PRIVACY, AREA_GATING):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_ADVICE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_ADVICE])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class PredictionMarketRiskReviewReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_prediction_market_risk_review_code(code: str) -> PredictionMarketRiskReviewReview:
    area = classify_pattern_area(code)
    return PredictionMarketRiskReviewReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: PredictionMarketRiskReviewReview) -> str:
    lines = ["# Prediction Market Risk Review Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
