"""Java coding standards patterns core (S455).

Deterministic, stdlib-only model of ECC's `java-coding-standards` skill:
Java 21+ conventions — naming, immutability/records, Optional, streams,
DI, reactive types, exceptions, and project layout. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> standard
  family;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended rule;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (mutable entities, Optional on fields, null returns,
  object-literal streams, raw collections, swallowed exceptions, DI
  field injection, getter/setter on immutable types, static util spam);
* ``JavaCodingStandardsReview`` /
  ``review_java_coding_standards_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_NAMING", "AREA_IMMUT", "AREA_OPTIONAL", "AREA_STREAMS", "AREA_DI",
    "AREA_REACTIVE", "AREA_EXCEPTIONS", "AREA_LAYOUT", "PATTERN_AREAS",
    "IDIOMS", "ANTI_PATTERNS", "classify_pattern_area", "select_idiom",
    "detect_anti_pattern", "JavaCodingStandardsReview",
    "review_java_coding_standards_code", "format_review",
"java_naming_decision", ]

AREA_NAMING = "naming"
AREA_IMMUT = "immutability"
AREA_OPTIONAL = "optional"
AREA_STREAMS = "streams"
AREA_DI = "dependency_injection"
AREA_REACTIVE = "reactive_types"
AREA_EXCEPTIONS = "exceptions"
AREA_LAYOUT = "project_layout"

PATTERN_AREAS: Dict[str, str] = {
    AREA_NAMING: "Naming and readability conventions",
    AREA_IMMUT: "Immutability and records (CQRS/entities)",
    AREA_OPTIONAL: "Optional usage",
    AREA_STREAMS: "Streams and lambda conventions",
    AREA_DI: "Dependency injection with Spring/Quarkus",
    AREA_REACTIVE: "Reactive Uni/Mono and concurrency",
    AREA_EXCEPTIONS: "Exception handling and translation",
    AREA_LAYOUT: "Package/module layering and file layout",
}

IDIOMS: Dict[str, str] = {
    AREA_NAMING: "Follow Java naming: PascalCase types, camelCase members, UPPER_SNAKE constants",
    AREA_IMMUT: "Use final fields and records for value types",
    AREA_OPTIONAL: "Use Optional for return values, never as a field",
    AREA_STREAMS: "Use streams with immutable inputs and avoid object-literal streams",
    AREA_DI: "Use constructor injection; annotate with @Inject (Spring/Quarkus)",
    AREA_REACTIVE: "Return Uni/Mono and avoid blocking on reactive types",
    AREA_EXCEPTIONS: "Throw specific exceptions and translate at boundaries",
    AREA_LAYOUT: "Layer packages (web/service/repository) and keep modules focused",
}


def _mutable_entities(code: str) -> bool:
    return bool(re.search(r"(?m)^\s*(private|protected)\s+(?!final)(\w+<[^>]*>)?\s+\w+\s*[;=]", code)) and bool(
        re.search(r"(?i)(@Entity|@Table|class\s+\w+Entity|class\s+\w+)", code)
    ) and not bool(re.search(r"(?i)(final|record)", code))


def _optional_on_field(code: str) -> bool:
    return bool(re.search(r"(?m)^\s*(private|protected)\s+Optional<", code))


def _null_returns(code: str) -> bool:
    return bool(re.search(r"(?m)\breturn\s+null;", code))


def _object_literal_streams(code: str) -> bool:
    return bool(re.search(r"(?i)(Stream\.of\(\s*\[|Arrays\.asList\s*\(|List\.of\s*\(\s*new)", code))


def _raw_collections(code: str) -> bool:
    return bool(re.search(r"(?m)(?:List|Map|Set|Collection|Queue)\s+\w+\s*(?:=|;)", code)) and not bool(
        re.search(r"(?i)(List<|Map<|Set<|Collection<|Queue<)", code)
    )


def _swallowed_exceptions(code: str) -> bool:
    return bool(re.search(r"(?i)(catch\s*\([^)]*\)\s*\{\s*\})", code)) or bool(
        re.search(r"(?i)(catch\s*\([^)]*\)\s*\{\s*\/\/)", code)
    )


def _field_injection(code: str) -> bool:
    return bool(re.search(r"(?m)^\s*@(Autowired|Inject|Injected)\s*$", code, re.MULTILINE)) and bool(
        re.search(r"(?m)^\s*(private|protected)\s+\w+\s+\w+\s*;", code)
    )


def _getter_setter_immutable(code: str) -> bool:
    return bool(re.search(r"(?i)(@Value|@Immutable|record\s+\w+)", code)) and bool(
        re.search(r"(?m)\b(public\s+\w+\s+(get|set)\w+\s*\()", code)
    )


ANTI_PATTERNS: Dict[str, str] = {
    "mutable_entities": "mutable entities instead of final/record value types",
    "optional_on_field": "Optional used as a field",
    "null_returns": "explicit null returns",
    "object_literal_streams": "object-literal streams instead of immutable inputs",
    "raw_collections": "raw collection types",
    "swallowed_exceptions": "swallowed exceptions",
    "field_injection": "field injection instead of constructor injection",
    "getter_setter_immutable": "getters/setters on immutable types",
}
_ANTI_CHECKS = {
    "mutable_entities": _mutable_entities,
    "optional_on_field": _optional_on_field,
    "null_returns": _null_returns,
    "object_literal_streams": _object_literal_streams,
    "raw_collections": _raw_collections,
    "swallowed_exceptions": _swallowed_exceptions,
    "field_injection": _field_injection,
    "getter_setter_immutable": _getter_setter_immutable,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_NAMING: ("naming", "camelcase", "pascalcase", "readability"),
        AREA_IMMUT: ("immutab", "record", "final field", "value type", "cqrs", "entity"),
        AREA_OPTIONAL: ("optional",),
        AREA_STREAMS: ("stream", "lambda", "object-literal"),
        AREA_DI: ("dependency injection", "@inject", "@autowired", "constructor injection"),
        AREA_REACTIVE: ("reactive", "uni", "mono", "blocking", "vertx"),
        AREA_EXCEPTIONS: ("exception", "error handling", "translate"),
        AREA_LAYOUT: ("project layout", "package", "layering", "layer"),
    }
    for area in (AREA_NAMING, AREA_IMMUT, AREA_OPTIONAL, AREA_STREAMS, AREA_DI, AREA_REACTIVE, AREA_EXCEPTIONS, AREA_LAYOUT):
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


def java_naming_decision(followed: bool) -> Dict[str, object]:
    """Decide the Java naming decision.

    Mirrors the naming idiom: PascalCase types, camelCase members,
    UPPER_SNAKE constants.

    Args:
        followed: whether Java naming conventions are followed.

    Returns:
        ``{"followed": bool, "reason": str}``.
    """
    if followed:
        return {"followed": True, "reason": "PascalCase types, camelCase members, UPPER_SNAKE constants"}
    return {"followed": False, "reason": "naming violates Java conventions; align to PascalCase/camelCase/SNAKE"}


def java_immutability_decision(final_records: bool) -> Dict[str, object]:
    """Decide the Java immutability decision.

    Mirrors the immutability idiom: use final fields and records for
    value types.

    Args:
        final_records: whether final fields and records are used.

    Returns:
        ``{"immutable": bool, "reason": str}``.
    """
    if final_records:
        return {"immutable": True, "reason": "final fields and records used for value types"}
    return {"immutable": False, "reason": "mutable fields; use final fields and records for value types"}


def java_optional_decision(return_only: bool) -> Dict[str, object]:
    """Decide the Java Optional decision.

    Mirrors the optional idiom: use Optional for return values, never as
    a field.

    Args:
        return_only: whether Optional is used for returns, not fields.

    Returns:
        ``{"return_only": bool, "reason": str}``.
    """
    if return_only:
        return {"return_only": True, "reason": "Optional used for return values, not as a field"}
    return {"return_only": False, "reason": "Optional used as a field; use it for return values only"}


def java_streams_decision(immutable_inputs: bool) -> Dict[str, object]:
    """Decide the Java streams decision.

    Mirrors the streams idiom: use streams with immutable inputs and
    avoid object-literal streams.

    Args:
        immutable_inputs: whether streams use immutable inputs, no object literals.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if immutable_inputs:
        return {"clean": True, "reason": "streams use immutable inputs without object-literal streams"}
    return {"clean": False, "reason": "object-literal streams; use immutable inputs"}


