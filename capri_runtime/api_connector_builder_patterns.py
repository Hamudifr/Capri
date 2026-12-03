"""API Connector Builder patterns core (S556).

Deterministic, stdlib-only model of ECC's `api-connector-builder`
skill: API/MCP connector construction workflow — host-matching pattern
analysis, house-style derivation, capability parity, authentication,
parameter mapping, error mapping, and quality-gate checks. The
adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> connector area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (no pattern study, no house style, parity gaps,
  no guardrails, error mapping skipped, no tests);
* ``ApiConnectorBuilderReview`` / ``review_api_connector_builder_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_PATTERN", "AREA_STYLE", "AREA_PARITY", "AREA_AUTH", "AREA_MAP", "AREA_QUALITY",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ApiConnectorBuilderReview", "review_api_connector_builder_code", "format_review",
]

AREA_PATTERN = "pattern_analysis"
AREA_STYLE = "house_style"
AREA_PARITY = "capability_parity"
AREA_AUTH = "authentication"
AREA_MAP = "parameter_mapping"
AREA_QUALITY = "quality_gates"

PATTERN_AREAS: Dict[str, str] = {
    AREA_PATTERN: "Pattern analysis: study the host repo's existing connectors for the established pattern",
    AREA_STYLE: "House style: derive naming, structure, and behavior from at least two reference connectors",
    AREA_PARITY: "Capability parity: match or document parity against any official SDK or existing connector",
    AREA_AUTH: "Authentication: handle the host auth mechanism without hardcoding secrets",
    AREA_MAP: "Parameter mapping: map host parameters and response fields to the target tool schema",
    AREA_QUALITY: "Quality gates: tests, error handling, docs, and convention checks",
}

IDIOMS: Dict[str, str] = {
    AREA_PATTERN: "Study the host repo's existing connector pattern first",
    AREA_STYLE: "Derive the house style from at least two reference connectors",
    AREA_PARITY: "Match or explicitly document parity with the official SDK",
    AREA_AUTH: "Implement the host auth mechanism without hardcoded secrets",
    AREA_MAP: "Map host parameters and response fields to the tool schema",
    AREA_QUALITY: "Pass the quality gates: tests, errors, docs, and conventions",
}


def _no_pattern_study(code: str) -> bool:
    return bool(re.search(r"(?i)(pattern|host.*repo|connector)", code)) and bool(
        re.search(r"(?i)(no.*pattern.*study|skip.*pattern.*analysis|without.*pattern.*study|no.*host.*repo.*check)", code)
    ) and not bool(re.search(r"(?i)(study.*pattern|pattern.*analysis|host.*repo.*connector)", code))


def _no_house_style(code: str) -> bool:
    return bool(re.search(r"(?i)(house.*style|style)", code)) and bool(
        re.search(r"(?i)(no.*house.*style|skip.*house.*style|house.*style.*omitted|style.*not.*derived)", code)
    ) and not bool(re.search(r"(?i)(derive.*style|house.*style.*derived)", code))


def _parity_gaps(code: str) -> bool:
    return bool(re.search(r"(?i)(parity|sdk|match)", code)) and bool(
        re.search(r"(?i)(parity.*gap|gap.*in.*parity|parity.*not.*documented|undocumented.*parity)", code)
    ) and not bool(re.search(r"(?i)(match.*parity|parity.*documented|parity.*checked)", code))


def _no_guardrails(code: str) -> bool:
    return bool(re.search(r"(?i)(guardrail|guard|limit|guard.?rail)", code)) and bool(
        re.search(r"(?i)(no.*guardrail|guardrail.*omitted|guardrail.*missing)", code)
    ) and not bool(re.search(r"(?i)(with.*guardrail|guardrail.*added|guardrail.*present)", code))


def _error_mapping_skipped(code: str) -> bool:
    return bool(re.search(r"(?i)(error|mapping)", code)) and bool(
        re.search(r"(?i)(error.*mapping.*skipped|skip.*error.*mapping|no.*error.*mapping)", code)
    ) and not bool(re.search(r"(?i)(error.*mapping.*done|error.*mapping.*implemented|map.*error)", code))


def _no_tests(code: str) -> bool:
    return bool(re.search(r"(?i)(test|quality|gate)", code)) and bool(
        re.search(r"(?i)(no.*tests|skip.*tests|test.*omitted|quality.*gate.*skipped)", code)
    ) and not bool(re.search(r"(?i)(with.*tests|test.*suite|quality.*gate.*pass)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "no_pattern_study": "Building a connector without studying the host pattern",
    "no_house_style": "Skipping house-style derivation from reference connectors",
    "parity_gaps": "Accepting undocumented capability-parity gaps",
    "no_guardrails": "Omitting tool guardrails",
    "error_mapping_skipped": "Skipping error mapping",
    "no_tests": "Skipping the test and quality gates",
}
_ANTI_CHECKS = {
    "no_pattern_study": _no_pattern_study,
    "no_house_style": _no_house_style,
    "parity_gaps": _parity_gaps,
    "no_guardrails": _no_guardrails,
    "error_mapping_skipped": _error_mapping_skipped,
    "no_tests": _no_tests,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_PATTERN: ("pattern analysis", "pattern", "host repo", "existing connector"),
        AREA_STYLE: ("house style", "style", "naming", "structure"),
        AREA_PARITY: ("capability parity", "parity", "sdk", "match"),
        AREA_AUTH: ("authentication", "auth", "secret", "token"),
        AREA_MAP: ("parameter mapping", "parameter", "response field", "schema"),
        AREA_QUALITY: ("quality gates", "quality", "tests", "error handling", "docs"),
    }
    for area in (AREA_PATTERN, AREA_STYLE, AREA_PARITY, AREA_AUTH, AREA_MAP, AREA_QUALITY):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_PATTERN


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_PATTERN])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class ApiConnectorBuilderReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_api_connector_builder_code(code: str) -> ApiConnectorBuilderReview:
    area = classify_pattern_area(code)
    return ApiConnectorBuilderReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: ApiConnectorBuilderReview) -> str:
    lines = ["# API Connector Builder Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
