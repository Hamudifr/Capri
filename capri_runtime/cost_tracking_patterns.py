"""Cost Tracking patterns core (S525).

Deterministic, stdlib-only model of ECC's `cost-tracking` skill:
transparent, repeatable cost observability using the locally appended
`~/.claude/metrics/costs.jsonl` log, independent of Claude Code's
automatic display. Summarise the **latest entry per session** and
group it per day. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> cost area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (sum all rows per session, missing reset, all zero,
  no day grouping, wrong period, raw parsing, estimate-only, no
  uncertainty note);
* ``CostTrackingReview`` / ``review_cost_tracking_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_LOG", "AREA_DETECT", "AREA_SUMMARY", "AREA_DAY", "AREA_PERIOD", "AREA_UNCERTAINTY",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "CostTrackingReview", "review_cost_tracking_code", "format_review",
"cost_tracking_patterns_append_only_log_decision", "cost_tracking_patterns_session_detection_decision", "cost_tracking_patterns_latest_row_per_session_decision", "cost_tracking_patterns_per_day_grouping_decision", "cost_tracking_patterns_time_period_correct_decision", "cost_tracking_patterns_uncertainty_notes_decision", "cost_tracking_patterns_anti_sum_all_rows_decision", "cost_tracking_patterns_anti_missing_reset_decision", "cost_tracking_patterns_anti_all_zero_decision", "cost_tracking_patterns_anti_no_day_grouping_decision", "cost_tracking_patterns_anti_wrong_period_decision", "cost_tracking_patterns_anti_raw_parsing_decision", "cost_tracking_patterns_anti_estimate_only_decision", "cost_tracking_patterns_anti_no_uncertainty_decision", ]

AREA_LOG = "append_only_log"
AREA_DETECT = "session_detection"
AREA_SUMMARY = "latest_row_per_session"
AREA_DAY = "per_day_grouping"
AREA_PERIOD = "time_period_correct"
AREA_UNCERTAINTY = "uncertainty_notes"

PATTERN_AREAS: Dict[str, str] = {
    AREA_LOG: "Append-only log: ~/.claude/metrics/costs.jsonl, one line per snapshot",
    AREA_DETECT: "Session detection: each row carries a session identifier",
    AREA_SUMMARY: "Summary: use the latest row per session; never sum stale rows",
    AREA_DAY: "Per-day grouping: group totals by the day the spend occurred",
    AREA_PERIOD: "Period correctness: report the exact requested time range",
    AREA_UNCERTAINTY: "Uncertainty: mark heuristic estimates explicitly as estimates",
}

IDIOMS: Dict[str, str] = {
    AREA_LOG: "Read the append-only costs.jsonl log as the source of truth",
    AREA_DETECT: "Identify sessions from the row's session identifier",
    AREA_SUMMARY: "Sum only the latest row per session",
    AREA_DAY: "Group totals per day before reporting",
    AREA_PERIOD: "State and honour the exact requested period",
    AREA_UNCERTAINTY: "Label any estimate and state its uncertainty",
}


def _sum_all_rows(code: str) -> bool:
    return bool(re.search(r"(?i)(cost|jsonl|row|snapshot|session)", code)) and bool(
        re.search(r"(?i)(sum.*all.*row|sum.*every.*row|add.*all.*snapshots)", code)
    ) and not bool(re.search(r"(?i)(latest.*row|latest.*snapshot|latest.*per.*session)", code))


def _missing_reset(code: str) -> bool:
    return bool(re.search(r"(?i)(session|row)", code)) and bool(
        re.search(r"(?i)(no.*reset|ignore.*reset|reset.*missing)", code)
    ) and not bool(re.search(r"(?i)(detect.*reset|handle.*reset)", code))


def _all_zero(code: str) -> bool:
    return bool(re.search(r"(?i)(cost|total|sum)", code)) and bool(
        re.search(r"(?i)(all.*zero|force.*zero|assume.*zero)", code)
    ) and not bool(re.search(r"(?i)(compute.*actual|from.*jsonl|real.*total)", code))


def _no_day_grouping(code: str) -> bool:
    return bool(re.search(r"(?i)(cost|summary)", code)) and bool(
        re.search(r"(?i)(no.*day.*group|skip.*day.*group|per.*day.*missing)", code)
    ) and not bool(re.search(r"(?i)(group.*by.*day|per.*day)", code))


def _wrong_period(code: str) -> bool:
    return bool(re.search(r"(?i)(period|week|month|day)", code)) and bool(
        re.search(r"(?i)(wrong.*period|ignore.*period|misreport.*period)", code)
    ) and not bool(re.search(r"(?i)(exact.*period|requested.*period)", code))


def _raw_parsing(code: str) -> bool:
    return bool(re.search(r"(?i)(jsonl|cost)", code)) and bool(
        re.search(r"(?i)(raw.*parsing|no.*schema|ignore.*schema)", code)
    ) and not bool(re.search(r"(?i)(parse.*jsonl|expected.*schema|handle.*schema)", code))


def _estimate_only(code: str) -> bool:
    return bool(re.search(r"(?i)(cost|total)", code)) and bool(
        re.search(r"(?i)(estimate.*only|estimate.*presented.*as.*actual|guess.*total)", code)
    ) and not bool(re.search(r"(?i)(estimate.*labeled|estimate.*note)", code))


def _no_uncertainty(code: str) -> bool:
    return bool(re.search(r"(?i)(estimate|cost)", code)) and bool(
        re.search(r"(?i)(no.*uncertainty|ignore.*uncertainty|uncertainty.*omitted)", code)
    ) and not bool(re.search(r"(?i)(state.*uncertainty|uncertainty.*note)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "sum_all_rows": "Summing every snapshot row per session instead of the latest",
    "missing_reset": "Missing session-reset handling when a reset occurs",
    "all_zero": "Forcing or assuming all cost values are zero",
    "no_day_grouping": "Summing costs without grouping per day",
    "wrong_period": "Reporting a cost over the wrong period",
    "raw_parsing": "Parsing costs.jsonl without handling the row schema",
    "estimate_only": "Presenting an estimate as the actual cost",
    "no_uncertainty": "Omitting the uncertainty of an estimate",
}
_ANTI_CHECKS = {
    "sum_all_rows": _sum_all_rows,
    "missing_reset": _missing_reset,
    "all_zero": _all_zero,
    "no_day_grouping": _no_day_grouping,
    "wrong_period": _wrong_period,
    "raw_parsing": _raw_parsing,
    "estimate_only": _estimate_only,
    "no_uncertainty": _no_uncertainty,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_LOG: ("append only log", "append-only", "costs.jsonl", "snapshot"),
        AREA_DETECT: ("session detection", "session identifier", "detect session"),
        AREA_SUMMARY: ("latest row per session", "latest row", "summary", "reset"),
        AREA_DAY: ("per day grouping", "group by day", "day grouping", "per day"),
        AREA_PERIOD: ("period", "time period", "week", "month"),
        AREA_UNCERTAINTY: ("uncertainty", "estimate", "heuristic"),
    }
    for area in (AREA_LOG, AREA_DETECT, AREA_SUMMARY, AREA_DAY, AREA_PERIOD, AREA_UNCERTAINTY):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_LOG


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_LOG])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def cost_tracking_patterns_append_only_log_decision(ok: bool) -> dict:
    """Decide the append_only_log decision.

    Grounded in the cost_tracking_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"append_only_log": bool, "reason": str}``.
    """
    if ok:
        return {"append_only_log": True, "reason": "Read the append-only costs.jsonl log as the source of truth"}
    return {"append_only_log": False, "reason": "the append_only_log idiom is not satisfied"}
def cost_tracking_patterns_session_detection_decision(ok: bool) -> dict:
    """Decide the session_detection decision.

    Grounded in the cost_tracking_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"session_detection": bool, "reason": str}``.
    """
    if ok:
        return {"session_detection": True, "reason": "Identify sessions from the row's session identifier"}
    return {"session_detection": False, "reason": "the session_detection idiom is not satisfied"}
def cost_tracking_patterns_latest_row_per_session_decision(ok: bool) -> dict:
    """Decide the latest_row_per_session decision.

    Grounded in the cost_tracking_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"latest_row_per_session": bool, "reason": str}``.
    """
    if ok:
        return {"latest_row_per_session": True, "reason": "Sum only the latest row per session"}
    return {"latest_row_per_session": False, "reason": "the latest_row_per_session idiom is not satisfied"}
def cost_tracking_patterns_per_day_grouping_decision(ok: bool) -> dict:
    """Decide the per_day_grouping decision.

    Grounded in the cost_tracking_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"per_day_grouping": bool, "reason": str}``.
    """
    if ok:
        return {"per_day_grouping": True, "reason": "Group totals per day before reporting"}
    return {"per_day_grouping": False, "reason": "the per_day_grouping idiom is not satisfied"}
def cost_tracking_patterns_time_period_correct_decision(ok: bool) -> dict:
    """Decide the time_period_correct decision.

    Grounded in the cost_tracking_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"time_period_correct": bool, "reason": str}``.
    """
    if ok:
        return {"time_period_correct": True, "reason": "State and honour the exact requested period"}
    return {"time_period_correct": False, "reason": "the time_period_correct idiom is not satisfied"}
def cost_tracking_patterns_uncertainty_notes_decision(ok: bool) -> dict:
    """Decide the uncertainty_notes decision.

    Grounded in the cost_tracking_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"uncertainty_notes": bool, "reason": str}``.
    """
    if ok:
        return {"uncertainty_notes": True, "reason": "Label any estimate and state its uncertainty"}
    return {"uncertainty_notes": False, "reason": "the uncertainty_notes idiom is not satisfied"}
def cost_tracking_patterns_anti_sum_all_rows_decision(clean: bool) -> dict:
    """Decide the cost_tracking_patterns anti-sum_all_rows decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Summing every snapshot row per session instead of the latest"}
    return {"clean": False, "reason": "anti-pattern present: Summing every snapshot row per session instead of the latest"}
