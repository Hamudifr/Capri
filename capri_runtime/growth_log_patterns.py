"""Deterministic pattern rules for the growth-log skill (S602).

Adopts the growth-log ECC skill: learning entries that extract reusable
patterns (root cause, transferable rule, recognizable signal) instead of
diary-style event narration.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_SELECTION", "AREA_EXTRACTION", "AREA_GENERALIZATION",
    "AREA_SIGNAL", "AREA_MERGE", "AREA_RULE",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "GrowthLogReview", "review_growth_log_code", "format_review",
"growth_log_patterns_entry_selection_decision", "growth_log_patterns_failure_extraction_decision", "growth_log_patterns_pattern_generalization_decision", "growth_log_patterns_signal_naming_decision", "growth_log_patterns_duplicate_merge_decision", "growth_log_patterns_transferable_rule_decision", "growth_log_patterns_anti_event_narration_decision", "growth_log_patterns_anti_commit_copy_paste_decision", "growth_log_patterns_anti_entry_per_commit_decision", "growth_log_patterns_anti_transferable_missing_decision", "growth_log_patterns_anti_duplicate_entries_decision", "growth_log_patterns_anti_shallow_entry_decision", ]

AREA_SELECTION = "entry_selection"
AREA_EXTRACTION = "failure_extraction"
AREA_GENERALIZATION = "pattern_generalization"
AREA_SIGNAL = "signal_naming"
AREA_MERGE = "duplicate_merge"
AREA_RULE = "transferable_rule"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SELECTION: "Entry selection: write an entry when debugging, redoing, rollback, or a non-obvious decision occurred",
    AREA_EXTRACTION: "Failure extraction: iterate on why until the root cause is reached, not just the symptom",
    AREA_GENERALIZATION: "Generalization: state the class of problem, not the specific incident",
    AREA_SIGNAL: "Signal naming: name the observable that tells you the pattern is active next time",
    AREA_MERGE: "Duplicate merge: search existing entries and merge same-root-cause symptoms (Bole Principle)",
    AREA_RULE: "Transferable rule: every entry must answer what to do differently next time",
}

IDIOMS: Dict[str, str] = {
    AREA_SELECTION: "Write an entry only when a pattern emerged, not for every task",
    AREA_EXTRACTION: "Ask why until the root cause is isolated from the symptom",
    AREA_GENERALIZATION: "Generalize the incident into a class of problem before writing the rule",
    AREA_SIGNAL: "Name the specific observable that triggers the pattern next time",
    AREA_MERGE: "Search existing entries and merge same-root-cause symptoms instead of duplicating",
    AREA_RULE: "State the next-time action in every entry, non-negotiable",
}


def _event_narration(code: str) -> bool:
    return bool(re.search(r"(?i)(entry|log|learn)", code)) and bool(
        re.search(r"(?i)(fixed.*bug.*in|implemented.*successfully|diary|event.*narration)", code)
    ) and not bool(re.search(r"(?i)(root cause|pattern|signal)", code))


def _commit_copy_paste(code: str) -> bool:
    return bool(re.search(r"(?i)(entry|commit|message)", code)) and bool(
        re.search(r"(?i)(commit.*message.*copied|copy.*commit.*verbatim|entry.*from.*commit.*text)", code)
    ) and not bool(re.search(r"(?i)(extracted|pattern.*written)", code))


def _entry_per_commit(code: str) -> bool:
    return bool(re.search(r"(?i)(entry|commit)", code)) and bool(
        re.search(r"(?i)(entry.*for.*every.*commit|write.*entry.*each.*commit)", code)
    ) and not bool(re.search(r"(?i)(pattern.*emerged|only.*when.*pattern)", code))


def _transferable_missing(code: str) -> bool:
    return bool(re.search(r"(?i)(entry|rule|pattern)", code)) and bool(
        re.search(r"(?i)(no.*next.*time|skip.*transferable|without.*transferable|diary.*only)", code)
    ) and not bool(re.search(r"(?i)(next time|transferable)", code))


def _duplicate_entries(code: str) -> bool:
    return bool(re.search(r"(?i)(entry|pattern|duplicate)", code)) and bool(
        re.search(r"(?i)(duplicate.*same.*pattern|new.*entry.*same.*root.*cause|no.*search.*existing)", code)
    ) and not bool(re.search(r"(?i)(merged|search.*existing|bole)", code))


def _shallow_entry(code: str) -> bool:
    return bool(re.search(r"(?i)(entry|pattern)", code)) and bool(
        re.search(r"(?i)(too.*shallow|no.*root.*cause|symptom.*only|surface.*level)", code)
    ) and not bool(re.search(r"(?i)(root cause|deep.*enough)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "event_narration": "Entry narrates an event ('fixed a bug in X') instead of extracting a pattern",
    "commit_copy_paste": "Entry copies the git commit message verbatim instead of extracting why it matters",
    "entry_per_commit": "An entry is written for every commit instead of only when a pattern emerges",
    "transferable_missing": "Entry skips the transferable next-time sentence and stays a diary",
    "duplicate_entries": "The same pattern is duplicated under different titles without searching existing entries",
    "shallow_entry": "Entry records only the symptom without reaching the root cause",
}

_ANTI_CHECKS = {
    "event_narration": _event_narration,
    "commit_copy_paste": _commit_copy_paste,
    "entry_per_commit": _entry_per_commit,
    "transferable_missing": _transferable_missing,
    "duplicate_entries": _duplicate_entries,
    "shallow_entry": _shallow_entry,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_SELECTION: ("when to write", "threshold", "trigger", "skip"),
        AREA_EXTRACTION: ("root cause", "why", "debug", "failure"),
        AREA_GENERALIZATION: ("generalize", "class of problem", "pattern class"),
        AREA_SIGNAL: ("signal", "recognize", "observable"),
        AREA_MERGE: ("merge", "duplicate", "bole", "existing entries"),
        AREA_RULE: ("transferable", "next time", "rule"),
    }
    for area in (AREA_SELECTION, AREA_EXTRACTION, AREA_GENERALIZATION,
                 AREA_SIGNAL, AREA_MERGE, AREA_RULE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SELECTION


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SELECTION])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def growth_log_patterns_entry_selection_decision(ok: bool) -> dict:
    """Decide the entry_selection decision.

    Grounded in the growth_log_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"entry_selection": bool, "reason": str}``.
    """
    if ok:
        return {"entry_selection": True, "reason": "Write an entry only when a pattern emerged, not for every task"}
    return {"entry_selection": False, "reason": "the entry_selection idiom is not satisfied"}
def growth_log_patterns_failure_extraction_decision(ok: bool) -> dict:
    """Decide the failure_extraction decision.

    Grounded in the growth_log_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"failure_extraction": bool, "reason": str}``.
    """
    if ok:
        return {"failure_extraction": True, "reason": "Ask why until the root cause is isolated from the symptom"}
    return {"failure_extraction": False, "reason": "the failure_extraction idiom is not satisfied"}
def growth_log_patterns_pattern_generalization_decision(ok: bool) -> dict:
    """Decide the pattern_generalization decision.

    Grounded in the growth_log_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"pattern_generalization": bool, "reason": str}``.
    """
    if ok:
        return {"pattern_generalization": True, "reason": "Generalize the incident into a class of problem before writing the rule"}
    return {"pattern_generalization": False, "reason": "the pattern_generalization idiom is not satisfied"}
def growth_log_patterns_signal_naming_decision(ok: bool) -> dict:
    """Decide the signal_naming decision.

    Grounded in the growth_log_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"signal_naming": bool, "reason": str}``.
    """
    if ok:
        return {"signal_naming": True, "reason": "Name the specific observable that triggers the pattern next time"}
    return {"signal_naming": False, "reason": "the signal_naming idiom is not satisfied"}
def growth_log_patterns_duplicate_merge_decision(ok: bool) -> dict:
    """Decide the duplicate_merge decision.

    Grounded in the growth_log_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"duplicate_merge": bool, "reason": str}``.
    """
    if ok:
        return {"duplicate_merge": True, "reason": "Search existing entries and merge same-root-cause symptoms instead of duplicating"}
    return {"duplicate_merge": False, "reason": "the duplicate_merge idiom is not satisfied"}
def growth_log_patterns_transferable_rule_decision(ok: bool) -> dict:
    """Decide the transferable_rule decision.

    Grounded in the growth_log_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"transferable_rule": bool, "reason": str}``.
    """
    if ok:
        return {"transferable_rule": True, "reason": "State the next-time action in every entry, non-negotiable"}
    return {"transferable_rule": False, "reason": "the transferable_rule idiom is not satisfied"}
def growth_log_patterns_anti_event_narration_decision(clean: bool) -> dict:
    """Decide the growth_log_patterns anti-event_narration decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Entry narrates an event ('fixed a bug in X') instead of extracting a pattern"}
    return {"clean": False, "reason": "anti-pattern present: Entry narrates an event ('fixed a bug in X') instead of extracting a pattern"}
