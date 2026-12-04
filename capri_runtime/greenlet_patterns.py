"""greenlet concurrency patterns core (S820).

Deterministic, stdlib-only model of the greenlet lightweight-coroutine
library. greenlet manages **greenlet creation** of stackful coroutines,
explicit **switching** between them, cooperative **scheduling**, per-thread
**thread-local** state, **error** propagation through the stack, **hub**
management of the root greenlet, and **composition** of coroutine pipelines.

The adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the greenlet area a
  concern or component belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an area;
* ``ANTI_PATTERNS`` / ``_ANTI_DEFS`` / ``detect_anti_pattern(text)`` ->
  detect documented greenlet anti-patterns;
* ``GreenletReview`` / ``format_review(review)`` -> render a deterministic review.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_CREATION",
    "AREA_SWITCHING",
    "AREA_SCHEDULING",
    "AREA_THREAD_LOCALS",
    "AREA_ERRORS",
    "AREA_HUB",
    "AREA_COMPOSITION",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "select_creation_kind",
    "select_switch_kind",
    "select_schedule_kind",
    "select_threadlocal_kind",
    "select_error_kind",
    "select_hub_kind",
    "select_composition_kind",
    "detect_anti_pattern",
    "greenlet_creation_decision",
    "greenlet_switching_decision",
    "greenlet_scheduling_decision",
    "greenlet_thread_locals_decision",
    "greenlet_errors_decision",
    "greenlet_hub_decision",
    "greenlet_composition_decision",
    "greenlet_anti_unswitched_blocking_decision",
    "greenlet_anti_greenlet_leak_decision",
    "greenlet_anti_reentrant_switch_decision",
    "greenlet_anti_missing_hub_decision",
    "greenlet_anti_swallowed_error_decision",
    "greenlet_anti_unbalanced_switch_decision",
    "GreenletReview",
    "format_review",
    "GreenletPlan",
    "plan_coroutines",
    "format_plan",
]

AREA_CREATION = "greenlet_creation"
AREA_SWITCHING = "switching"
AREA_SCHEDULING = "scheduling"
AREA_THREAD_LOCALS = "thread_locals"
AREA_ERRORS = "error_handling"
AREA_HUB = "hub_management"
AREA_COMPOSITION = "composition"

PATTERN_AREAS: Dict[str, str] = {
    AREA_CREATION: "Create greenlets with explicit targets",
    AREA_SWITCHING: "Switch between greenlets explicitly",
    AREA_SCHEDULING: "Coordinate cooperative scheduling",
    AREA_THREAD_LOCALS: "Keep per-greenlet and thread-local state",
    AREA_ERRORS: "Propagate errors through the greenlet stack",
    AREA_HUB: "Manage the root hub greenlet",
    AREA_COMPOSITION: "Compose greenlet pipelines and generators",
}

IDIOMS: Dict[str, str] = {
    AREA_CREATION: "Create greenlets with explicit targets and args",
    AREA_SWITCHING: "Switch explicitly and always return to the hub",
    AREA_SCHEDULING: "Coordinate scheduling cooperatively, never preempt",
    AREA_THREAD_LOCALS: "Store state in greenlet/thread locals",
    AREA_ERRORS: "Propagate exceptions through throw and the hub",
    AREA_HUB: "Keep a single root hub and switch back to it",
    AREA_COMPOSITION: "Compose pipelines with generators and hubs",
}

_CLASSIFY_SIGNALS = {
    AREA_CREATION: ("create greenlet", "greenlet creation", "greenlet(", "new greenlet", "spawn greenlet"),
    AREA_SWITCHING: ("switch", "switching", "greenlet.switch", "switch to", "switch between"),
    AREA_SCHEDULING: ("scheduling", "cooperative", "schedule", "run queue", "cooperative schedule"),
    AREA_THREAD_LOCALS: ("thread local", "thread_local", "greenlet local", "per-greenlet state", "local storage"),
    AREA_ERRORS: ("error", "errors", "exception", "throw", "propagate", "error handling"),
    AREA_HUB: ("hub", "hub management", "root greenlet", "hub greenlet", "main hub"),
    AREA_COMPOSITION: ("composition", "pipeline", "generator", "composition", "greenlet pipeline"),
}

# Anti-pattern -> problem.
ANTI_PATTERNS: Dict[str, str] = {
    "unswitched_blocking": "a greenlet blocks without switching to the hub",
    "greenlet_leak": "a greenlet is retained beyond its use",
    "reentrant_switch": "a switch re-enters a greenlet that is already running",
    "missing_hub": "switches do not return to a root hub",
    "swallowed_error": "errors in a greenlet are swallowed",
    "unbalanced_switch": "a switch is not paired with a return",
}


def classify_pattern_area(concern: str) -> str:
    """Classify a greenlet concern into a greenlet pattern area."""
    c = concern.strip().lower()
    for area in (AREA_CREATION, AREA_SWITCHING, AREA_SCHEDULING, AREA_THREAD_LOCALS,
                 AREA_ERRORS, AREA_HUB, AREA_COMPOSITION):
        if any(sig in c for sig in _CLASSIFY_SIGNALS[area]):
            return area
    return AREA_CREATION


def select_idiom(area: str) -> str:
    """Return the recommended technique for a greenlet area."""
    return IDIOMS.get(area, IDIOMS[AREA_CREATION])


def select_creation_kind(kind: str) -> str:
    """Select a creation kind (explicit/target/wrapped/default)."""
    k = kind.strip().lower()
    if "target" in k:
        return "target"
    if "wrapped" in k:
        return "wrapped"
    if "default" in k:
        return "default"
    return "explicit"


def select_switch_kind(kind: str) -> str:
    """Select a switch kind (to_hub/peer/yield/explicit)."""
    k = kind.strip().lower()
    if "hub" in k:
        return "to_hub"
    if "peer" in k:
        return "peer"
    if "yield" in k:
        return "yield"
    return "explicit"


def select_schedule_kind(kind: str) -> str:
    """Select a schedule kind (cooperative/round_robin/manual/none)."""
    k = kind.strip().lower()
    if "round" in k or "robin" in k:
        return "round_robin"
    if "manual" in k:
        return "manual"
    if "none" in k:
        return "none"
    return "cooperative"


def select_threadlocal_kind(kind: str) -> str:
    """Select a threadlocal kind (greenlet_local/thread_local/none/scoped)."""
    k = kind.strip().lower()
    if "thread" in k:
        return "thread_local"
    if "none" in k:
        return "none"
    if "scoped" in k:
        return "scoped"
    return "greenlet_local"


def select_error_kind(kind: str) -> str:
    """Select an error kind (propagate/throw/catch/none)."""
    k = kind.strip().lower()
    if "throw" in k:
        return "throw"
    if "catch" in k:
        return "catch"
    if "none" in k:
        return "none"
    return "propagate"


def select_hub_kind(kind: str) -> str:
    """Select a hub kind (root/explicit/managed/default)."""
    k = kind.strip().lower()
    if "root" in k:
        return "root"
    if "managed" in k:
        return "managed"
    if "default" in k:
        return "default"
    return "explicit"


def select_composition_kind(kind: str) -> str:
    """Select a composition kind (pipeline/generator/chain/none)."""
    k = kind.strip().lower()
    if "generator" in k:
        return "generator"
    if "chain" in k:
        return "chain"
    if "none" in k:
        return "none"
    return "pipeline"


_ANTI_DEFS: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "unswitched_blocking": {
        "affirm": ("greenlet blocks without switching to the hub", "blocks without switching to the hub", "greenlet blocking without switching", "blocking greenlet without switch"),
        "guard": ("greenlet switches to the hub when blocking", "switches to the hub before blocking", "hub switched to on block", "non-blocking greenlet switch"),
    },
    "greenlet_leak": {
        "affirm": ("greenlet retained beyond its use", "greenlet leak", "greenlet kept beyond its use", "leaked greenlet"),
        "guard": ("greenlet released after use", "greenlet dropped when done", "greenlet cleaned up", "greenlet released promptly"),
    },
    "reentrant_switch": {
        "affirm": ("switch re-enters a greenlet already running", "reentrant switch", "switch re-enters a running greenlet", "re-entering a running greenlet"),
        "guard": ("switch to a suspended greenlet", "non-reentrant switch", "switch to a ready greenlet", "switch avoids re-entry"),
    },
    "missing_hub": {
        "affirm": ("switches do not return to a root hub", "missing hub", "no return to the hub", "switches without a hub return"),
        "guard": ("switches return to the hub", "hub return present", "switches back to the hub", "hub return configured"),
    },
    "swallowed_error": {
        "affirm": ("errors in a greenlet swallowed", "error swallowed in greenlet", "greenlet errors swallowed", "swallowed error in greenlet"),
        "guard": ("errors propagated in greenlet", "error re-raised in greenlet", "greenlet errors handled", "errors thrown up the stack"),
    },
    "unbalanced_switch": {
        "affirm": ("switch not paired with a return", "unbalanced switch", "switch without a return", "switch not matched with a return"),
        "guard": ("switch paired with a return", "balanced switch", "switch matched with a return", "switch and return balanced"),
    },
}


def detect_anti_pattern(text: str) -> List[str]:
    """Return the anti-patterns affirmed by text (empty when none or guarded)."""
    t = text.lower()
    found: List[str] = []
    for name, defs in _ANTI_DEFS.items():
        fires = defs["affirm"]
        guards = defs["guard"]
        if any((f.lower() in t for f in fires)) and (not any((g.lower() in t for g in guards))):
            found.append(name)
    return found


def greenlet_creation_decision(ok: bool) -> dict:
    """Decide the creation decision.

    Grounded in the greenlet idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"creation": bool, "reason": str}``.
    """
    if ok:
        return {"creation": True, "reason": "Create greenlets with explicit targets and args"}
    return {"creation": False, "reason": "the creation idiom is not satisfied"}


def greenlet_switching_decision(ok: bool) -> dict:
    """Decide the switching decision.

    Grounded in the greenlet idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"switching": bool, "reason": str}``.
    """
    if ok:
        return {"switching": True, "reason": "Switch explicitly and always return to the hub"}
    return {"switching": False, "reason": "the switching idiom is not satisfied"}


def greenlet_scheduling_decision(ok: bool) -> dict:
    """Decide the scheduling decision.

    Grounded in the greenlet idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"scheduling": bool, "reason": str}``.
    """
    if ok:
        return {"scheduling": True, "reason": "Coordinate scheduling cooperatively, never preempt"}
    return {"scheduling": False, "reason": "the scheduling idiom is not satisfied"}


def greenlet_thread_locals_decision(ok: bool) -> dict:
    """Decide the thread-locals decision.

    Grounded in the greenlet idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"thread_locals": bool, "reason": str}``.
    """
    if ok:
        return {"thread_locals": True, "reason": "Store state in greenlet/thread locals"}
    return {"thread_locals": False, "reason": "the thread-locals idiom is not satisfied"}


def greenlet_errors_decision(ok: bool) -> dict:
    """Decide the errors decision.

    Grounded in the greenlet idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"errors": bool, "reason": str}``.
    """
    if ok:
        return {"errors": True, "reason": "Propagate exceptions through throw and the hub"}
    return {"errors": False, "reason": "the errors idiom is not satisfied"}


def greenlet_hub_decision(ok: bool) -> dict:
    """Decide the hub decision.

    Grounded in the greenlet idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"hub": bool, "reason": str}``.
    """
    if ok:
        return {"hub": True, "reason": "Keep a single root hub and switch back to it"}
    return {"hub": False, "reason": "the hub idiom is not satisfied"}


def greenlet_composition_decision(ok: bool) -> dict:
    """Decide the composition decision.

    Grounded in the greenlet idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"composition": bool, "reason": str}``.
    """
    if ok:
        return {"composition": True, "reason": "Compose pipelines with generators and hubs"}
    return {"composition": False, "reason": "the composition idiom is not satisfied"}


def greenlet_anti_unswitched_blocking_decision(clean: bool) -> dict:
    """Decide the greenlet anti-unswitched_blocking decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a greenlet blocks without switching to the hub"}
    return {"clean": False, "reason": "anti-pattern present: a greenlet blocks without switching to the hub"}


