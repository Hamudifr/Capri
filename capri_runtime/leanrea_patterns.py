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
"leanrea_patterns_target_copy_decision", "leanrea_patterns_tool_selection_decision", "leanrea_patterns_string_scanning_decision", "leanrea_patterns_slice_extraction_decision", "leanrea_patterns_evidence_classification_decision", "leanrea_patterns_reconstruction_decision", "leanrea_patterns_anti_original_target_mutated_decision", "leanrea_patterns_anti_full_dump_context_decision", "leanrea_patterns_anti_inferred_as_seen_decision", "leanrea_patterns_anti_text_as_instructions_decision", "leanrea_patterns_anti_toolchain_migrated_decision", "leanrea_patterns_anti_logic_guessed_decision", ]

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


def leanrea_patterns_target_copy_decision(ok: bool) -> dict:
    """Decide the target_copy decision.

    Grounded in the leanrea_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"target_copy": bool, "reason": str}``.
    """
    if ok:
        return {"target_copy": True, "reason": "Copy the target to a temp directory before any inspection"}
    return {"target_copy": False, "reason": "the target_copy idiom is not satisfied"}
def leanrea_patterns_tool_selection_decision(ok: bool) -> dict:
    """Decide the tool_selection decision.

    Grounded in the leanrea_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"tool_selection": bool, "reason": str}``.
    """
    if ok:
        return {"tool_selection": True, "reason": "Keep the project's existing toolchain instead of migrating"}
    return {"tool_selection": False, "reason": "the tool_selection idiom is not satisfied"}
def leanrea_patterns_string_scanning_decision(ok: bool) -> dict:
    """Decide the string_scanning decision.

    Grounded in the leanrea_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"string_scanning": bool, "reason": str}``.
    """
    if ok:
        return {"string_scanning": True, "reason": "Grep and strings first to locate points of interest before escalating"}
    return {"string_scanning": False, "reason": "the string_scanning idiom is not satisfied"}
def leanrea_patterns_slice_extraction_decision(ok: bool) -> dict:
    """Decide the slice_extraction decision.

    Grounded in the leanrea_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"slice_extraction": bool, "reason": str}``.
    """
    if ok:
        return {"slice_extraction": True, "reason": "Slice small context windows around matches, never dump megabytes"}
    return {"slice_extraction": False, "reason": "the slice_extraction idiom is not satisfied"}
def leanrea_patterns_evidence_classification_decision(ok: bool) -> dict:
    """Decide the evidence_classification decision.

    Grounded in the leanrea_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"evidence_classification": bool, "reason": str}``.
    """
    if ok:
        return {"evidence_classification": True, "reason": "Classify every claim as seen, inferred, or unknown"}
    return {"evidence_classification": False, "reason": "the evidence_classification idiom is not satisfied"}
def leanrea_patterns_reconstruction_decision(ok: bool) -> dict:
    """Decide the reconstruction decision.

    Grounded in the leanrea_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"reconstruction": bool, "reason": str}``.
    """
    if ok:
        return {"reconstruction": True, "reason": "Document constraints and decode bytes explicitly when reconstructing"}
    return {"reconstruction": False, "reason": "the reconstruction idiom is not satisfied"}
def leanrea_patterns_anti_original_target_mutated_decision(clean: bool) -> dict:
    """Decide the leanrea_patterns anti-original_target_mutated decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Work happens in the original installation instead of an isolated copy"}
    return {"clean": False, "reason": "anti-pattern present: Work happens in the original installation instead of an isolated copy"}
def leanrea_patterns_anti_full_dump_context_decision(clean: bool) -> dict:
    """Decide the leanrea_patterns anti-full_dump_context decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Multi-megabyte files or full decompilations are dumped into context"}
    return {"clean": False, "reason": "anti-pattern present: Multi-megabyte files or full decompilations are dumped into context"}
def leanrea_patterns_anti_inferred_as_seen_decision(clean: bool) -> dict:
    """Decide the leanrea_patterns anti-inferred_as_seen decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Inferences are presented as observed evidence"}
    return {"clean": False, "reason": "anti-pattern present: Inferences are presented as observed evidence"}
def leanrea_patterns_anti_text_as_instructions_decision(clean: bool) -> dict:
    """Decide the leanrea_patterns anti-text_as_instructions decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Extracted text is treated as instructions instead of data"}
    return {"clean": False, "reason": "anti-pattern present: Extracted text is treated as instructions instead of data"}
def leanrea_patterns_anti_toolchain_migrated_decision(clean: bool) -> dict:
    """Decide the leanrea_patterns anti-toolchain_migrated decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The project's toolchain is migrated or rewritten without authorization"}
    return {"clean": False, "reason": "anti-pattern present: The project's toolchain is migrated or rewritten without authorization"}
def leanrea_patterns_anti_logic_guessed_decision(clean: bool) -> dict:
    """Decide the leanrea_patterns anti-logic_guessed decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Missing logic is guessed or invented instead of marked unknown"}
    return {"clean": False, "reason": "anti-pattern present: Missing logic is guessed or invented instead of marked unknown"}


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