def cost_tracking_patterns_anti_missing_reset_decision(clean: bool) -> dict:
    """Decide the cost_tracking_patterns anti-missing_reset decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Missing session-reset handling when a reset occurs"}
    return {"clean": False, "reason": "anti-pattern present: Missing session-reset handling when a reset occurs"}
def cost_tracking_patterns_anti_all_zero_decision(clean: bool) -> dict:
    """Decide the cost_tracking_patterns anti-all_zero decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Forcing or assuming all cost values are zero"}
    return {"clean": False, "reason": "anti-pattern present: Forcing or assuming all cost values are zero"}
def cost_tracking_patterns_anti_no_day_grouping_decision(clean: bool) -> dict:
    """Decide the cost_tracking_patterns anti-no_day_grouping decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Summing costs without grouping per day"}
    return {"clean": False, "reason": "anti-pattern present: Summing costs without grouping per day"}
def cost_tracking_patterns_anti_wrong_period_decision(clean: bool) -> dict:
    """Decide the cost_tracking_patterns anti-wrong_period decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Reporting a cost over the wrong period"}
    return {"clean": False, "reason": "anti-pattern present: Reporting a cost over the wrong period"}
def cost_tracking_patterns_anti_raw_parsing_decision(clean: bool) -> dict:
    """Decide the cost_tracking_patterns anti-raw_parsing decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Parsing costs.jsonl without handling the row schema"}
    return {"clean": False, "reason": "anti-pattern present: Parsing costs.jsonl without handling the row schema"}
def cost_tracking_patterns_anti_estimate_only_decision(clean: bool) -> dict:
    """Decide the cost_tracking_patterns anti-estimate_only decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Presenting an estimate as the actual cost"}
    return {"clean": False, "reason": "anti-pattern present: Presenting an estimate as the actual cost"}
def cost_tracking_patterns_anti_no_uncertainty_decision(clean: bool) -> dict:
    """Decide the cost_tracking_patterns anti-no_uncertainty decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Omitting the uncertainty of an estimate"}
    return {"clean": False, "reason": "anti-pattern present: Omitting the uncertainty of an estimate"}


@dataclass(frozen=True)
class CostTrackingReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_cost_tracking_code(code: str) -> CostTrackingReview:
    area = classify_pattern_area(code)
    return CostTrackingReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: CostTrackingReview) -> str:
    lines = ["# Cost Tracking Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
