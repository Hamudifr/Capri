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
"config_gc_patterns_scan_channels_decision", "config_gc_patterns_rank_candidates_decision", "config_gc_patterns_confirm_each_decision", "config_gc_patterns_soft_delete_decision", "config_gc_patterns_gc_log_decision", "config_gc_patterns_report_run_decision", "config_gc_patterns_anti_bulk_approval_decision", "config_gc_patterns_anti_hard_delete_first_decision", "config_gc_patterns_anti_old_means_dead_decision", "config_gc_patterns_anti_memory_by_truncation_decision", "config_gc_patterns_anti_outside_scope_touch_decision", "config_gc_patterns_anti_no_gc_log_decision", ]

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


def config_gc_patterns_scan_channels_decision(ok: bool) -> dict:
    """Decide the scan_channels decision.

    Grounded in the config_gc_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"scan_channels": bool, "reason": str}``.
    """
    if ok:
        return {"scan_channels": True, "reason": "Scan every channel for stale and redundant items"}
    return {"scan_channels": False, "reason": "the scan_channels idiom is not satisfied"}
def config_gc_patterns_rank_candidates_decision(ok: bool) -> dict:
    """Decide the rank_candidates decision.

    Grounded in the config_gc_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"rank_candidates": bool, "reason": str}``.
    """
    if ok:
        return {"rank_candidates": True, "reason": "Rank candidates by confidence and present a table"}
    return {"rank_candidates": False, "reason": "the rank_candidates idiom is not satisfied"}
def config_gc_patterns_confirm_each_decision(ok: bool) -> dict:
    """Decide the confirm_each decision.

    Grounded in the config_gc_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"confirm_each": bool, "reason": str}``.
    """
    if ok:
        return {"confirm_each": True, "reason": "Confirm each candidate deletion one by one"}
    return {"confirm_each": False, "reason": "the confirm_each idiom is not satisfied"}
def config_gc_patterns_soft_delete_decision(ok: bool) -> dict:
    """Decide the soft_delete decision.

    Grounded in the config_gc_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"soft_delete": bool, "reason": str}``.
    """
    if ok:
        return {"soft_delete": True, "reason": "Soft-delete before hard-deleting, always"}
    return {"soft_delete": False, "reason": "the soft_delete idiom is not satisfied"}
def config_gc_patterns_gc_log_decision(ok: bool) -> dict:
    """Decide the gc_log decision.

    Grounded in the config_gc_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"gc_log": bool, "reason": str}``.
    """
    if ok:
        return {"gc_log": True, "reason": "Log every GC action with its undo instruction"}
    return {"gc_log": False, "reason": "the gc_log idiom is not satisfied"}
def config_gc_patterns_report_run_decision(ok: bool) -> dict:
    """Decide the report_run decision.

    Grounded in the config_gc_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"report_run": bool, "reason": str}``.
    """
    if ok:
        return {"report_run": True, "reason": "Report reclaimed size and suggest the next review"}
    return {"report_run": False, "reason": "the report_run idiom is not satisfied"}
def config_gc_patterns_anti_bulk_approval_decision(clean: bool) -> dict:
    """Decide the config_gc_patterns anti-bulk_approval decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Approve deletion in bulk for many items at once"}
    return {"clean": False, "reason": "anti-pattern present: Approve deletion in bulk for many items at once"}
def config_gc_patterns_anti_hard_delete_first_decision(clean: bool) -> dict:
    """Decide the config_gc_patterns anti-hard_delete_first decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Hard-delete items on the first pass without an undo path"}
    return {"clean": False, "reason": "anti-pattern present: Hard-delete items on the first pass without an undo path"}
def config_gc_patterns_anti_old_means_dead_decision(clean: bool) -> dict:
    """Decide the config_gc_patterns anti-old_means_dead decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Treat old items as dead without human confirmation"}
    return {"clean": False, "reason": "anti-pattern present: Treat old items as dead without human confirmation"}
def config_gc_patterns_anti_memory_by_truncation_decision(clean: bool) -> dict:
    """Decide the config_gc_patterns anti-memory_by_truncation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Merge contradicting memory files by deleting the longer one"}
    return {"clean": False, "reason": "anti-pattern present: Merge contradicting memory files by deleting the longer one"}
def config_gc_patterns_anti_outside_scope_touch_decision(clean: bool) -> dict:
    """Decide the config_gc_patterns anti-outside_scope_touch decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Cleanup touching files outside the config scope"}
    return {"clean": False, "reason": "anti-pattern present: Cleanup touching files outside the config scope"}
def config_gc_patterns_anti_no_gc_log_decision(clean: bool) -> dict:
    """Decide the config_gc_patterns anti-no_gc_log decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Perform a cleanup run without logging the actions taken"}
    return {"clean": False, "reason": "anti-pattern present: Perform a cleanup run without logging the actions taken"}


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