def java_dependency_injection_decision(constructor_injected: bool) -> Dict[str, object]:
    """Decide the Java dependency-injection decision.

    Mirrors the dependency_injection idiom: use constructor injection;
    annotate with @Inject (Spring/Quarkus).

    Args:
        constructor_injected: whether dependencies are constructor-injected.

    Returns:
        ``{"constructor_injected": bool, "reason": str}``.
    """
    if constructor_injected:
        return {"constructor_injected": True, "reason": "constructor injection with @Inject for Spring/Quarkus"}
    return {"constructor_injected": False, "reason": "field injection; use constructor injection"}


def java_reactive_types_decision(non_blocking: bool) -> Dict[str, object]:
    """Decide the Java reactive-types decision.

    Mirrors the reactive_types idiom: return Uni/Mono and avoid blocking
    on reactive types.

    Args:
        non_blocking: whether reactive types are not blocked on.

    Returns:
        ``{"non_blocking": bool, "reason": str}``.
    """
    if non_blocking:
        return {"non_blocking": True, "reason": "Uni/Mono returned without blocking on reactive types"}
    return {"non_blocking": False, "reason": "blocking on reactive types; return Uni/Mono without blocking"}


def java_exceptions_decision(specific_translated: bool) -> Dict[str, object]:
    """Decide the Java exceptions decision.

    Mirrors the exceptions idiom: throw specific exceptions and translate
    at boundaries.

    Args:
        specific_translated: whether specific exceptions are thrown and translated at boundaries.

    Returns:
        ``{"specific_translated": bool, "reason": str}``.
    """
    if specific_translated:
        return {"specific_translated": True, "reason": "specific exceptions thrown and translated at boundaries"}
    return {"specific_translated": False, "reason": "generic exceptions or no boundary translation; be specific"}


