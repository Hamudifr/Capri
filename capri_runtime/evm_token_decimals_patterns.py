"""EVM Token Decimals patterns core (S681).

Deterministic, stdlib-only model of ECC's `evm-token-decimals` skill: Preventing silent decimal mismatch bugs across EVM chains through runtime decimal lookup, chain-aware caching, bridged-token precision, and safe normalization The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (hardcoded_decimals, wrong_decimals, integer_math, uncached_lookup, silent_default, bridge_drift);
* ``EVMTokenDecimalsReview`` / ``review_evm_token_decimals_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_LOOKUP", "AREA_CACHE", "AREA_MATH", "AREA_BRIDGED", "AREA_NORMALIZE", "AREA_DEFENSIVE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "EVMTokenDecimalsReview", "review_evm_token_decimals_code", "format_review",
]

AREA_LOOKUP = "runtime_lookup"
AREA_CACHE = "chain_aware_caching"
AREA_MATH = "decimal_math"
AREA_BRIDGED = "bridged_tokens"
AREA_NORMALIZE = "normalization"
AREA_DEFENSIVE = "defensive_handling"

PATTERN_AREAS: Dict[str, str] = {
    AREA_LOOKUP: 'Runtime lookup: query decimals() at runtime instead of hardcoding',
    AREA_CACHE: 'Chain-aware caching: cache by (chain_id, token_address) pair',
    AREA_MATH: 'Decimal math: use Decimal for value calculations, not float or integer',
    AREA_BRIDGED: 'Bridged tokens: handle precision drift across bridges',
    AREA_NORMALIZE: 'Normalization: safely normalize amounts across different decimals',
    AREA_DEFENSIVE: 'Defensive handling: catch reverts, log warnings, and use safe defaults',
}

IDIOMS: Dict[str, str] = {
    AREA_LOOKUP: 'Query decimals at runtime for every token',
    AREA_CACHE: 'Cache decimals by chain and token address',
    AREA_MATH: 'Use Decimal for all token value calculations',
    AREA_BRIDGED: 'Handle bridged token precision drift explicitly',
    AREA_NORMALIZE: 'Normalize amounts to a common decimal before comparison',
    AREA_DEFENSIVE: 'Catch decimals reverts and log warnings before defaulting',
}

ANTI_PATTERNS: Dict[str, str] = {
    'hardcoded_decimals': 'Hardcode decimals instead of runtime lookup',
    'wrong_decimals': 'Assume same decimals across chains',
    'integer_math': 'Use integer or float math for token values',
    'uncached_lookup': 'No caching for repeated decimal lookups',
    'silent_default': 'Silently default decimals without logging',
    'bridge_drift': 'Ignore bridged token precision drift',
}

def _check_hardcoded_decimals(code: str) -> bool:
    if not re.search(r"decimals\ hardcoded\ instead\ of\ queried\ at\ runtime", code, re.IGNORECASE):
        return False
    return not re.search(r"\bdecimals\ queried\ at\ runtime\ for\ every\ token\b", code, re.IGNORECASE)

def _check_wrong_decimals(code: str) -> bool:
    if not re.search(r"same\ decimals\ assumed\ across\ all\ chains\ for\ a\ symbol", code, re.IGNORECASE):
        return False
    return not re.search(r"\bdecimals\ looked\ up\ per\ chain\ and\ token\ address\b", code, re.IGNORECASE)

def _check_integer_math(code: str) -> bool:
    if not re.search(r"integer\ or\ float\ math\ used\ for\ token\ value\ calculations", code, re.IGNORECASE):
        return False
    return not re.search(r"\bdecimal\ arithmetic\ used\ for\ all\ token\ value\ calculations\b", code, re.IGNORECASE)

def _check_uncached_lookup(code: str) -> bool:
    if not re.search(r"repeated\ decimal\ lookups\ without\ caching", code, re.IGNORECASE):
        return False
    return not re.search(r"\bdecimals\ cached\ by\ chain\ and\ token\ address\b", code, re.IGNORECASE)

def _check_silent_default(code: str) -> bool:
    if not re.search(r"decimals\ silently\ defaulted\ without\ logging\ a\ warning", code, re.IGNORECASE):
        return False
    return not re.search(r"\bdecimal\ defaults\ logged\ with\ a\ warning\ before\ use\b", code, re.IGNORECASE)

def _check_bridge_drift(code: str) -> bool:
    if not re.search(r"bridged\ token\ precision\ drift\ ignored\ during\ normalization", code, re.IGNORECASE):
        return False
    return not re.search(r"\bbridged\ token\ precision\ drift\ handled\ during\ normalization\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'hardcoded_decimals': _check_hardcoded_decimals,
    'wrong_decimals': _check_wrong_decimals,
    'integer_math': _check_integer_math,
    'uncached_lookup': _check_uncached_lookup,
    'silent_default': _check_silent_default,
    'bridge_drift': _check_bridge_drift
}

_CLASSIFY_SIGNALS = {
    AREA_LOOKUP: ['runtime lookup', 'query decimals', 'decimals at runtime', 'runtime decimal'],
    AREA_CACHE: ['chain-aware caching', 'cache by chain', 'token address caching', 'caching decimals'],
    AREA_MATH: ['decimal math', 'decimal arithmetic', 'token value calculations', 'decimal for values'],
    AREA_BRIDGED: ['bridged tokens', 'precision drift', 'bridged assets', 'bridge precision'],
    AREA_NORMALIZE: ['normalization', 'normalize amounts', 'common decimal', 'amount comparison'],
    AREA_DEFENSIVE: ['defensive handling', 'catch reverts', 'log warnings', 'safe defaults'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_LOOKUP, AREA_CACHE, AREA_MATH, AREA_BRIDGED, AREA_NORMALIZE, AREA_DEFENSIVE):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_LOOKUP


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_LOOKUP])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class EVMTokenDecimalsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_evm_token_decimals_code(code: str) -> EVMTokenDecimalsReview:
    area = classify_pattern_area(code)
    return EVMTokenDecimalsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: EVMTokenDecimalsReview) -> str:
    lines = ["# EVM Token Decimals Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
