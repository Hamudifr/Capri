"""Deterministic pattern rules for the story-lifecycle skill (S639).

Adopts the story-lifecycle ECC skill: moving a kinetic typography
narrative from first draft through styleframes, a proof of concept, a
complete pilot, and launch — with stage gates, a reusable lore runtime,
and disciplined scope control.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_STAGES", "AREA_DRAFT", "AREA_STYLEFRAME", "AREA_POC",
    "AREA_PILOT", "AREA_GATES",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "StoryLifecycleReview", "review_story_lifecycle_code", "format_review",
"story_lifecycle_patterns_stage_sequence_decision", "story_lifecycle_patterns_first_draft_decision", "story_lifecycle_patterns_styleframe_design_decision", "story_lifecycle_patterns_proof_of_concept_decision", "story_lifecycle_patterns_complete_pilot_decision", "story_lifecycle_patterns_stage_gates_lore_decision", "story_lifecycle_patterns_anti_pilot_from_draft_decision", "story_lifecycle_patterns_anti_styleframes_skipped_decision", "story_lifecycle_patterns_anti_poc_skipped_decision", "story_lifecycle_patterns_anti_scope_creep_decision", "story_lifecycle_patterns_anti_lore_runtime_missing_decision", "story_lifecycle_patterns_anti_unverified_advance_decision", ]

AREA_STAGES = "stage_sequence"
AREA_DRAFT = "first_draft"
AREA_STYLEFRAME = "styleframe_design"
AREA_POC = "proof_of_concept"
AREA_PILOT = "complete_pilot"
AREA_GATES = "stage_gates_lore"

PATTERN_AREAS: Dict[str, str] = {
    AREA_STAGES: "Stage sequence: draft → styleframes → proof of concept → complete pilot → launch",
    AREA_DRAFT: "First draft: one document combining narrative structure and visual approach",
    AREA_STYLEFRAME: "Styleframe design: define typography, motion, color, and layout before animating",
    AREA_POC: "Proof of concept: 10–20 second proof testing the signature motion before full production",
    AREA_PILOT: "Complete pilot: a finished narrative deliverable with verified end-to-end production",
    AREA_GATES: "Stage gates and lore runtime: scope review, verification, and bound world state before advancing",
}

IDIOMS: Dict[str, str] = {
    AREA_STAGES: "Advance draft → styleframes → proof of concept → complete pilot → launch in order",
    AREA_DRAFT: "Write one first-draft document combining narrative and visual approach",
    AREA_STYLEFRAME: "Define typography, motion, color, and layout in styleframes before animating",
    AREA_POC: "Produce a 10–20 second proof of concept before full production",
    AREA_PILOT: "Deliver a complete pilot with end-to-end production verified",
    AREA_GATES: "Pass the scope review and verification gate and bind the lore runtime before advancing",
}


def _pilot_from_draft(code: str) -> bool:
    return bool(re.search(r"(?i)(draft|pilot|stage)", code)) and bool(
        re.search(r"(?i)(pilot.*produced.*from.*draft|pilot.*skipping.*styleframe|pilot.*before.*proof)", code)
    ) and not bool(re.search(r"(?i)(proof.*of.*concept.*before.*pilot|pilot.*after.*proof)", code))


def _styleframes_skipped(code: str) -> bool:
    return bool(re.search(r"(?i)(styleframe|typography|motion|color)", code)) and bool(
        re.search(r"(?i)(styleframes.*skipped|typography.*motion.*defined.*mid.animation|style.*design.*skipped)", code)
    ) and not bool(re.search(r"(?i)(styleframes.*designed|typography.*defined.*first)", code))


def _poc_skipped(code: str) -> bool:
    return bool(re.search(r"(?i)(proof|concept|poc)", code)) and bool(
        re.search(r"(?i)(proof.*of.*concept.*skipped|poc.*not.*produced|proof.*skipped)", code)
    ) and not bool(re.search(r"(?i)(proof.*of.*concept.*produced|poc.*built)", code))


def _scope_creep(code: str) -> bool:
    return bool(re.search(r"(?i)(scope|pilot|sequence)", code)) and bool(
        re.search(r"(?i)(scope.*creep|scope.*expanded.*unchecked|sequence.*out.*of.*order)", code)
    ) and not bool(re.search(r"(?i)(scope.*reviewed|scope.*bounded)", code))


def _lore_runtime_missing(code: str) -> bool:
    return bool(re.search(r"(?i)(lore|runtime|continuity)", code)) and bool(
        re.search(r"(?i)(lore.*runtime.*missing|world.*state.*not.*reused|continuity.*binding.*skipped)", code)
    ) and not bool(re.search(r"(?i)(lore.*runtime.*bound|world.*state.*reused)", code))


def _unverified_advance(code: str) -> bool:
    return bool(re.search(r"(?i)(advance|gate|verification)", code)) and bool(
        re.search(r"(?i)(advance.*without.*verification|stage.*advanced.*unverified|gate.*skipped)", code)
    ) and not bool(re.search(r"(?i)(verification.*passed|gate.*passed)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "pilot_from_draft": "A complete pilot is produced directly from the first draft",
    "styleframes_skipped": "Styleframe design is skipped and styling is defined mid-animation",
    "poc_skipped": "The proof of concept is skipped before full production",
    "scope_creep": "Scope creep goes unchecked and stages run out of sequence",
    "lore_runtime_missing": "A reusable lore runtime is missing from the production",
    "unverified_advance": "A stage advances without the scope review and verification gate",
}

_ANTI_CHECKS = {
    "pilot_from_draft": _pilot_from_draft,
    "styleframes_skipped": _styleframes_skipped,
    "poc_skipped": _poc_skipped,
    "scope_creep": _scope_creep,
    "lore_runtime_missing": _lore_runtime_missing,
    "unverified_advance": _unverified_advance,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_STAGES: ("stage", "sequence", "workflow", "order"),
        AREA_DRAFT: ("draft", "narrative", "first.draft"),
        AREA_STYLEFRAME: ("styleframe", "typography", "motion", "color", "layout"),
        AREA_POC: ("proof.of.concept", "poc", "proof"),
        AREA_PILOT: ("pilot", "deliverable", "complete"),
        AREA_GATES: ("gate", "verification", "review", "lore", "runtime"),
    }
    for area in (AREA_STAGES, AREA_DRAFT, AREA_STYLEFRAME, AREA_POC,
                 AREA_PILOT, AREA_GATES):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_STAGES


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_STAGES])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def story_lifecycle_patterns_stage_sequence_decision(ok: bool) -> dict:
    """Decide the stage_sequence decision.

    Grounded in the story_lifecycle_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"stage_sequence": bool, "reason": str}``.
    """
    if ok:
        return {"stage_sequence": True, "reason": "Advance draft \u2192 styleframes \u2192 proof of concept \u2192 complete pilot \u2192 launch in order"}
    return {"stage_sequence": False, "reason": "the stage_sequence idiom is not satisfied"}
def story_lifecycle_patterns_first_draft_decision(ok: bool) -> dict:
    """Decide the first_draft decision.

    Grounded in the story_lifecycle_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"first_draft": bool, "reason": str}``.
    """
    if ok:
        return {"first_draft": True, "reason": "Write one first-draft document combining narrative and visual approach"}
    return {"first_draft": False, "reason": "the first_draft idiom is not satisfied"}
def story_lifecycle_patterns_styleframe_design_decision(ok: bool) -> dict:
    """Decide the styleframe_design decision.

    Grounded in the story_lifecycle_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"styleframe_design": bool, "reason": str}``.
    """
    if ok:
        return {"styleframe_design": True, "reason": "Define typography, motion, color, and layout in styleframes before animating"}
    return {"styleframe_design": False, "reason": "the styleframe_design idiom is not satisfied"}
def story_lifecycle_patterns_proof_of_concept_decision(ok: bool) -> dict:
    """Decide the proof_of_concept decision.

    Grounded in the story_lifecycle_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"proof_of_concept": bool, "reason": str}``.
    """
    if ok:
        return {"proof_of_concept": True, "reason": "Produce a 10\u201320 second proof of concept before full production"}
    return {"proof_of_concept": False, "reason": "the proof_of_concept idiom is not satisfied"}
def story_lifecycle_patterns_complete_pilot_decision(ok: bool) -> dict:
    """Decide the complete_pilot decision.

    Grounded in the story_lifecycle_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"complete_pilot": bool, "reason": str}``.
    """
    if ok:
        return {"complete_pilot": True, "reason": "Deliver a complete pilot with end-to-end production verified"}
    return {"complete_pilot": False, "reason": "the complete_pilot idiom is not satisfied"}
def story_lifecycle_patterns_stage_gates_lore_decision(ok: bool) -> dict:
    """Decide the stage_gates_lore decision.

    Grounded in the story_lifecycle_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"stage_gates_lore": bool, "reason": str}``.
    """
    if ok:
        return {"stage_gates_lore": True, "reason": "Pass the scope review and verification gate and bind the lore runtime before advancing"}
    return {"stage_gates_lore": False, "reason": "the stage_gates_lore idiom is not satisfied"}
def story_lifecycle_patterns_anti_pilot_from_draft_decision(clean: bool) -> dict:
    """Decide the story_lifecycle_patterns anti-pilot_from_draft decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A complete pilot is produced directly from the first draft"}
    return {"clean": False, "reason": "anti-pattern present: A complete pilot is produced directly from the first draft"}