def java_project_layout_decision(layered: bool) -> Dict[str, object]:
    """Decide the Java project-layout decision.

    Mirrors the project_layout idiom: layer packages (web/service/
    repository) and keep modules focused.

    Args:
        layered: whether packages are layered and modules focused.

    Returns:
        ``{"layered": bool, "reason": str}``.
    """
    if layered:
        return {"layered": True, "reason": "packages layered (web/service/repository), modules focused"}
    return {"layered": False, "reason": "packages not layered; layer web/service/repository and focus modules"}


def java_anti_mutable_entities_decision(immutable: bool) -> Dict[str, object]:
    """Decide the Java anti-mutable-entities decision.

    Args:
        immutable: whether entities are immutable.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if immutable:
        return {"clean": True, "reason": "entities immutable"}
    return {"clean": False, "reason": "mutable entities; use final fields and records"}


def java_anti_optional_on_field_decision(return_only: bool) -> Dict[str, object]:
    """Decide the Java anti-optional-on-field decision.

    Args:
        return_only: whether Optional is return-only.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if return_only:
        return {"clean": True, "reason": "Optional used for returns, not fields"}
    return {"clean": False, "reason": "Optional on a field; use it for return values only"}


def java_anti_null_returns_decision(optional_returns: bool) -> Dict[str, object]:
    """Decide the Java anti-null-returns decision.

    Args:
        optional_returns: whether nullable returns use Optional.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if optional_returns:
        return {"clean": True, "reason": "nullable returns expressed as Optional, not raw null"}
    return {"clean": False, "reason": "raw null returns; express them as Optional"}


def java_anti_field_injection_decision(constructor: bool) -> Dict[str, object]:
    """Decide the Java anti-field-injection decision.

    Args:
        constructor: whether injection is via constructor.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if constructor:
        return {"clean": True, "reason": "dependencies constructor-injected, not field-injected"}
    return {"clean": False, "reason": "field injection; use constructor injection"}


def java_anti_swallowed_exceptions_decision(handled: bool) -> Dict[str, object]:
    """Decide the Java anti-swallowed-exceptions decision.

    Args:
        handled: whether exceptions are handled, not swallowed.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if handled:
        return {"clean": True, "reason": "exceptions handled and translated, not swallowed"}
    return {"clean": False, "reason": "exceptions swallowed; handle or rethrow them"}


@dataclass(frozen=True)
class JavaCodingStandardsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_java_coding_standards_code(code: str) -> JavaCodingStandardsReview:
    area = classify_pattern_area(code)
    return JavaCodingStandardsReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: JavaCodingStandardsReview) -> str:
    lines = ["# Java Coding Standards Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