def greenlet_anti_greenlet_leak_decision(clean: bool) -> dict:
    """Decide the greenlet anti-greenlet_leak decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a greenlet is retained beyond its use"}
    return {"clean": False, "reason": "anti-pattern present: a greenlet is retained beyond its use"}


def greenlet_anti_reentrant_switch_decision(clean: bool) -> dict:
    """Decide the greenlet anti-reentrant_switch decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a switch re-enters a greenlet that is already running"}
    return {"clean": False, "reason": "anti-pattern present: a switch re-enters a greenlet that is already running"}


def greenlet_anti_missing_hub_decision(clean: bool) -> dict:
    """Decide the greenlet anti-missing_hub decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: switches do not return to a root hub"}
    return {"clean": False, "reason": "anti-pattern present: switches do not return to a root hub"}


def greenlet_anti_swallowed_error_decision(clean: bool) -> dict:
    """Decide the greenlet anti-swallowed_error decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: errors in a greenlet are swallowed"}
    return {"clean": False, "reason": "anti-pattern present: errors in a greenlet are swallowed"}


def greenlet_anti_unbalanced_switch_decision(clean: bool) -> dict:
    """Decide the greenlet anti-unbalanced_switch decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a switch is not paired with a return"}
    return {"clean": False, "reason": "anti-pattern present: a switch is not paired with a return"}


@dataclass(frozen=True)
class GreenletReview:
    """A deterministic greenlet review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def format_review(review: GreenletReview) -> str:
    """Render the greenlet review report."""
    lines = ["# greenlet Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class GreenletPlan:
    """A deterministic greenlet plan."""

    concern: str
    area: str
    creation_kind: str
    switch_kind: str
    schedule_kind: str
    threadlocal_kind: str
    error_kind: str
    hub_kind: str
    composition_kind: str
    idiom: str
    anti_pattern: Optional[str]


def plan_coroutines(
    concern: str,
    creation: str = "",
    switch: str = "",
    schedule: str = "",
    threadlocal: str = "",
    error: str = "",
    hub: str = "",
    composition: str = "",
) -> GreenletPlan:
    """Compose a deterministic greenlet plan from the inputs."""
    area = classify_pattern_area(concern)
    creation_text = creation or concern
    switch_text = switch or concern
    schedule_text = schedule or concern
    threadlocal_text = threadlocal or concern
    error_text = error or concern
    hub_text = hub or concern
    composition_text = composition or concern
    hits = detect_anti_pattern(concern + " " + switch + " " + hub)
    return GreenletPlan(
        concern=concern,
        area=area,
        creation_kind=select_creation_kind(creation_text),
        switch_kind=select_switch_kind(switch_text),
        schedule_kind=select_schedule_kind(schedule_text),
        threadlocal_kind=select_threadlocal_kind(threadlocal_text),
        error_kind=select_error_kind(error_text),
        hub_kind=select_hub_kind(hub_text),
        composition_kind=select_composition_kind(composition_text),
        idiom=select_idiom(area),
        anti_pattern=hits[0] if hits else None,
    )


def format_plan(plan: GreenletPlan) -> str:
    """Render the greenlet plan."""
    lines = ["# greenlet Coroutines Plan", ""]
    lines.append(f"- concern: {plan.concern}")
    lines.append(f"- area: {plan.area}")
    lines.append(f"- creation: {plan.creation_kind}")
    lines.append(f"- switch: {plan.switch_kind}")
    lines.append(f"- schedule: {plan.schedule_kind}")
    lines.append(f"- threadlocal: {plan.threadlocal_kind}")
    lines.append(f"- error: {plan.error_kind}")
    lines.append(f"- hub: {plan.hub_kind}")
    lines.append(f"- composition: {plan.composition_kind}")
    lines.append(f"- idiom: {plan.idiom}")
    if plan.anti_pattern:
        lines.append(f"- WARNING anti-pattern: {plan.anti_pattern}")
    return "\n".join(lines) + "\n"
