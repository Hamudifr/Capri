"""Search First patterns core (S555).

Deterministic, stdlib-only model of ECC's `search-first` skill: a
research-before-implementation workflow — tool preflight, guidance
selection (adopt, extend, compose, build), search by domain, package
verification, and search-history documentation. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> search area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (code before search, stale memory, skip preflight,
  no tool verification, guidance undocumented, package from memory);
* ``SearchFirstReview`` / ``review_search_first_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_PREFLIGHT", "AREA_GUIDANCE", "AREA_DOMAIN", "AREA_VERIFY", "AREA_HISTORY", "AREA_CASES",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "SearchFirstReview", "review_search_first_code", "format_review",
]

AREA_PREFLIGHT = "tool_preflight"
AREA_GUIDANCE = "guidance_selection"
AREA_DOMAIN = "domain_search"
AREA_VERIFY = "tool_verification"
AREA_HISTORY = "search_history"
AREA_CASES = "guidance_cases"

PATTERN_AREAS: Dict[str, str] = {
    AREA_PREFLIGHT: "Tool preflight: confirm available tools and intent before starting",
    AREA_GUIDANCE: "Guidance selection: adopt, extend, compose, or build a structured solution",
    AREA_DOMAIN: "Domain search: search the domain when facing non-trivial, obscure, or risky problems",
    AREA_VERIFY: "Tool verification: verify new dependencies and APIs against current docs",
    AREA_HISTORY: "Search history: document tool name, query, source, and conclusion",
    AREA_CASES: "Guidance cases: distinguish from recipes, preferences, and constraints",
}

IDIOMS: Dict[str, str] = {
    AREA_PREFLIGHT: "Confirm available tools and the task intent before starting",
    AREA_GUIDANCE: "Select adopt, extend, compose, or build with the decision logic",
    AREA_DOMAIN: "Search the domain for non-trivial, obscure, or risky problems",
    AREA_VERIFY: "Verify new dependencies and APIs against current documentation",
    AREA_HISTORY: "Document tool name, query, source, and conclusion",
    AREA_CASES: "Distinguish structured guidance from recipes and constraints",
}


def _code_before_search(code: str) -> bool:
    return bool(re.search(r"(?i)(code|implement|write)", code)) and bool(
        re.search(r"(?i)(write.*code.*before.*search|implement.*before.*research|code.*before.*search)", code)
    ) and not bool(re.search(r"(?i)(search.*before.*code|research.*before.*implement|research.*first)", code))


def _stale_memory(code: str) -> bool:
    return bool(re.search(r"(?i)(memory|recall|rely.*on.*memory)", code)) and bool(
        re.search(r"(?i)(stale.*memory|rely.*on.*memory.*without.*search|recall.*without.*verify|memory.*without.*check)", code)
    ) and not bool(re.search(r"(?i)(verify.*memory|check.*memory|search.*to.*verify)", code))


def _skip_preflight(code: str) -> bool:
    return bool(re.search(r"(?i)(preflight|tool.*check)", code)) and bool(
        re.search(r"(?i)(skip.*preflight|preflight.*skipped|no.*preflight.*check)", code)
    ) and not bool(re.search(r"(?i)(run.*preflight|preflight.*done|tool.*preflight)", code))


def _no_tool_verification(code: str) -> bool:
    return bool(re.search(r"(?i)(tool|api|dependency)", code)) and bool(
        re.search(r"(?i)(no.*verification.*tool|tool.*without.*verification|verify.*skipped)", code)
    ) and not bool(re.search(r"(?i)(verify.*tool|check.*tool|verified.*tool)", code))


def _guidance_undocumented(code: str) -> bool:
    return bool(re.search(r"(?i)(guidance|recipe)", code)) and bool(
        re.search(r"(?i)(guidance.*undocumented|no.*documentation.*guidance|guidance.*without.*doc)", code)
    ) and not bool(re.search(r"(?i)(document.*guidance|documented.*guidance)", code))


def _package_from_memory(code: str) -> bool:
    return bool(re.search(r"(?i)(package|dependency|npm|pip)", code)) and bool(
        re.search(r"(?i)(package.*from.*memory|dependency.*from.*memory|install.*from.*memory|package.*without.*check)", code)
    ) and not bool(re.search(r"(?i)(verify.*package|check.*package|verify.*dependency)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "code_before_search": "Writing code before researching the domain",
    "stale_memory": "Relying on stale memory instead of searching",
    "skip_preflight": "Skipping the tool preflight",
    "no_tool_verification": "Skipping tool or dependency verification",
    "guidance_undocumented": "Using guidance without documenting it",
    "package_from_memory": "Selecting packages or APIs from memory without checking",
}
_ANTI_CHECKS = {
    "code_before_search": _code_before_search,
    "stale_memory": _stale_memory,
    "skip_preflight": _skip_preflight,
    "no_tool_verification": _no_tool_verification,
    "guidance_undocumented": _guidance_undocumented,
    "package_from_memory": _package_from_memory,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_PREFLIGHT: ("tool preflight", "preflight", "confirm tools", "intent"),
        AREA_GUIDANCE: ("guidance selection", "guidance", "adopt", "extend", "compose", "build"),
        AREA_DOMAIN: ("domain search", "search the domain", "research"),
        AREA_VERIFY: ("tool verification", "verify", "dependency"),
        AREA_HISTORY: ("search history", "history", "document search"),
        AREA_CASES: ("guidance cases", "recipes", "preferences", "constraints"),
    }
    for area in (AREA_PREFLIGHT, AREA_GUIDANCE, AREA_DOMAIN, AREA_VERIFY, AREA_HISTORY, AREA_CASES):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_PREFLIGHT


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_PREFLIGHT])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class SearchFirstReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_search_first_code(code: str) -> SearchFirstReview:
    area = classify_pattern_area(code)
    return SearchFirstReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: SearchFirstReview) -> str:
    lines = ["# Search First Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
