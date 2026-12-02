"""Coding standards patterns core (S456).

Deterministic, stdlib-only model of ECC's `coding-standards` skill: the
baseline coding standard for any TS/JS codebase — naming,
immutability/spread, error handling, React hooks/state, API
conventions, and input validation. The adoptable deterministic core is
the **classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> standard
  family;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended rule;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (object mutation, direct DOM access, inline hooks,
  unvalidated input, swallowed rejections, raw fetch error handling,
  default-mutating params, unclear naming);
* ``CodingStandardsReview`` / ``review_coding_standards_code(code)`` ->
  a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_NAMING", "AREA_IMMUT", "AREA_ERRORS", "AREA_REACT", "AREA_API",
    "AREA_VALIDATION", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "CodingStandardsReview", "review_coding_standards_code", "format_review",
]

AREA_NAMING = "naming"
AREA_IMMUT = "immutability"
AREA_ERRORS = "error_handling"
AREA_REACT = "react_hooks_state"
AREA_API = "api_conventions"
AREA_VALIDATION = "input_validation"

PATTERN_AREAS: Dict[str, str] = {
    AREA_NAMING: "Naming and readability conventions",
    AREA_IMMUT: "Immutability and spread/state patterns",
    AREA_ERRORS: "Error handling and rejection safety",
    AREA_REACT: "React hooks and state management",
    AREA_API: "API/networking conventions",
    AREA_VALIDATION: "Input validation and schema checks",
}

IDIOMS: Dict[str, str] = {
    AREA_NAMING: "Use meaningful, consistent, camelCase names",
    AREA_IMMUT: "Treat data as immutable; use spread/update methods",
    AREA_ERRORS: "Catch/handle rejections and surface errors",
    AREA_REACT: "Keep hooks at the top level and manage state well",
    AREA_API: "Use typed API helpers with consistent error handling",
    AREA_VALIDATION: "Validate input with zod before using it",
}


def _object_mutation(code: str) -> bool:
    return bool(re.search(r"(?i)(\.\s*(?:name|value|id|count|data)\s*=|\w+\[\w+\]\s*=)", code)) and bool(
        re.search(r"(?i)(object|state|props|data)", code)
    )


def _direct_dom_access(code: str) -> bool:
    return bool(re.search(r"(?i)(document\.|window\.|querySelector)", code))


def _inline_hooks(code: str) -> bool:
    return bool(re.search(r"(?i)(useEffect|useMemo|useCallback)\s*\(", code)) and bool(
        re.search(r"(?i)(\{|\(|\[|if\s*\(|=>)", code)
    )


def _unvalidated_input(code: str) -> bool:
    return bool(re.search(r"(?i)(req\.(body|query|params)|params\.\w+|data\.\w+)", code)) and bool(
        re.search(r"(?i)(if|then|const|let|var)", code)
    ) and not bool(re.search(r"(?i)(zod|validate|parse|schema)", code))


def _swallowed_rejections(code: str) -> bool:
    return bool(re.search(r"(?i)(catch\s*\([^)]*\)\s*\{\s*\})", code)) or bool(
        re.search(r"(?i)(\.catch\s*\(\s*\(\s*\)\s*=>\s*\{\s*\})", code)
    )


def _raw_fetch_error_handling(code: str) -> bool:
    return bool(re.search(r"(?i)fetch\s*\(", code)) and bool(
        re.search(r"(?i)(res\.ok|response\.ok|if\s*\(\s*res)", code)
    ) and not bool(re.search(r"(?i)(throw|handleError|throwError)", code))


def _default_mutating_params(code: str) -> bool:
    return bool(re.search(r"(?i)(function\s*\([^)]*=\s*(?:\{\s*\}|\[\s*\])|=>\s*\([^)]*=\s*(?:\{\s*\}|\[\s*\]))", code)) and bool(
        re.search(r"(?i)(\.push\s*\(|\.splice\s*\(|\.pop\s*\(|\.shift\s*\(|\.add\s*\()", code)
    )


def _unclear_naming(code: str) -> bool:
    return bool(re.search(r"(?m)^\s*(const|let|var)\s+(d|x|tmp|temp|foo|bar|a|b|n|val)\s*=", code, re.IGNORECASE))


ANTI_PATTERNS: Dict[str, str] = {
    "object_mutation": "object/state mutation instead of immutability",
    "direct_dom_access": "direct DOM access instead of abstraction",
    "inline_hooks": "hooks called conditionally or inline",
    "unvalidated_input": "input used without validation",
    "swallowed_rejections": "swallowed promise rejections",
    "raw_fetch_error_handling": "raw fetch error handling without throwing",
    "default_mutating_params": "default params mutated in place",
    "unclear_naming": "unclear single-letter/placeholder naming",
}
_ANTI_CHECKS = {
    "object_mutation": _object_mutation,
    "direct_dom_access": _direct_dom_access,
    "inline_hooks": _inline_hooks,
    "unvalidated_input": _unvalidated_input,
    "swallowed_rejections": _swallowed_rejections,
    "raw_fetch_error_handling": _raw_fetch_error_handling,
    "default_mutating_params": _default_mutating_params,
    "unclear_naming": _unclear_naming,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_NAMING: ("naming", "readability", "camelcase"),
        AREA_IMMUT: ("immutab", "spread", "state", "mutation"),
        AREA_ERRORS: ("error handling", "rejection", "exception", "try/catch"),
        AREA_REACT: ("react", "hook", "hooks", "state management", "useeffect"),
        AREA_API: ("api", "network", "fetch", "rest", "endpoint"),
        AREA_VALIDATION: ("validation", "zod", "schema", "parse", "input"),
    }
    for area in (AREA_NAMING, AREA_REACT, AREA_IMMUT, AREA_ERRORS, AREA_API, AREA_VALIDATION):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_NAMING


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_NAMING])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class CodingStandardsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_coding_standards_code(code: str) -> CodingStandardsReview:
    area = classify_pattern_area(code)
    return CodingStandardsReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: CodingStandardsReview) -> str:
    lines = ["# Coding Standards Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
