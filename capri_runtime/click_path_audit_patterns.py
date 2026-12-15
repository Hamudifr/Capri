"""Click Path Audit patterns core (S664).

Deterministic, stdlib-only model of ECC's `click-path-audit` skill: auditing every button and handler in a web app for sequential undo, async races, stale closures, dead paths, and label-to-state mismatches The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (sequential_undo, async_race_ignored, stale_closure, missing_transition, dead_path, effect_interference);
* ``ClickPathAuditReview`` / ``review_click_path_audit_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_MAP", "AREA_TRACE", "AREA_UNDO", "AREA_RACE", "AREA_LABEL", "AREA_REPORT",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ClickPathAuditReview", "review_click_path_audit_code", "format_review",
"click_path_audit_patterns_store_action_map_decision", "click_path_audit_patterns_handler_trace_decision", "click_path_audit_patterns_sequential_undo_decision", "click_path_audit_patterns_async_race_decision", "click_path_audit_patterns_label_state_decision", "click_path_audit_patterns_bug_report_decision", "click_path_audit_patterns_anti_sequential_undo_decision", "click_path_audit_patterns_anti_async_race_ignored_decision", "click_path_audit_patterns_anti_stale_closure_decision", "click_path_audit_patterns_anti_missing_transition_decision", "click_path_audit_patterns_anti_dead_path_decision", "click_path_audit_patterns_anti_effect_interference_decision", ]

AREA_MAP = "store_action_map"
AREA_TRACE = "handler_trace"
AREA_UNDO = "sequential_undo"
AREA_RACE = "async_race"
AREA_LABEL = "label_state"
AREA_REPORT = "bug_report"

PATTERN_AREAS: Dict[str, str] = {
    AREA_MAP: 'Store action map: map every state store action and its resets',
    AREA_TRACE: 'Handler trace: trace each handler call in order for conflicts',
    AREA_UNDO: 'Sequential undo: check for a later call undoing an earlier state change',
    AREA_RACE: 'Async race: check async call resolution order for races',
    AREA_LABEL: 'Label to state: verify the final state matches the button label',
    AREA_REPORT: 'Bug report: report each bug with its pattern and fix',
}

IDIOMS: Dict[str, str] = {
    AREA_MAP: 'Map every store action and the state it resets',
    AREA_TRACE: 'Trace each handler call in execution order',
    AREA_UNDO: 'Check whether a later call undoes an earlier change',
    AREA_RACE: 'Check async resolution order for races',
    AREA_LABEL: 'Verify the final state matches the button label',
    AREA_REPORT: 'Report each bug with its pattern and fix',
}

ANTI_PATTERNS: Dict[str, str] = {
    'sequential_undo': 'Let a later handler call undo an earlier state change',
    'async_race_ignored': 'Ignore async race conditions between sequential calls',
    'stale_closure': 'Use stale closures in handlers causing wrong increments',
    'missing_transition': 'Have a button label promise a transition the handler never performs',
    'dead_path': 'Leave a conditional branch that is never reached',
    'effect_interference': 'Ignore a useEffect interference resetting handler state',
}

def _check_sequential_undo(code: str) -> bool:
    if not re.search(r"a\ later\ handler\ call\ undoes\ an\ earlier\ state\ change", code, re.IGNORECASE):
        return False
    return not re.search(r"\bhandler\ calls\ traced\ for\ sequential\ undo\ conflicts\b", code, re.IGNORECASE)

def _check_async_race_ignored(code: str) -> bool:
    if not re.search(r"async\ race\ conditions\ between\ sequential\ calls\ ignored", code, re.IGNORECASE):
        return False
    return not re.search(r"\basync\ call\ resolution\ order\ checked\ for\ races\b", code, re.IGNORECASE)

def _check_stale_closure(code: str) -> bool:
    if not re.search(r"stale\ closures\ in\ handlers\ causing\ wrong\ increments", code, re.IGNORECASE):
        return False
    return not re.search(r"\bhandlers\ rebuilt\ to\ avoid\ stale\ captured\ values\b", code, re.IGNORECASE)

def _check_missing_transition(code: str) -> bool:
    if not re.search(r"a\ button\ label\ promises\ a\ transition\ the\ handler\ never\ performs", code, re.IGNORECASE):
        return False
    return not re.search(r"\bhandler\ verified\ to\ perform\ the\ transition\ its\ label\ promises\b", code, re.IGNORECASE)

def _check_dead_path(code: str) -> bool:
    if not re.search(r"a\ conditional\ branch\ that\ is\ never\ reached\ left\ in\ the\ handler", code, re.IGNORECASE):
        return False
    return not re.search(r"\bdead\ conditional\ paths\ removed\ from\ handlers\b", code, re.IGNORECASE)

def _check_effect_interference(code: str) -> bool:
    if not re.search(r"a\ useeffect\ interference\ resetting\ handler\ state\ ignored", code, re.IGNORECASE):
        return False
    return not re.search(r"\buseeffect\ side\ effects\ mapped\ before\ auditing\ handlers\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'sequential_undo': _check_sequential_undo,
    'async_race_ignored': _check_async_race_ignored,
    'stale_closure': _check_stale_closure,
    'missing_transition': _check_missing_transition,
    'dead_path': _check_dead_path,
    'effect_interference': _check_effect_interference
}

_CLASSIFY_SIGNALS = {
    AREA_MAP: ['store action', 'state it resets'],
    AREA_TRACE: ['execution order', 'trace each handler'],
    AREA_UNDO: ['later call undoes', 'undoes an earlier'],
    AREA_RACE: ['resolution order', 'async resolution'],
    AREA_LABEL: ['matches the button', 'final state matches'],
    AREA_REPORT: ['pattern and fix', 'report each bug'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_MAP, AREA_TRACE, AREA_UNDO, AREA_RACE, AREA_LABEL, AREA_REPORT):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_MAP


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_MAP])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def click_path_audit_patterns_store_action_map_decision(ok: bool) -> dict:
    """Decide the store_action_map decision.

    Grounded in the click_path_audit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"store_action_map": bool, "reason": str}``.
    """
    if ok:
        return {"store_action_map": True, "reason": "Map every store action and the state it resets"}
    return {"store_action_map": False, "reason": "the store_action_map idiom is not satisfied"}
def click_path_audit_patterns_handler_trace_decision(ok: bool) -> dict:
    """Decide the handler_trace decision.

    Grounded in the click_path_audit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"handler_trace": bool, "reason": str}``.
    """
    if ok:
        return {"handler_trace": True, "reason": "Trace each handler call in execution order"}
    return {"handler_trace": False, "reason": "the handler_trace idiom is not satisfied"}
def click_path_audit_patterns_sequential_undo_decision(ok: bool) -> dict:
    """Decide the sequential_undo decision.

    Grounded in the click_path_audit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"sequential_undo": bool, "reason": str}``.
    """
    if ok:
        return {"sequential_undo": True, "reason": "Check whether a later call undoes an earlier change"}
    return {"sequential_undo": False, "reason": "the sequential_undo idiom is not satisfied"}
def click_path_audit_patterns_async_race_decision(ok: bool) -> dict:
    """Decide the async_race decision.

    Grounded in the click_path_audit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"async_race": bool, "reason": str}``.
    """
    if ok:
        return {"async_race": True, "reason": "Check async resolution order for races"}
    return {"async_race": False, "reason": "the async_race idiom is not satisfied"}
def click_path_audit_patterns_label_state_decision(ok: bool) -> dict:
    """Decide the label_state decision.

    Grounded in the click_path_audit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"label_state": bool, "reason": str}``.
    """
    if ok:
        return {"label_state": True, "reason": "Verify the final state matches the button label"}
    return {"label_state": False, "reason": "the label_state idiom is not satisfied"}
def click_path_audit_patterns_bug_report_decision(ok: bool) -> dict:
    """Decide the bug_report decision.

    Grounded in the click_path_audit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"bug_report": bool, "reason": str}``.
    """
    if ok:
        return {"bug_report": True, "reason": "Report each bug with its pattern and fix"}
    return {"bug_report": False, "reason": "the bug_report idiom is not satisfied"}
def click_path_audit_patterns_anti_sequential_undo_decision(clean: bool) -> dict:
    """Decide the click_path_audit_patterns anti-sequential_undo decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Let a later handler call undo an earlier state change"}
    return {"clean": False, "reason": "anti-pattern present: Let a later handler call undo an earlier state change"}
