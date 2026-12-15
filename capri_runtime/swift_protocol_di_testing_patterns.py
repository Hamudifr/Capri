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
"swift_protocol_di_testing_patterns_protocol_design_decision", "swift_protocol_di_testing_patterns_default_implementations_decision", "swift_protocol_di_testing_patterns_mock_implementations_decision", "swift_protocol_di_testing_patterns_dependency_injection_decision", "swift_protocol_di_testing_patterns_sendable_concurrency_decision", "swift_protocol_di_testing_patterns_error_simulation_decision", "swift_protocol_di_testing_patterns_anti_god_protocol_decision", "swift_protocol_di_testing_patterns_anti_mock_internal_types_decision", "swift_protocol_di_testing_patterns_anti_debug_conditionals_decision", "swift_protocol_di_testing_patterns_anti_missing_sendable_decision", "swift_protocol_di_testing_patterns_anti_over_engineering_protocols_decision", "swift_protocol_di_testing_patterns_area_classify_decision", ]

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


def swift_protocol_di_testing_patterns_protocol_design_decision(ok: bool) -> dict:
    """Decide the protocol_design decision.

    Grounded in the swift_protocol_di_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"protocol_design": bool, "reason": str}``.
    """
    if ok:
        return {"protocol_design": True, "reason": "Define one small focused protocol per external concern"}
    return {"protocol_design": False, "reason": "the protocol_design idiom is not satisfied"}
def swift_protocol_di_testing_patterns_default_implementations_decision(ok: bool) -> dict:
    """Decide the default_implementations decision.

    Grounded in the swift_protocol_di_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"default_implementations": bool, "reason": str}``.
    """
    if ok:
        return {"default_implementations": True, "reason": "Provide default production implementations of each protocol"}
    return {"default_implementations": False, "reason": "the default_implementations idiom is not satisfied"}
def swift_protocol_di_testing_patterns_mock_implementations_decision(ok: bool) -> dict:
    """Decide the mock_implementations decision.

    Grounded in the swift_protocol_di_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"mock_implementations": bool, "reason": str}``.
    """
    if ok:
        return {"mock_implementations": True, "reason": "Build mocks with configurable error properties for failure paths"}
    return {"mock_implementations": False, "reason": "the mock_implementations idiom is not satisfied"}
def swift_protocol_di_testing_patterns_dependency_injection_decision(ok: bool) -> dict:
    """Decide the dependency_injection decision.

    Grounded in the swift_protocol_di_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dependency_injection": bool, "reason": str}``.
    """
    if ok:
        return {"dependency_injection": True, "reason": "Inject with default parameters so production uses real, tests use mocks"}
    return {"dependency_injection": False, "reason": "the dependency_injection idiom is not satisfied"}
def swift_protocol_di_testing_patterns_sendable_concurrency_decision(ok: bool) -> dict:
    """Decide the sendable_concurrency decision.

    Grounded in the swift_protocol_di_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"sendable_concurrency": bool, "reason": str}``.
    """
    if ok:
        return {"sendable_concurrency": True, "reason": "Mark protocols Sendable when used across actor boundaries"}
    return {"sendable_concurrency": False, "reason": "the sendable_concurrency idiom is not satisfied"}
def swift_protocol_di_testing_patterns_error_simulation_decision(ok: bool) -> dict:
    """Decide the error_simulation decision.

    Grounded in the swift_protocol_di_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"error_simulation": bool, "reason": str}``.
    """
    if ok:
        return {"error_simulation": True, "reason": "Simulate errors in mocks to test error-handling paths deterministically"}
    return {"error_simulation": False, "reason": "the error_simulation idiom is not satisfied"}
def swift_protocol_di_testing_patterns_anti_god_protocol_decision(clean: bool) -> dict:
    """Decide the swift_protocol_di_testing_patterns anti-god_protocol decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a single large protocol covering all external access"}
    return {"clean": False, "reason": "anti-pattern present: a single large protocol covering all external access"}
def swift_protocol_di_testing_patterns_anti_mock_internal_types_decision(clean: bool) -> dict:
    """Decide the swift_protocol_di_testing_patterns anti-mock_internal_types decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: mocking internal types with no external dependencies"}
    return {"clean": False, "reason": "anti-pattern present: mocking internal types with no external dependencies"}
def swift_protocol_di_testing_patterns_anti_debug_conditionals_decision(clean: bool) -> dict:
    """Decide the swift_protocol_di_testing_patterns anti-debug_conditionals decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: using #if DEBUG conditionals instead of dependency injection"}
    return {"clean": False, "reason": "anti-pattern present: using #if DEBUG conditionals instead of dependency injection"}
def swift_protocol_di_testing_patterns_anti_missing_sendable_decision(clean: bool) -> dict:
    """Decide the swift_protocol_di_testing_patterns anti-missing_sendable decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: missing Sendable conformance on protocols used with actors"}
    return {"clean": False, "reason": "anti-pattern present: missing Sendable conformance on protocols used with actors"}
def swift_protocol_di_testing_patterns_anti_over_engineering_protocols_decision(clean: bool) -> dict:
    """Decide the swift_protocol_di_testing_patterns anti-over_engineering_protocols decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: over-engineering protocols for types with no external deps"}
    return {"clean": False, "reason": "anti-pattern present: over-engineering protocols for types with no external deps"}
def swift_protocol_di_testing_patterns_area_classify_decision(concern: str) -> dict:
    """Decide the swift_protocol_di_testing_patterns area_classify decision.

    Args:
        concern: input to the area_classify machinery.

    Returns:
        ``{"result": ..., "reason": str}``.
    """
    area = classify_pattern_area(concern)
    return {"area": area, "reason": f"classified into {area}"}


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
