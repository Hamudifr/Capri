"""Safety Guard patterns core (S736).

Deterministic, stdlib-only model of ECC's `safety-guard` skill: Guard against destructive operations with careful confirmation, freeze directory locks, and combined guard mode plus advisory enforcement and unlock control The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (unconfirmed_destructive, freeze_ignored, guard_write_anywhere, pattern_gap, blocking_assumed, no_unlock_path);
* ``SafetyGuardReview`` / ``review_safety_guard_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_CAREFUL", "AREA_FREEZE", "AREA_GUARD", "AREA_WATCH", "AREA_ENFORCE", "AREA_UNLOCK",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "SafetyGuardReview", "review_safety_guard_code", "format_review",
"safety_guard_patterns_careful_mode_decision", "safety_guard_patterns_freeze_mode_decision", "safety_guard_patterns_guard_mode_decision", "safety_guard_patterns_watched_patterns_decision", "safety_guard_patterns_enforcement_model_decision", "safety_guard_patterns_unlock_control_decision", "safety_guard_patterns_anti_unconfirmed_destructive_decision", "safety_guard_patterns_anti_freeze_ignored_decision", "safety_guard_patterns_anti_guard_write_anywhere_decision", "safety_guard_patterns_anti_pattern_gap_decision", "safety_guard_patterns_anti_blocking_assumed_decision", "safety_guard_patterns_anti_no_unlock_path_decision", ]

AREA_CAREFUL = "careful_mode"
AREA_FREEZE = "freeze_mode"
AREA_GUARD = "guard_mode"
AREA_WATCH = "watched_patterns"
AREA_ENFORCE = "enforcement_model"
AREA_UNLOCK = "unlock_control"

PATTERN_AREAS: Dict[str, str] = {
    AREA_CAREFUL: 'Careful mode: intercept destructive commands for confirmation before running',
    AREA_FREEZE: 'Freeze mode: lock file edits to one directory tree',
    AREA_GUARD: 'Guard mode: careful and freeze combined with read anywhere',
    AREA_WATCH: 'Watched patterns: the destructive command patterns watched for interception',
    AREA_ENFORCE: 'Enforcement model: advisory rules the agent applies itself',
    AREA_UNLOCK: 'Unlock control: stop applying the guard rules when told',
}

IDIOMS: Dict[str, str] = {
    AREA_CAREFUL: 'Stop and confirm before running destructive commands in careful mode',
    AREA_FREEZE: 'Freeze edits to the designated directory tree and explain out-of-scope changes',
    AREA_GUARD: 'Use guard mode to read anything but write only to the frozen directory',
    AREA_WATCH: 'Watch the destructive pattern list including force pushes and drop statements',
    AREA_ENFORCE: 'Treat the guard as advisory rules the agent applies itself',
    AREA_UNLOCK: 'Unlock by telling the agent to stop applying the guard rules',
}

ANTI_PATTERNS: Dict[str, str] = {
    'unconfirmed_destructive': 'Destructive command run without confirmation',
    'freeze_ignored': 'Edits outside the frozen directory',
    'guard_write_anywhere': 'Guard mode with writes anywhere',
    'pattern_gap': 'Destructive pattern not watched',
    'blocking_assumed': 'Advisory rules assumed to be blocking',
    'no_unlock_path': 'Guard applied with no unlock path',
}

def _check_unconfirmed_destructive(code: str) -> bool:
    if not re.search(r"destructive\ command\ run\ without\ confirmation\ in\ careful\ mode", code, re.IGNORECASE):
        return False
    return not re.search(r"\bdestructive\ command\ confirmed\ before\ running\ in\ careful\ mode\b", code, re.IGNORECASE)

def _check_freeze_ignored(code: str) -> bool:
    if not re.search(r"edits\ written\ outside\ the\ frozen\ directory\ tree", code, re.IGNORECASE):
        return False
    return not re.search(r"\bedits\ written\ only\ inside\ the\ frozen\ directory\ tree\b", code, re.IGNORECASE)

def _check_guard_write_anywhere(code: str) -> bool:
    if not re.search(r"guard\ mode\ active\ with\ writes\ allowed\ anywhere", code, re.IGNORECASE):
        return False
    return not re.search(r"\bguard\ mode\ active\ with\ writes\ limited\ to\ the\ frozen\ directory\b", code, re.IGNORECASE)

def _check_pattern_gap(code: str) -> bool:
    if not re.search(r"destructive\ pattern\ left\ out\ of\ the\ watched\ pattern\ list", code, re.IGNORECASE):
        return False
    return not re.search(r"\bdestructive\ patterns\ covered\ by\ the\ watched\ list\b", code, re.IGNORECASE)

def _check_blocking_assumed(code: str) -> bool:
    if not re.search(r"advisory\ guard\ rules\ assumed\ to\ be\ enforced\ blocking", code, re.IGNORECASE):
        return False
    return not re.search(r"\bguard\ rules\ understood\ as\ advisory\ applied\ by\ the\ agent\b", code, re.IGNORECASE)

def _check_no_unlock_path(code: str) -> bool:
    if not re.search(r"guard\ applied\ with\ no\ way\ to\ stop\ applying\ the\ rules", code, re.IGNORECASE):
        return False
    return not re.search(r"\bguard\ applied\ with\ an\ explicit\ unlock\ instruction\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'unconfirmed_destructive': _check_unconfirmed_destructive,
    'freeze_ignored': _check_freeze_ignored,
    'guard_write_anywhere': _check_guard_write_anywhere,
    'pattern_gap': _check_pattern_gap,
    'blocking_assumed': _check_blocking_assumed,
    'no_unlock_path': _check_no_unlock_path
}

_CLASSIFY_SIGNALS = {
    AREA_CAREFUL: ['careful mode', 'destructive commands', 'confirmation gate'],
    AREA_FREEZE: ['freeze mode', 'write lock', 'directory freeze'],
    AREA_GUARD: ['guard mode', 'combined mode', 'read anything'],
    AREA_WATCH: ['watched patterns', 'dangerous commands', 'destructive patterns'],
    AREA_ENFORCE: ['enforcement model', 'advisory rules', 'permission deny'],
    AREA_UNLOCK: ['unlock control', 'unlock rules', 'stop applying'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_CAREFUL, AREA_FREEZE, AREA_GUARD, AREA_WATCH, AREA_ENFORCE, AREA_UNLOCK):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_CAREFUL


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_CAREFUL])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def safety_guard_patterns_careful_mode_decision(ok: bool) -> dict:
    """Decide the careful_mode decision.

    Grounded in the safety_guard_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"careful_mode": bool, "reason": str}``.
    """
    if ok:
        return {"careful_mode": True, "reason": "Stop and confirm before running destructive commands in careful mode"}
    return {"careful_mode": False, "reason": "the careful_mode idiom is not satisfied"}
def safety_guard_patterns_freeze_mode_decision(ok: bool) -> dict:
    """Decide the freeze_mode decision.

    Grounded in the safety_guard_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"freeze_mode": bool, "reason": str}``.
    """
    if ok:
        return {"freeze_mode": True, "reason": "Freeze edits to the designated directory tree and explain out-of-scope changes"}
    return {"freeze_mode": False, "reason": "the freeze_mode idiom is not satisfied"}
def safety_guard_patterns_guard_mode_decision(ok: bool) -> dict:
    """Decide the guard_mode decision.

    Grounded in the safety_guard_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"guard_mode": bool, "reason": str}``.
    """
    if ok:
        return {"guard_mode": True, "reason": "Use guard mode to read anything but write only to the frozen directory"}
    return {"guard_mode": False, "reason": "the guard_mode idiom is not satisfied"}
def safety_guard_patterns_watched_patterns_decision(ok: bool) -> dict:
    """Decide the watched_patterns decision.

    Grounded in the safety_guard_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"watched_patterns": bool, "reason": str}``.
    """
    if ok:
        return {"watched_patterns": True, "reason": "Watch the destructive pattern list including force pushes and drop statements"}
    return {"watched_patterns": False, "reason": "the watched_patterns idiom is not satisfied"}
def safety_guard_patterns_enforcement_model_decision(ok: bool) -> dict:
    """Decide the enforcement_model decision.

    Grounded in the safety_guard_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"enforcement_model": bool, "reason": str}``.
    """
    if ok:
        return {"enforcement_model": True, "reason": "Treat the guard as advisory rules the agent applies itself"}
    return {"enforcement_model": False, "reason": "the enforcement_model idiom is not satisfied"}
def safety_guard_patterns_unlock_control_decision(ok: bool) -> dict:
    """Decide the unlock_control decision.

    Grounded in the safety_guard_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"unlock_control": bool, "reason": str}``.
    """
    if ok:
        return {"unlock_control": True, "reason": "Unlock by telling the agent to stop applying the guard rules"}
    return {"unlock_control": False, "reason": "the unlock_control idiom is not satisfied"}
def safety_guard_patterns_anti_unconfirmed_destructive_decision(clean: bool) -> dict:
    """Decide the safety_guard_patterns anti-unconfirmed_destructive decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Destructive command run without confirmation"}
    return {"clean": False, "reason": "anti-pattern present: Destructive command run without confirmation"}
