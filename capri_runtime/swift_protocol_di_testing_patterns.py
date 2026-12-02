"""Swift protocol-based dependency injection testing core (S438).

Deterministic, stdlib-only model of ECC's `swift-protocol-di-testing`
skill: making Swift code testable by abstracting external dependencies
(file system, network, iCloud) behind small focused protocols and testing
with Swift Testing. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and review**
machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> design area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (god protocols, mocking internal types, #if DEBUG
  conditionals instead of DI, missing Sendable conformance,
  over-engineering protocols);
* ``SwiftProtocolDiTestingReview`` / ``review_swift_protocol_di_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_PROTOCOL", "AREA_DEFAULT_IMPL", "AREA_MOCKS", "AREA_INJECTION",
    "AREA_SENDABLE", "AREA_ERROR_SIM", "PATTERN_AREAS", "IDIOMS",
    "ANTI_PATTERNS", "classify_pattern_area", "select_idiom",
    "detect_anti_pattern", "SwiftProtocolDiTestingReview",
    "review_swift_protocol_di_code", "format_review",
]

AREA_PROTOCOL = "protocol_design"
AREA_DEFAULT_IMPL = "default_implementations"
AREA_MOCKS = "mock_implementations"
AREA_INJECTION = "dependency_injection"
AREA_SENDABLE = "sendable_concurrency"
AREA_ERROR_SIM = "error_simulation"

PATTERN_AREAS: Dict[str, str] = {
    AREA_PROTOCOL: "small focused protocols, one concern each",
    AREA_DEFAULT_IMPL: "default production implementations",
    AREA_MOCKS: "mock implementations for tests",
    AREA_INJECTION: "injecting dependencies with default parameters",
    AREA_SENDABLE: "Sendable conformance for actor boundaries",
    AREA_ERROR_SIM: "configurable error simulation in mocks",
}

IDIOMS: Dict[str, str] = {
    AREA_PROTOCOL: "Define one small focused protocol per external concern",
    AREA_DEFAULT_IMPL: "Provide default production implementations of each protocol",
    AREA_MOCKS: "Build mocks with configurable error properties for failure paths",
    AREA_INJECTION: "Inject with default parameters so production uses real, tests use mocks",
    AREA_SENDABLE: "Mark protocols Sendable when used across actor boundaries",
    AREA_ERROR_SIM: "Simulate errors in mocks to test error-handling paths deterministically",
}


def _god_protocol(code: str) -> bool:
    return bool(re.search(r"(?i)protocol\s+\w+\s*:\s*Sendable\s*\{", code)) and bool(
        re.search(r"(?i)func\s+\w+\s*\(", code)
    ) and len(re.findall(r"(?i)func\s+\w+\s*\(", code)) >= 4


def _mock_internal_types(code: str) -> bool:
    return bool(re.search(r"(?i)class\s+Mock\w*(Manager|Service|Model|Logic|Util)", code)) and bool(
        re.search(r"(?i)(no (external|network|file|api)|internal type)", code)
    )


def _debug_conditionals(code: str) -> bool:
    return bool(re.search(r"(?i)#if\s+DEBUG", code)) and bool(
        re.search(r"(?i)(protocol|inject|dependency)", code)
    ) and not bool(re.search(r"(?i)(default|mock|inject)", code, re.IGNORECASE))


def _missing_sendable(code: str) -> bool:
    return bool(re.search(r"(?i)actor\s+\w+", code)) and bool(
        re.search(r"(?i)protocol\s+\w+", code)
    ) and not bool(re.search(r"(?i)Sendable", code))


def _over_engineering_protocols(code: str) -> bool:
    return bool(re.search(r"(?i)protocol\s+\w+\s*:", code)) and bool(
        re.search(r"(?i)(struct|class)\s+\w+\s*:\s*\w+", code)
    ) and not bool(re.search(r"(?i)(file|network|url|api|container|bookmark)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "god_protocol": "a single large protocol covering all external access",
    "mock_internal_types": "mocking internal types with no external dependencies",
    "debug_conditionals": "using #if DEBUG conditionals instead of dependency injection",
    "missing_sendable": "missing Sendable conformance on protocols used with actors",
    "over_engineering_protocols": "over-engineering protocols for types with no external deps",
}
_ANTI_CHECKS = {
    "god_protocol": _god_protocol,
    "mock_internal_types": _mock_internal_types,
    "debug_conditionals": _debug_conditionals,
    "missing_sendable": _missing_sendable,
    "over_engineering_protocols": _over_engineering_protocols,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_PROTOCOL: ("protocol", "protocol design", "focused protocol", "small protocol"),
        AREA_DEFAULT_IMPL: ("default implementation", "production implementation", "default provider"),
        AREA_MOCKS: ("mock", "mock implementation", "test double", "mock accessor"),
        AREA_INJECTION: ("dependency injection", "inject", "default parameter", "injection"),
        AREA_SENDABLE: ("sendable", "actor", "concurrency", "actor boundary"),
        AREA_ERROR_SIM: ("error simulation", "error path", "simulate error", "readerror"),
    }
    for area in (AREA_PROTOCOL, AREA_DEFAULT_IMPL, AREA_ERROR_SIM, AREA_MOCKS, AREA_INJECTION, AREA_SENDABLE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_PROTOCOL


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_PROTOCOL])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class SwiftProtocolDiTestingReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_swift_protocol_di_code(code: str) -> SwiftProtocolDiTestingReview:
    area = classify_pattern_area(code)
    return SwiftProtocolDiTestingReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: SwiftProtocolDiTestingReview) -> str:
    lines = ["# Swift Protocol-DI Testing Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