def story_lifecycle_patterns_anti_styleframes_skipped_decision(clean: bool) -> dict:
    """Decide the story_lifecycle_patterns anti-styleframes_skipped decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Styleframe design is skipped and styling is defined mid-animation"}
    return {"clean": False, "reason": "anti-pattern present: Styleframe design is skipped and styling is defined mid-animation"}
def story_lifecycle_patterns_anti_poc_skipped_decision(clean: bool) -> dict:
    """Decide the story_lifecycle_patterns anti-poc_skipped decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The proof of concept is skipped before full production"}
    return {"clean": False, "reason": "anti-pattern present: The proof of concept is skipped before full production"}
def story_lifecycle_patterns_anti_scope_creep_decision(clean: bool) -> dict:
    """Decide the story_lifecycle_patterns anti-scope_creep decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Scope creep goes unchecked and stages run out of sequence"}
    return {"clean": False, "reason": "anti-pattern present: Scope creep goes unchecked and stages run out of sequence"}
def story_lifecycle_patterns_anti_lore_runtime_missing_decision(clean: bool) -> dict:
    """Decide the story_lifecycle_patterns anti-lore_runtime_missing decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A reusable lore runtime is missing from the production"}
    return {"clean": False, "reason": "anti-pattern present: A reusable lore runtime is missing from the production"}
def story_lifecycle_patterns_anti_unverified_advance_decision(clean: bool) -> dict:
    """Decide the story_lifecycle_patterns anti-unverified_advance decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A stage advances without the scope review and verification gate"}
    return {"clean": False, "reason": "anti-pattern present: A stage advances without the scope review and verification gate"}


@dataclass(frozen=True)
class StoryLifecycleReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_story_lifecycle_code(code: str) -> StoryLifecycleReview:
    area = classify_pattern_area(code)
    return StoryLifecycleReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: StoryLifecycleReview) -> str:
    lines = [
        "# Story Lifecycle Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
