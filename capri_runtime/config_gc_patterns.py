"""Config GC patterns core (S666).

Deterministic, stdlib-only model of ECC's `config-gc` skill: garbage collection for a Claude Code config that scans for stale items and cleans them with a human in the loop and an undo path The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (bulk_approval, hard_delete_first, old_means_dead, memory_by_truncation, outside_scope_touch, no_gc_log);
* ``ConfigGCReview`` / ``review_config_gc_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_SCAN", "AREA_RANK", "AREA_CONFIRM", "AREA_SOFTDELETE", "AREA_LOG", "AREA_REPORT",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ConfigGCReview", "review_config_gc_code", "format_review",
]

AREA_SCAN = "scan_channels"
AREA_RANK = "rank_candidates"
AREA_CONFIRM = "confirm_each"
AREA_SOFTDELETE = "soft_delete"
AREA_LOG = "gc_log"
AREA_REPORT = "report_run"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SCAN: 'Scan channels: scan skills, memory, hooks, permissions, and caches for staleness',
    AREA_RANK: 'Rank candidates: rank by confidence and present a candidate table',
    AREA_CONFIRM: 'Confirm each: confirm each candidate deletion one by one',
    AREA_SOFTDELETE: 'Soft delete: rename or move to trash before any real deletion',
    AREA_LOG: 'GC log: log every action with an undo path',
    AREA_REPORT: 'Report run: report reclaimed size and the next review date',
}

IDIOMS: Dict[str, str] = {
    AREA_SCAN: 'Scan every channel for stale and redundant items',
    AREA_RANK: 'Rank candidates by confidence and present a table',
    AREA_CONFIRM: 'Confirm each candidate deletion one by one',
    AREA_SOFTDELETE: 'Soft-delete before hard-deleting, always',
    AREA_LOG: 'Log every GC action with its undo instruction',
    AREA_REPORT: 'Report reclaimed size and suggest the next review',
}

ANTI_PATTERNS: Dict[str, str] = {
    'bulk_approval': 'Approve deletion in bulk for many items at once',
    'hard_delete_first': 'Hard-delete items on the first pass without an undo path',
    'old_means_dead': 'Treat old items as dead without human confirmation',
    'memory_by_truncation': 'Merge contradicting memory files by deleting the longer one',
    'outside_scope_touch': 'Cleanup touching files outside the config scope',
    'no_gc_log': 'Perform a cleanup run without logging the actions taken',
}

def _check_bulk_approval(code: str) -> bool:
    if not re.search(r"deletion\ approved\ in\ bulk\ for\ many\ items\ at\ once", code, re.IGNORECASE):
        return False
    return not re.search(r"\beach\ candidate\ confirmed\ one\ by\ one\b", code, re.IGNORECASE)

def _check_hard_delete_first(code: str) -> bool:
    if not re.search(r"items\ hard\-deleted\ on\ the\ first\ pass\ without\ an\ undo\ path", code, re.IGNORECASE):
        return False
    return not re.search(r"\bitems\ soft\-deleted\ with\ an\ undo\ path\ first\b", code, re.IGNORECASE)

def _check_old_means_dead(code: str) -> bool:
    if not re.search(r"old\ items\ treated\ as\ dead\ without\ human\ confirmation", code, re.IGNORECASE):
        return False
    return not re.search(r"\bage\ treated\ as\ a\ signal\ pending\ human\ confirmation\b", code, re.IGNORECASE)

def _check_memory_by_truncation(code: str) -> bool:
    if not re.search(r"contradicting\ memory\ files\ merged\ by\ deleting\ the\ longer\ one", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcontradicting\ memory\ merged\ by\ reading\ both\ and\ keeping\ newer\ truth\b", code, re.IGNORECASE)

def _check_outside_scope_touch(code: str) -> bool:
    if not re.search(r"cleanup\ touching\ files\ outside\ the\ config\ scope", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcleanup\ confined\ to\ the\ config\ directory\b", code, re.IGNORECASE)

def _check_no_gc_log(code: str) -> bool:
    if not re.search(r"a\ cleanup\ run\ performed\ without\ logging\ the\ actions\ taken", code, re.IGNORECASE):
        return False
    return not re.search(r"\bevery\ cleanup\ run\ logged\ with\ undo\ instructions\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'bulk_approval': _check_bulk_approval,
    'hard_delete_first': _check_hard_delete_first,
    'old_means_dead': _check_old_means_dead,
    'memory_by_truncation': _check_memory_by_truncation,
    'outside_scope_touch': _check_outside_scope_touch,
    'no_gc_log': _check_no_gc_log
}

_CLASSIFY_SIGNALS = {
    AREA_SCAN: ['scan every channel', 'stale and redundant'],
    AREA_RANK: ['rank candidates', 'present a table'],
    AREA_CONFIRM: ['confirm each candidate', 'individually'],
    AREA_SOFTDELETE: ['move confirmed', 'to trash first', 'rename or move'],
    AREA_LOG: ['gc log', 'undo steps'],
    AREA_REPORT: ['reclaimed size', 'next review'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_SCAN, AREA_RANK, AREA_CONFIRM, AREA_SOFTDELETE, AREA_LOG, AREA_REPORT):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_SCAN


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SCAN])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class ConfigGCReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_config_gc_code(code: str) -> ConfigGCReview:
    area = classify_pattern_area(code)
    return ConfigGCReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: ConfigGCReview) -> str:
    lines = ["# Config GC Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
