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
]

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