def growth_log_patterns_anti_commit_copy_paste_decision(clean: bool) -> dict:
    """Decide the growth_log_patterns anti-commit_copy_paste decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Entry copies the git commit message verbatim instead of extracting why it matters"}
    return {"clean": False, "reason": "anti-pattern present: Entry copies the git commit message verbatim instead of extracting why it matters"}
def growth_log_patterns_anti_entry_per_commit_decision(clean: bool) -> dict:
    """Decide the growth_log_patterns anti-entry_per_commit decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: An entry is written for every commit instead of only when a pattern emerges"}
    return {"clean": False, "reason": "anti-pattern present: An entry is written for every commit instead of only when a pattern emerges"}
def growth_log_patterns_anti_transferable_missing_decision(clean: bool) -> dict:
    """Decide the growth_log_patterns anti-transferable_missing decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Entry skips the transferable next-time sentence and stays a diary"}
    return {"clean": False, "reason": "anti-pattern present: Entry skips the transferable next-time sentence and stays a diary"}
def growth_log_patterns_anti_duplicate_entries_decision(clean: bool) -> dict:
    """Decide the growth_log_patterns anti-duplicate_entries decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The same pattern is duplicated under different titles without searching existing entries"}
    return {"clean": False, "reason": "anti-pattern present: The same pattern is duplicated under different titles without searching existing entries"}
def growth_log_patterns_anti_shallow_entry_decision(clean: bool) -> dict:
    """Decide the growth_log_patterns anti-shallow_entry decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Entry records only the symptom without reaching the root cause"}
    return {"clean": False, "reason": "anti-pattern present: Entry records only the symptom without reaching the root cause"}


@dataclass(frozen=True)
class GrowthLogReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_growth_log_code(code: str) -> GrowthLogReview:
    area = classify_pattern_area(code)
    return GrowthLogReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: GrowthLogReview) -> str:
    lines = [
        "# Growth Log Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
