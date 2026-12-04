"""Delivery Gate patterns core (S675).

Deterministic, stdlib-only model of ECC's `delivery-gate` skill: a deterministic delivery gate on a Stop hook that checks rationalizations, learning freshness, disk space, and bounds blocks The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (rationalization_block, stale_libs_ignored, disk_check_skipped, no_stop_bound, growth_log_skipped, inference_in_gate);
* ``DeliveryGateReview`` / ``review_delivery_gate_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_RATIONALIZE", "AREA_LEARNING", "AREA_DISK", "AREA_BOUND", "AREA_GROWTH", "AREA_DETERMINISTIC",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "DeliveryGateReview", "review_delivery_gate_code", "format_review",
"delivery_gate_patterns_rationalization_check_decision", "delivery_gate_patterns_learning_freshness_decision", "delivery_gate_patterns_disk_space_check_decision", "delivery_gate_patterns_stop_bound_decision", "delivery_gate_patterns_growth_log_decision", "delivery_gate_patterns_deterministic_gate_decision", "delivery_gate_patterns_anti_rationalization_block_decision", "delivery_gate_patterns_anti_stale_libs_ignored_decision", "delivery_gate_patterns_anti_disk_check_skipped_decision", "delivery_gate_patterns_anti_no_stop_bound_decision", "delivery_gate_patterns_anti_growth_log_skipped_decision", "delivery_gate_patterns_anti_inference_in_gate_decision", ]

AREA_RATIONALIZE = "rationalization_check"
AREA_LEARNING = "learning_freshness"
AREA_DISK = "disk_space_check"
AREA_BOUND = "stop_bound"
AREA_GROWTH = "growth_log"
AREA_DETERMINISTIC = "deterministic_gate"

PATTERN_AREAS: Dict[str, str] = {
    AREA_RATIONALIZE: 'Rationalization check: check rationalization patterns in the transcript tail',
    AREA_LEARNING: 'Learning freshness: verify learning library freshness on complex tasks',
    AREA_DISK: 'Disk space check: check disk space on every stop hook run',
    AREA_BOUND: 'Stop bound: bound the hook to block a stop at most once',
    AREA_GROWTH: 'Growth log: require growth-log updates on complex tasks',
    AREA_DETERMINISTIC: 'Deterministic gate: keep gate checks deterministic without AI inference',
}

IDIOMS: Dict[str, str] = {
    AREA_RATIONALIZE: 'Check rationalization patterns in the transcript tail',
    AREA_LEARNING: 'Verify learning library freshness on complex tasks',
    AREA_DISK: 'Check disk space on every stop hook run',
    AREA_BOUND: 'Bound the hook to block a stop at most once',
    AREA_GROWTH: 'Require growth-log updates on complex tasks',
    AREA_DETERMINISTIC: 'Keep gate checks deterministic without AI inference',
}

ANTI_PATTERNS: Dict[str, str] = {
    'rationalization_block': 'Treat a rationalization pattern as a blocking condition',
    'stale_libs_ignored': 'Ignore stale learning libraries on a complex task',
    'disk_check_skipped': 'Skip the disk space check on a stop hook',
    'no_stop_bound': 'Block a stop without a bound on repeated blocks',
    'growth_log_skipped': 'Skip growth-log updates while other libraries are touched',
    'inference_in_gate': 'Use AI inference inside the mechanical gate checks',
}

def _check_rationalization_block(code: str) -> bool:
    if not re.search(r"a\ rationalization\ pattern\ treated\ as\ a\ blocking\ condition", code, re.IGNORECASE):
        return False
    return not re.search(r"\brationalizations\ warned\ on\ without\ blocking\b", code, re.IGNORECASE)

def _check_stale_libs_ignored(code: str) -> bool:
    if not re.search(r"stale\ learning\ libraries\ ignored\ on\ a\ complex\ task", code, re.IGNORECASE):
        return False
    return not re.search(r"\bstale\ learning\ libraries\ checked\ on\ complex\ tasks\b", code, re.IGNORECASE)

def _check_disk_check_skipped(code: str) -> bool:
    if not re.search(r"the\ disk\ space\ check\ skipped\ on\ a\ stop\ hook", code, re.IGNORECASE):
        return False
    return not re.search(r"\bdisk\ space\ verified\ on\ every\ stop\ hook\ run\b", code, re.IGNORECASE)

def _check_no_stop_bound(code: str) -> bool:
    if not re.search(r"the\ hook\ blocking\ a\ stop\ without\ a\ bound\ on\ repeated\ blocks", code, re.IGNORECASE):
        return False
    return not re.search(r"\bthe\ hook\ bound\ to\ block\ a\ given\ stop\ at\ most\ once\b", code, re.IGNORECASE)

def _check_growth_log_skipped(code: str) -> bool:
    if not re.search(r"growth\-log\ updates\ skipped\ while\ other\ libraries\ are\ touched", code, re.IGNORECASE):
        return False
    return not re.search(r"\bgrowth\-log\ updated\ on\ complex\ tasks\ before\ passing\b", code, re.IGNORECASE)

def _check_inference_in_gate(code: str) -> bool:
    if not re.search(r"ai\ inference\ used\ inside\ the\ mechanical\ gate\ checks", code, re.IGNORECASE):
        return False
    return not re.search(r"\bgate\ checks\ kept\ deterministic\ with\ no\ ai\ inference\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'rationalization_block': _check_rationalization_block,
    'stale_libs_ignored': _check_stale_libs_ignored,
    'disk_check_skipped': _check_disk_check_skipped,
    'no_stop_bound': _check_no_stop_bound,
    'growth_log_skipped': _check_growth_log_skipped,
    'inference_in_gate': _check_inference_in_gate
}

_CLASSIFY_SIGNALS = {
    AREA_RATIONALIZE: ['rationalization patterns', 'transcript tail'],
    AREA_LEARNING: ['learning library', 'freshness on'],
    AREA_DISK: ['disk space on', 'stop hook run'],
    AREA_BOUND: ['at most once', 'bound to block'],
    AREA_GROWTH: ['growth-log updates', 'growth-log updated'],
    AREA_DETERMINISTIC: ['without ai inference', 'deterministic'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_RATIONALIZE, AREA_LEARNING, AREA_DISK, AREA_BOUND, AREA_GROWTH, AREA_DETERMINISTIC):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_RATIONALIZE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_RATIONALIZE])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def delivery_gate_patterns_rationalization_check_decision(ok: bool) -> dict:
    """Decide the rationalization_check decision.

    Grounded in the delivery_gate_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"rationalization_check": bool, "reason": str}``.
    """
    if ok:
        return {"rationalization_check": True, "reason": "Check rationalization patterns in the transcript tail"}
    return {"rationalization_check": False, "reason": "the rationalization_check idiom is not satisfied"}
def delivery_gate_patterns_learning_freshness_decision(ok: bool) -> dict:
    """Decide the learning_freshness decision.

    Grounded in the delivery_gate_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"learning_freshness": bool, "reason": str}``.
    """
    if ok:
        return {"learning_freshness": True, "reason": "Verify learning library freshness on complex tasks"}
    return {"learning_freshness": False, "reason": "the learning_freshness idiom is not satisfied"}
def delivery_gate_patterns_disk_space_check_decision(ok: bool) -> dict:
    """Decide the disk_space_check decision.

    Grounded in the delivery_gate_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"disk_space_check": bool, "reason": str}``.
    """
    if ok:
        return {"disk_space_check": True, "reason": "Check disk space on every stop hook run"}
    return {"disk_space_check": False, "reason": "the disk_space_check idiom is not satisfied"}
def delivery_gate_patterns_stop_bound_decision(ok: bool) -> dict:
    """Decide the stop_bound decision.

    Grounded in the delivery_gate_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"stop_bound": bool, "reason": str}``.
    """
    if ok:
        return {"stop_bound": True, "reason": "Bound the hook to block a stop at most once"}
    return {"stop_bound": False, "reason": "the stop_bound idiom is not satisfied"}
def delivery_gate_patterns_growth_log_decision(ok: bool) -> dict:
    """Decide the growth_log decision.

    Grounded in the delivery_gate_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"growth_log": bool, "reason": str}``.
    """
    if ok:
        return {"growth_log": True, "reason": "Require growth-log updates on complex tasks"}
    return {"growth_log": False, "reason": "the growth_log idiom is not satisfied"}
def delivery_gate_patterns_deterministic_gate_decision(ok: bool) -> dict:
    """Decide the deterministic_gate decision.

    Grounded in the delivery_gate_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"deterministic_gate": bool, "reason": str}``.
    """
    if ok:
        return {"deterministic_gate": True, "reason": "Keep gate checks deterministic without AI inference"}
    return {"deterministic_gate": False, "reason": "the deterministic_gate idiom is not satisfied"}
def delivery_gate_patterns_anti_rationalization_block_decision(clean: bool) -> dict:
    """Decide the delivery_gate_patterns anti-rationalization_block decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Treat a rationalization pattern as a blocking condition"}
    return {"clean": False, "reason": "anti-pattern present: Treat a rationalization pattern as a blocking condition"}
