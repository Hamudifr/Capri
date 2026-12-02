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
]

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
