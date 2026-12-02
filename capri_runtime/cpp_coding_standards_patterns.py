"""C++ coding standards patterns core (S454).

Deterministic, stdlib-only model of ECC's `cpp-coding-standards` skill:
modern C++ conventions drawn from the C++ Core Guidelines — RAII,
immutability, structured types, the F./C./R. rule families. The
adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> standard
  family;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended rule;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (raw pointer ownership, manual delete, C-style casts,
  non-RAII resource handling, mutable global state, exception-safety
  issues, value-less returns);
* ``CppCodingStandardsReview`` / ``review_cpp_coding_standards_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_RAII", "AREA_IMMUT", "AREA_F_FUNCTIONS", "AREA_C_TYPES", "AREA_R_RESOURCES",
    "AREA_CONSTS", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "CppCodingStandardsReview", "review_cpp_coding_standards_code",
    "format_review",
]

AREA_RAII = "raii"
AREA_IMMUT = "immutability"
AREA_F_FUNCTIONS = "f_functions"
AREA_C_TYPES = "c_types"
AREA_R_RESOURCES = "r_resources"
AREA_CONSTS = "constants"

PATTERN_AREAS: Dict[str, str] = {
    AREA_RAII: "RAII: F.15/F.16 ownership and exception safety",
    AREA_IMMUT: "Immutability: F.20–F.23 structured types",
    AREA_F_FUNCTIONS: "F.* free functions over member functions",
    AREA_C_TYPES: "C.* class design, Rule of Zero/Five/Three",
    AREA_R_RESOURCES: "R.* resources, smart pointers, copying",
    AREA_CONSTS: "const, constexpr, and view const",
}

IDIOMS: Dict[str, str] = {
    AREA_RAII: "Manage lifetimes with RAII and reserve via constructors",
    AREA_IMMUT: "Pass parameters by value, return structured types",
    AREA_F_FUNCTIONS: "Prefer free functions to member functions",
    AREA_C_TYPES: "Follow the Rule of Zero; use Rule of Five when needed",
    AREA_R_RESOURCES: "Use smart pointers for shared ownership",
    AREA_CONSTS: "Use const/constexpr and view const where applicable",
}


def _raw_pointer_ownership(code: str) -> bool:
    return bool(re.search(r"(?m)^\s*(std::\w+<[^>]+>\s*\*|\w+\s*\*)\s+\w+\s*[;=]", code)) and bool(
        re.search(r"(?i)(new|delete)", code)
    )


def _manual_delete(code: str) -> bool:
    return bool(re.search(r"(?i)\bdelete\s+\w", code))


def _c_style_casts(code: str) -> bool:
    return bool(re.search(r"\([\w:<>\s\*&]+\)\s*\w", code))


def _non_raii_resource(code: str) -> bool:
    return bool(re.search(r"(?i)(open\s*\(|malloc\s*\(|fopen\s*\(|fclose\s*\()", code)) and bool(
        re.search(r"(?i)(new|alloc|open)", code)
    ) and not bool(re.search(r"(?i)(unique_ptr|shared_ptr|raii|finally)", code))


def _mutable_global_state(code: str) -> bool:
    return bool(re.search(r"(?m)^\s*(static\s+)?(std::)?\w+\s+\w+\s*=.*;\s*$", code)) and bool(
        re.search(r"(?i)global|singleton", code)
    )


def _exception_safety_issues(code: str) -> bool:
    return bool(re.search(r"(?i)(throw|catch)", code)) and bool(
        re.search(r"(?i)(new|alloc|open)", code)
    ) and not bool(re.search(r"(?i)(noexcept|raii|unique_ptr)", code))


def _valueless_returns(code: str) -> bool:
    return bool(re.search(r"(?i)(->\s*\w+\s*\(\s*\)|return\s*this)", code)) and bool(
        re.search(r"(?i)(&&|std::move)", code)
    )


ANTI_PATTERNS: Dict[str, str] = {
    "raw_pointer_ownership": "raw pointer ownership instead of RAII",
    "manual_delete": "manual delete instead of smart pointers",
    "c_style_casts": "C-style casts instead of static_cast/dynamic_cast",
    "non_raii_resource": "non-RAII resource handling",
    "mutable_global_state": "mutable global/singleton state",
    "exception_safety_issues": "exception-safety problems",
    "valueless_returns": "pass-by-reference returns where a value is needed",
}
_ANTI_CHECKS = {
    "raw_pointer_ownership": _raw_pointer_ownership,
    "manual_delete": _manual_delete,
    "c_style_casts": _c_style_casts,
    "non_raii_resource": _non_raii_resource,
    "mutable_global_state": _mutable_global_state,
    "exception_safety_issues": _exception_safety_issues,
    "valueless_returns": _valueless_returns,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_RAII: ("raii", "f.15", "f.16", "ownership", "lifetime"),
        AREA_IMMUT: ("immutability", "f.20", "f.23", "structured type", "value parameter"),
        AREA_F_FUNCTIONS: ("f.", "free function", "f.4"),
        AREA_C_TYPES: ("rule of zero", "rule of five", "rule of three", "c.*", "c.20", "c.21"),
        AREA_R_RESOURCES: ("r.*", "r.11", "smart pointer", "r.30", "copying"),
        AREA_CONSTS: ("const", "constexpr", "view const"),
    }
    for area in (AREA_RAII, AREA_IMMUT, AREA_F_FUNCTIONS, AREA_C_TYPES, AREA_R_RESOURCES, AREA_CONSTS):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_RAII


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_RAII])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class CppCodingStandardsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_cpp_coding_standards_code(code: str) -> CppCodingStandardsReview:
    area = classify_pattern_area(code)
    return CppCodingStandardsReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: CppCodingStandardsReview) -> str:
    lines = ["# C++ Coding Standards Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
