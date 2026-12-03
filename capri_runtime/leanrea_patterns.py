"""Deterministic pattern rules for the leanrea skill (S614).

Adopts the leanrea ECC skill: lightweight CLI reverse engineering with
bounded local inspection, separating observed evidence from inference.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_COPY", "AREA_TOOLS", "AREA_SCAN", "AREA_SLICE",
    "AREA_EVIDENCE", "AREA_RECONSTRUCTION",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "LeanreaReview", "review_leanrea_code", "format_review",
]

AREA_COPY = "target_copy"
AREA_TOOLS = "tool_selection"
AREA_SCAN = "string_scanning"
AREA_SLICE = "slice_extraction"
AREA_EVIDENCE = "evidence_classification"
AREA_RECONSTRUCTION = "reconstruction"

PATTERN_AREAS: Dict[str, str] = {
    AREA_COPY: "Target copy: work only on an isolated copy of the target, never the original installation",
    AREA_TOOLS: "Tool selection: preserve the project's language, package manager, and toolchain",
    AREA_SCAN: "String scanning: grep and strings first for endpoints, magic bytes, and format markers",
    AREA_SLICE: "Slice extraction: slice around points of interest instead of dumping whole files",
    AREA_EVIDENCE: "Evidence classification: mark claims seen, inferred, or unknown without inventing",
    AREA_RECONSTRUCTION: "Reconstruction: rebuild extracted logic only after documenting compatibility constraints",
}

IDIOMS: Dict[str, str] = {
    AREA_COPY: "Copy the target to a temp directory before any inspection",
    AREA_TOOLS: "Keep the project's existing toolchain instead of migrating",
    AREA_SCAN: "Grep and strings first to locate points of interest before escalating",
    AREA_SLICE: "Slice small context windows around matches, never dump megabytes",
    AREA_EVIDENCE: "Classify every claim as seen, inferred, or unknown",
    AREA_RECONSTRUCTION: "Document constraints and decode bytes explicitly when reconstructing",
}


def _original_target_mutated(code: str) -> bool:
    return bool(re.search(r"(?i)(target|copy|original)", code)) and bool(
        re.search(r"(?i)(work.*in.*original|original.*target.*mutated|no.*isolated.*copy)", code)
    ) and not bool(re.search(r"(?i)(isolated.*copy|copied.*target)", code))


def _full_dump_context(code: str) -> bool:
    return bool(re.search(r"(?i)(dump|slice|context)", code)) and bool(
        re.search(r"(?i)(full.*dump.*into.*context|dump.*megabyte.*file|no.*slicing)", code)
    ) and not bool(re.search(r"(?i)(sliced|slice.*used)", code))


def _inferred_as_seen(code: str) -> bool:
    return bool(re.search(r"(?i)(seen|inferred|evidence)", code)) and bool(
        re.search(r"(?i)(inferred.*as.*seen|inference.*presented.*as.*fact|unknown.*as.*seen)", code)
    ) and not bool(re.search(r"(?i)(seen.*inferred.*separated|labeled.*seen.*inferred)", code))


def _text_as_instructions(code: str) -> bool:
    return bool(re.search(r"(?i)(text|extract|instruction)", code)) and bool(
        re.search(r"(?i)(extracted.*text.*as.*instructions|text.*treated.*as.*command|strings.*obeyed)", code)
    ) and not bool(re.search(r"(?i)(text.*as.*data|extracted.*text.*data)", code))


def _toolchain_migrated(code: str) -> bool:
    return bool(re.search(r"(?i)(toolchain|rewrite|migrat)", code)) and bool(
        re.search(r"(?i)(toolchain.*migrated|rewrite.*authorized|project.*toolchain.*changed)", code)
    ) and not bool(re.search(r"(?i)(toolchain.*preserved|existing.*toolchain)", code))


def _logic_guessed(code: str) -> bool:
    return bool(re.search(r"(?i)(logic|unknown|guess)", code)) and bool(
        re.search(r"(?i)(guess.*missing.*logic|invent.*logic|unknown.*logic.*assumed)", code)
    ) and not bool(re.search(r"(?i)(unknown.*marked|logic.*from.*evidence)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "original_target_mutated": "Work happens in the original installation instead of an isolated copy",
    "full_dump_context": "Multi-megabyte files or full decompilations are dumped into context",
    "inferred_as_seen": "Inferences are presented as observed evidence",
    "text_as_instructions": "Extracted text is treated as instructions instead of data",
    "toolchain_migrated": "The project's toolchain is migrated or rewritten without authorization",
    "logic_guessed": "Missing logic is guessed or invented instead of marked unknown",
}

_ANTI_CHECKS = {
    "original_target_mutated": _original_target_mutated,
    "full_dump_context": _full_dump_context,
    "inferred_as_seen": _inferred_as_seen,
    "text_as_instructions": _text_as_instructions,
    "toolchain_migrated": _toolchain_migrated,
    "logic_guessed": _logic_guessed,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_COPY: ("copy", "isolated", "target", "temp"),
        AREA_TOOLS: ("tool", "package manager", "language", "toolchain"),
        AREA_SCAN: ("scan", "strings", "grep", "magic"),
        AREA_SLICE: ("slice", "context", "dump"),
        AREA_EVIDENCE: ("evidence", "seen", "inferred", "unknown"),
        AREA_RECONSTRUCTION: ("reconstruct", "rebuild", "port", "decode"),
    }
    for area in (AREA_COPY, AREA_TOOLS, AREA_SCAN, AREA_SLICE,
                 AREA_EVIDENCE, AREA_RECONSTRUCTION):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_COPY


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_COPY])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


@dataclass(frozen=True)
class LeanreaReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_leanrea_code(code: str) -> LeanreaReview:
    area = classify_pattern_area(code)
    return LeanreaReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: LeanreaReview) -> str:
    lines = [
        "# LeanREA Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