def click_path_audit_patterns_anti_async_race_ignored_decision(clean: bool) -> dict:
    """Decide the click_path_audit_patterns anti-async_race_ignored decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Ignore async race conditions between sequential calls"}
    return {"clean": False, "reason": "anti-pattern present: Ignore async race conditions between sequential calls"}
def click_path_audit_patterns_anti_stale_closure_decision(clean: bool) -> dict:
    """Decide the click_path_audit_patterns anti-stale_closure decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Use stale closures in handlers causing wrong increments"}
    return {"clean": False, "reason": "anti-pattern present: Use stale closures in handlers causing wrong increments"}
def click_path_audit_patterns_anti_missing_transition_decision(clean: bool) -> dict:
    """Decide the click_path_audit_patterns anti-missing_transition decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Have a button label promise a transition the handler never performs"}
    return {"clean": False, "reason": "anti-pattern present: Have a button label promise a transition the handler never performs"}
def click_path_audit_patterns_anti_dead_path_decision(clean: bool) -> dict:
    """Decide the click_path_audit_patterns anti-dead_path decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Leave a conditional branch that is never reached"}
    return {"clean": False, "reason": "anti-pattern present: Leave a conditional branch that is never reached"}
def click_path_audit_patterns_anti_effect_interference_decision(clean: bool) -> dict:
    """Decide the click_path_audit_patterns anti-effect_interference decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Ignore a useEffect interference resetting handler state"}
    return {"clean": False, "reason": "anti-pattern present: Ignore a useEffect interference resetting handler state"}


@dataclass(frozen=True)
class ClickPathAuditReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_click_path_audit_code(code: str) -> ClickPathAuditReview:
    area = classify_pattern_area(code)
    return ClickPathAuditReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: ClickPathAuditReview) -> str:
    lines = ["# Click Path Audit Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