def safety_guard_patterns_anti_freeze_ignored_decision(clean: bool) -> dict:
    """Decide the safety_guard_patterns anti-freeze_ignored decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Edits outside the frozen directory"}
    return {"clean": False, "reason": "anti-pattern present: Edits outside the frozen directory"}
def safety_guard_patterns_anti_guard_write_anywhere_decision(clean: bool) -> dict:
    """Decide the safety_guard_patterns anti-guard_write_anywhere decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Guard mode with writes anywhere"}
    return {"clean": False, "reason": "anti-pattern present: Guard mode with writes anywhere"}
def safety_guard_patterns_anti_pattern_gap_decision(clean: bool) -> dict:
    """Decide the safety_guard_patterns anti-pattern_gap decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Destructive pattern not watched"}
    return {"clean": False, "reason": "anti-pattern present: Destructive pattern not watched"}
def safety_guard_patterns_anti_blocking_assumed_decision(clean: bool) -> dict:
    """Decide the safety_guard_patterns anti-blocking_assumed decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Advisory rules assumed to be blocking"}
    return {"clean": False, "reason": "anti-pattern present: Advisory rules assumed to be blocking"}
def safety_guard_patterns_anti_no_unlock_path_decision(clean: bool) -> dict:
    """Decide the safety_guard_patterns anti-no_unlock_path decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Guard applied with no unlock path"}
    return {"clean": False, "reason": "anti-pattern present: Guard applied with no unlock path"}


@dataclass(frozen=True)
class SafetyGuardReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_safety_guard_code(code: str) -> SafetyGuardReview:
    area = classify_pattern_area(code)
    return SafetyGuardReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: SafetyGuardReview) -> str:
    lines = ["# Safety Guard Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
