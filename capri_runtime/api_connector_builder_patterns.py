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
"api_connector_builder_patterns_pattern_analysis_decision", "api_connector_builder_patterns_house_style_decision", "api_connector_builder_patterns_capability_parity_decision", "api_connector_builder_patterns_authentication_decision", "api_connector_builder_patterns_parameter_mapping_decision", "api_connector_builder_patterns_quality_gates_decision", "api_connector_builder_patterns_anti_no_pattern_study_decision", "api_connector_builder_patterns_anti_no_house_style_decision", "api_connector_builder_patterns_anti_parity_gaps_decision", "api_connector_builder_patterns_anti_no_guardrails_decision", "api_connector_builder_patterns_anti_error_mapping_skipped_decision", "api_connector_builder_patterns_anti_no_tests_decision", ]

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


def api_connector_builder_patterns_pattern_analysis_decision(ok: bool) -> dict:
    """Decide the pattern_analysis decision.

    Grounded in the api_connector_builder_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"pattern_analysis": bool, "reason": str}``.
    """
    if ok:
        return {"pattern_analysis": True, "reason": "Study the host repo's existing connector pattern first"}
    return {"pattern_analysis": False, "reason": "the pattern_analysis idiom is not satisfied"}
def api_connector_builder_patterns_house_style_decision(ok: bool) -> dict:
    """Decide the house_style decision.

    Grounded in the api_connector_builder_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"house_style": bool, "reason": str}``.
    """
    if ok:
        return {"house_style": True, "reason": "Derive the house style from at least two reference connectors"}
    return {"house_style": False, "reason": "the house_style idiom is not satisfied"}
def api_connector_builder_patterns_capability_parity_decision(ok: bool) -> dict:
    """Decide the capability_parity decision.

    Grounded in the api_connector_builder_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"capability_parity": bool, "reason": str}``.
    """
    if ok:
        return {"capability_parity": True, "reason": "Match or explicitly document parity with the official SDK"}
    return {"capability_parity": False, "reason": "the capability_parity idiom is not satisfied"}
def api_connector_builder_patterns_authentication_decision(ok: bool) -> dict:
    """Decide the authentication decision.

    Grounded in the api_connector_builder_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"authentication": bool, "reason": str}``.
    """
    if ok:
        return {"authentication": True, "reason": "Implement the host auth mechanism without hardcoded secrets"}
    return {"authentication": False, "reason": "the authentication idiom is not satisfied"}
def api_connector_builder_patterns_parameter_mapping_decision(ok: bool) -> dict:
    """Decide the parameter_mapping decision.

    Grounded in the api_connector_builder_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"parameter_mapping": bool, "reason": str}``.
    """
    if ok:
        return {"parameter_mapping": True, "reason": "Map host parameters and response fields to the tool schema"}
    return {"parameter_mapping": False, "reason": "the parameter_mapping idiom is not satisfied"}
def api_connector_builder_patterns_quality_gates_decision(ok: bool) -> dict:
    """Decide the quality_gates decision.

    Grounded in the api_connector_builder_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"quality_gates": bool, "reason": str}``.
    """
    if ok:
        return {"quality_gates": True, "reason": "Pass the quality gates: tests, errors, docs, and conventions"}
    return {"quality_gates": False, "reason": "the quality_gates idiom is not satisfied"}
def api_connector_builder_patterns_anti_no_pattern_study_decision(clean: bool) -> dict:
    """Decide the api_connector_builder_patterns anti-no_pattern_study decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Building a connector without studying the host pattern"}
    return {"clean": False, "reason": "anti-pattern present: Building a connector without studying the host pattern"}
def api_connector_builder_patterns_anti_no_house_style_decision(clean: bool) -> dict:
    """Decide the api_connector_builder_patterns anti-no_house_style decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Skipping house-style derivation from reference connectors"}
    return {"clean": False, "reason": "anti-pattern present: Skipping house-style derivation from reference connectors"}
def api_connector_builder_patterns_anti_parity_gaps_decision(clean: bool) -> dict:
    """Decide the api_connector_builder_patterns anti-parity_gaps decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Accepting undocumented capability-parity gaps"}
    return {"clean": False, "reason": "anti-pattern present: Accepting undocumented capability-parity gaps"}
def api_connector_builder_patterns_anti_no_guardrails_decision(clean: bool) -> dict:
    """Decide the api_connector_builder_patterns anti-no_guardrails decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Omitting tool guardrails"}
    return {"clean": False, "reason": "anti-pattern present: Omitting tool guardrails"}
def api_connector_builder_patterns_anti_error_mapping_skipped_decision(clean: bool) -> dict:
    """Decide the api_connector_builder_patterns anti-error_mapping_skipped decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Skipping error mapping"}
    return {"clean": False, "reason": "anti-pattern present: Skipping error mapping"}
def api_connector_builder_patterns_anti_no_tests_decision(clean: bool) -> dict:
    """Decide the api_connector_builder_patterns anti-no_tests decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Skipping the test and quality gates"}
    return {"clean": False, "reason": "anti-pattern present: Skipping the test and quality gates"}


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
