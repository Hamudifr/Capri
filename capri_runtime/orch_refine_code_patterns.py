"""Orchestrate Refine Code patterns core (S512).

Deterministic, stdlib-only model of ECC's `orch-refine-code` skill:
behavior-preserving refactoring — confirm tests are green before
touching code, restructure without changing behavior, keep tests
green throughout, review, and gate the commit. Standard size floor,
phase mask 0 -> 2 -> 4 -> 5 -> 6, no new behavior tests; the existing
suite is the safety net. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> refine area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (behavior change during refactor, red before start,
  no characterization tests, one big step, non-refactor commit,
  behavior-adding refactor, skipped gates);
* ``OrchRefineCodeReview`` / ``review_orch_refine_code_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_GREEN", "AREA_PHASES", "AREA_BEHAVIOR", "AREA_STEPS", "AREA_GATES", "AREA_COMMITS",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "OrchRefineCodeReview", "review_orch_refine_code_code", "format_review",
"orch_refine_code_patterns_green_first_decision", "orch_refine_code_patterns_phase_mask_decision", "orch_refine_code_patterns_behavior_preserved_decision", "orch_refine_code_patterns_small_steps_decision", "orch_refine_code_patterns_human_gates_decision", "orch_refine_code_patterns_refactor_commits_decision", "orch_refine_code_patterns_anti_behavior_change_decision", "orch_refine_code_patterns_anti_red_before_start_decision", "orch_refine_code_patterns_anti_no_characterization_decision", "orch_refine_code_patterns_anti_one_big_step_decision", "orch_refine_code_patterns_anti_behavior_adding_decision", "orch_refine_code_patterns_anti_non_refactor_commit_decision", "orch_refine_code_patterns_anti_skipped_gates_decision", ]

AREA_GREEN = "green_first"
AREA_PHASES = "phase_mask"
AREA_BEHAVIOR = "behavior_preserved"
AREA_STEPS = "small_steps"
AREA_GATES = "human_gates"
AREA_COMMITS = "refactor_commits"

PATTERN_AREAS: Dict[str, str] = {
    AREA_GREEN: "Green first: confirm tests green before touching code",
    AREA_PHASES: "Phase mask: 0 -> 2 -> 4 -> 5 -> 6; no new behavior tests",
    AREA_BEHAVIOR: "Behavior preserved: same behavior, better structure only",
    AREA_STEPS: "Small steps: restructure incrementally, tests after each",
    AREA_GATES: "Human gates: Gate 1 restructure plan, Gate 2 pre-commit",
    AREA_COMMITS: "Refactor commits: refactor: conventional, behavior-neutral",
}

IDIOMS: Dict[str, str] = {
    AREA_GREEN: "Confirm the suite is green before starting the restructure",
    AREA_PHASES: "Run the phase mask; write no new behavior tests",
    AREA_BEHAVIOR: "Improve structure only; behavior must not change",
    AREA_STEPS: "Restructure in small steps, re-running tests after each",
    AREA_GATES: "Stop at Gate 1 for the plan and Gate 2 before commit",
    AREA_COMMITS: "Commit as refactor: with a behavior-neutral diff",
}


def _behavior_change(code: str) -> bool:
    return bool(re.search(r"(?i)(refactor|restructure)", code)) and bool(
        re.search(r"(?i)(behavior.?change|changing.*behavior|new.*behavior)", code)
    ) and not bool(re.search(r"(?i)(behavior.?preserve|same.*behavior)", code))


def _red_before_start(code: str) -> bool:
    return bool(re.search(r"(?i)(refactor|restructure|start)", code)) and bool(
        re.search(r"(?i)(red.*before|tests.*red|red.*tests|not.*green.*before)", code)
    ) and not bool(re.search(r"(?i)(green.*first|confirm.*green)", code))


def _no_characterization(code: str) -> bool:
    return bool(re.search(r"(?i)(refactor|test)", code)) and bool(
        re.search(r"(?i)(no.*characterization|thin.*coverage|missing.*safety.*net)", code)
    ) and not bool(re.search(r"(?i)(characterization.*tests.*added|add.*characterization|safety.*net.*added|characterization.*tests.*run)", code))


def _one_big_step(code: str) -> bool:
    return bool(re.search(r"(?i)(refactor|restructure)", code)) and bool(
        re.search(r"(?i)(one.*big.*step|single.*massive|all.*at.*once)", code)
    ) and not bool(re.search(r"(?i)(small.*step|incremental)", code))


def _behavior_adding(code: str) -> bool:
    return bool(re.search(r"(?i)(refactor|restructure)", code)) and bool(
        re.search(r"(?i)(behavior.?adding|add.*behavior|feat.*during.*refactor)", code)
    ) and not bool(re.search(r"(?i)(behavior.?neutral|neutral)", code))


def _non_refactor_commit(code: str) -> bool:
    return bool(re.search(r"(?i)(commit)", code)) and bool(
        re.search(r"(?i)(feat.*commit|fix.*commit.*instead|non.?refactor)", code)
    ) and not bool(re.search(r"(?i)(refactor:|refactor.*commit)", code))


def _skipped_gates(code: str) -> bool:
    return bool(re.search(r"(?i)(gate)", code)) and bool(
        re.search(r"(?i)(skip.*gate|bypass.*gate)", code)
    ) and not bool(re.search(r"(?i)(approve|confirm|honor)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "behavior_change": "Refactor changes behavior instead of preserving it",
    "red_before_start": "Restructuring started with tests red",
    "no_characterization": "Thin coverage with no characterization tests",
    "one_big_step": "One massive restructure instead of small steps",
    "behavior_adding": "Refactor silently adds new behavior",
    "non_refactor_commit": "Committed as feat/fix instead of refactor",
    "skipped_gates": "A refactor gate skipped or bypassed",
}
_ANTI_CHECKS = {
    "behavior_change": _behavior_change,
    "red_before_start": _red_before_start,
    "no_characterization": _no_characterization,
    "one_big_step": _one_big_step,
    "behavior_adding": _behavior_adding,
    "non_refactor_commit": _non_refactor_commit,
    "skipped_gates": _skipped_gates,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_GREEN: ("green first", "confirm tests", "green before"),
        AREA_PHASES: ("phase mask", "phases", "no new behavior tests"),
        AREA_BEHAVIOR: ("behavior preserved", "same behavior", "behavior-preserving"),
        AREA_STEPS: ("small steps", "incremental", "restructure in small steps"),
        AREA_GATES: ("human gates", "gate 1", "gate 2"),
        AREA_COMMITS: ("refactor commits", "refactor:", "conventional commit"),
    }
    for area in (AREA_GREEN, AREA_PHASES, AREA_BEHAVIOR, AREA_STEPS, AREA_GATES, AREA_COMMITS):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_GREEN


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_GREEN])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def orch_refine_code_patterns_green_first_decision(ok: bool) -> dict:
    """Decide the green_first decision.

    Grounded in the orch_refine_code_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"green_first": bool, "reason": str}``.
    """
    if ok:
        return {"green_first": True, "reason": "Confirm the suite is green before starting the restructure"}
    return {"green_first": False, "reason": "the green_first idiom is not satisfied"}
def orch_refine_code_patterns_phase_mask_decision(ok: bool) -> dict:
    """Decide the phase_mask decision.

    Grounded in the orch_refine_code_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"phase_mask": bool, "reason": str}``.
    """
    if ok:
        return {"phase_mask": True, "reason": "Run the phase mask; write no new behavior tests"}
    return {"phase_mask": False, "reason": "the phase_mask idiom is not satisfied"}
def orch_refine_code_patterns_behavior_preserved_decision(ok: bool) -> dict:
    """Decide the behavior_preserved decision.

    Grounded in the orch_refine_code_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"behavior_preserved": bool, "reason": str}``.
    """
    if ok:
        return {"behavior_preserved": True, "reason": "Improve structure only; behavior must not change"}
    return {"behavior_preserved": False, "reason": "the behavior_preserved idiom is not satisfied"}
def orch_refine_code_patterns_small_steps_decision(ok: bool) -> dict:
    """Decide the small_steps decision.

    Grounded in the orch_refine_code_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"small_steps": bool, "reason": str}``.
    """
    if ok:
        return {"small_steps": True, "reason": "Restructure in small steps, re-running tests after each"}
    return {"small_steps": False, "reason": "the small_steps idiom is not satisfied"}
def orch_refine_code_patterns_human_gates_decision(ok: bool) -> dict:
    """Decide the human_gates decision.

    Grounded in the orch_refine_code_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"human_gates": bool, "reason": str}``.
    """
    if ok:
        return {"human_gates": True, "reason": "Stop at Gate 1 for the plan and Gate 2 before commit"}
    return {"human_gates": False, "reason": "the human_gates idiom is not satisfied"}
def orch_refine_code_patterns_refactor_commits_decision(ok: bool) -> dict:
    """Decide the refactor_commits decision.

    Grounded in the orch_refine_code_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"refactor_commits": bool, "reason": str}``.
    """
    if ok:
        return {"refactor_commits": True, "reason": "Commit as refactor: with a behavior-neutral diff"}
    return {"refactor_commits": False, "reason": "the refactor_commits idiom is not satisfied"}
def orch_refine_code_patterns_anti_behavior_change_decision(clean: bool) -> dict:
    """Decide the orch_refine_code_patterns anti-behavior_change decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Refactor changes behavior instead of preserving it"}
    return {"clean": False, "reason": "anti-pattern present: Refactor changes behavior instead of preserving it"}