def delivery_gate_patterns_anti_stale_libs_ignored_decision(clean: bool) -> dict:
    """Decide the delivery_gate_patterns anti-stale_libs_ignored decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Ignore stale learning libraries on a complex task"}
    return {"clean": False, "reason": "anti-pattern present: Ignore stale learning libraries on a complex task"}
def delivery_gate_patterns_anti_disk_check_skipped_decision(clean: bool) -> dict:
    """Decide the delivery_gate_patterns anti-disk_check_skipped decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Skip the disk space check on a stop hook"}
    return {"clean": False, "reason": "anti-pattern present: Skip the disk space check on a stop hook"}
def delivery_gate_patterns_anti_no_stop_bound_decision(clean: bool) -> dict:
    """Decide the delivery_gate_patterns anti-no_stop_bound decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Block a stop without a bound on repeated blocks"}
    return {"clean": False, "reason": "anti-pattern present: Block a stop without a bound on repeated blocks"}
def delivery_gate_patterns_anti_growth_log_skipped_decision(clean: bool) -> dict:
    """Decide the delivery_gate_patterns anti-growth_log_skipped decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Skip growth-log updates while other libraries are touched"}
    return {"clean": False, "reason": "anti-pattern present: Skip growth-log updates while other libraries are touched"}
def delivery_gate_patterns_anti_inference_in_gate_decision(clean: bool) -> dict:
    """Decide the delivery_gate_patterns anti-inference_in_gate decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Use AI inference inside the mechanical gate checks"}
    return {"clean": False, "reason": "anti-pattern present: Use AI inference inside the mechanical gate checks"}


@dataclass(frozen=True)
class DeliveryGateReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_delivery_gate_code(code: str) -> DeliveryGateReview:
    area = classify_pattern_area(code)
    return DeliveryGateReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: DeliveryGateReview) -> str:
    lines = ["# Delivery Gate Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