def orch_refine_code_patterns_anti_red_before_start_decision(clean: bool) -> dict:
    """Decide the orch_refine_code_patterns anti-red_before_start decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Restructuring started with tests red"}
    return {"clean": False, "reason": "anti-pattern present: Restructuring started with tests red"}
def orch_refine_code_patterns_anti_no_characterization_decision(clean: bool) -> dict:
    """Decide the orch_refine_code_patterns anti-no_characterization decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Thin coverage with no characterization tests"}
    return {"clean": False, "reason": "anti-pattern present: Thin coverage with no characterization tests"}
def orch_refine_code_patterns_anti_one_big_step_decision(clean: bool) -> dict:
    """Decide the orch_refine_code_patterns anti-one_big_step decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: One massive restructure instead of small steps"}
    return {"clean": False, "reason": "anti-pattern present: One massive restructure instead of small steps"}
def orch_refine_code_patterns_anti_behavior_adding_decision(clean: bool) -> dict:
    """Decide the orch_refine_code_patterns anti-behavior_adding decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Refactor silently adds new behavior"}
    return {"clean": False, "reason": "anti-pattern present: Refactor silently adds new behavior"}
def orch_refine_code_patterns_anti_non_refactor_commit_decision(clean: bool) -> dict:
    """Decide the orch_refine_code_patterns anti-non_refactor_commit decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Committed as feat/fix instead of refactor"}
    return {"clean": False, "reason": "anti-pattern present: Committed as feat/fix instead of refactor"}
def orch_refine_code_patterns_anti_skipped_gates_decision(clean: bool) -> dict:
    """Decide the orch_refine_code_patterns anti-skipped_gates decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A refactor gate skipped or bypassed"}
    return {"clean": False, "reason": "anti-pattern present: A refactor gate skipped or bypassed"}


@dataclass(frozen=True)
class OrchRefineCodeReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_orch_refine_code_code(code: str) -> OrchRefineCodeReview:
    area = classify_pattern_area(code)
    return OrchRefineCodeReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: OrchRefineCodeReview) -> str:
    lines = ["# Orchestrate Refine Code Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
