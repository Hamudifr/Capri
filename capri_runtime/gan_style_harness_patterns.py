"""Deterministic pattern rules for the GAN-style harness skill (S600).

Adopts the gan-style-harness ECC skill: a Generator-Evaluator agent harness
that separates generation from evaluation behind a strict quality bar.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_PLANNER", "AREA_GENERATOR", "AREA_EVALUATOR", "AREA_SCORING",
    "AREA_ITERATION", "AREA_MODE",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "GanStyleHarnessReview", "review_gan_style_harness_code", "format_review",
"gan_style_harness_patterns_planner_spec_decision", "gan_style_harness_patterns_generator_sprint_decision", "gan_style_harness_patterns_evaluator_criteria_decision", "gan_style_harness_patterns_scoring_threshold_decision", "gan_style_harness_patterns_iteration_loop_decision", "gan_style_harness_patterns_mode_selection_decision", "gan_style_harness_patterns_anti_lenient_evaluator_decision", "gan_style_harness_patterns_anti_feedback_ignored_decision", "gan_style_harness_patterns_anti_infinite_loop_decision", "gan_style_harness_patterns_anti_superficial_evaluation_decision", "gan_style_harness_patterns_anti_evaluator_fixing_decision", "gan_style_harness_patterns_anti_context_exhaustion_decision", ]

AREA_PLANNER = "planner_spec"
AREA_GENERATOR = "generator_sprint"
AREA_EVALUATOR = "evaluator_criteria"
AREA_SCORING = "scoring_threshold"
AREA_ITERATION = "iteration_loop"
AREA_MODE = "mode_selection"

PATTERN_AREAS: Dict[str, str] = {
    AREA_PLANNER: "Planner: expand a one-line prompt into an ambitious product spec with evaluation criteria",
    AREA_GENERATOR: "Generator: implement features in sprints and read evaluator feedback from files",
    AREA_EVALUATOR: "Evaluator: test the live app with strict rubric-based scoring, never praise",
    AREA_SCORING: "Scoring: weighted criteria scores with a configurable pass threshold",
    AREA_ITERATION: "Iteration: bounded generator-evaluator feedback loop with a maximum iteration cap",
    AREA_MODE: "Mode: choose playwright, screenshot, or code-only evaluation mode for the task",
}

IDIOMS: Dict[str, str] = {
    AREA_PLANNER: "Expand the brief into an ambitious spec with explicit evaluation criteria before any code",
    AREA_GENERATOR: "Work in sprints and read feedback-NNN.md at the start of every iteration",
    AREA_EVALUATOR: "Interact with the live app and score ruthlessly against the rubric",
    AREA_SCORING: "Weight the four criteria and pass only at or above the configured threshold",
    AREA_ITERATION: "Cap the feedback loop and flag plateaus for human review",
    AREA_MODE: "Pick the weakest evaluation mode that still proves the quality bar",
}


def _lenient_evaluator(code: str) -> bool:
    return bool(re.search(r"(?i)(evaluator|rubric|score)", code)) and bool(
        re.search(r"(?i)(pass.*everything|rubric.*too.*generous|accept.*first.*iteration|score.*always.*pass)", code)
    ) and not bool(re.search(r"(?i)(criteria.*tightened|penalties.*added|strict.*scoring)", code))


def _feedback_ignored(code: str) -> bool:
    return bool(re.search(r"(?i)(feedback|iteration|generator)", code)) and bool(
        re.search(r"(?i)(feedback.*inline.*only|generator.*ignores.*feedback|no.*feedback.*file|skip.*feedback)", code)
    ) and not bool(re.search(r"(?i)(feedback.*passed.*as.*file|feedback.*read.*each.*iteration|feedback-nnn)", code))


def _infinite_loop(code: str) -> bool:
    return bool(re.search(r"(?i)(iteration|loop|harness)", code)) and bool(
        re.search(r"(?i)(no.*max.*iterations|unlimited.*iterations|loop.*forever|never.*stop.*iterating)", code)
    ) and not bool(re.search(r"(?i)(max.*iterations.*set|iteration.*cap|plateau.*flagged)", code))


def _superficial_evaluation(code: str) -> bool:
    return bool(re.search(r"(?i)(evaluat|playwright|screenshot)", code)) and bool(
        re.search(r"(?i)(evaluator.*screenshot.*only|no.*interaction|superficial.*check|evaluat.*without.*playwright)", code)
    ) and not bool(re.search(r"(?i)(playwright.*used|click.*through|fill.*forms)", code))


def _evaluator_fixing(code: str) -> bool:
    return bool(re.search(r"(?i)(evaluator|fix|critique)", code)) and bool(
        re.search(r"(?i)(evaluator.*suggests.*fixes|evaluator.*fixes.*issues|evaluator.*evaluates.*own.*fix)", code)
    ) and not bool(re.search(r"(?i)(evaluator.*only.*critiques|generator.*fixes)", code))


def _context_exhaustion(code: str) -> bool:
    return bool(re.search(r"(?i)(context|session|compaction)", code)) and bool(
        re.search(r"(?i)(context.*exhausted|no.*compaction|context.*overflow.*long.*session)", code)
    ) and not bool(re.search(r"(?i)(compaction.*enabled|context.*reset.*between.*phases)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "lenient_evaluator": "Evaluator passes everything on iteration 1 because the rubric is too generous",
    "feedback_ignored": "Generator never reads evaluator feedback because it was passed inline instead of as a file",
    "infinite_loop": "Unbounded generator-evaluator loop with no maximum iteration cap",
    "superficial_evaluation": "Evaluator screenshots the app instead of interacting with the live app",
    "evaluator_fixing": "Evaluator suggests and then evaluates its own fixes instead of critiquing only",
    "context_exhaustion": "Long harness sessions run without compaction or context resets",
}

_ANTI_CHECKS = {
    "lenient_evaluator": _lenient_evaluator,
    "feedback_ignored": _feedback_ignored,
    "infinite_loop": _infinite_loop,
    "superficial_evaluation": _superficial_evaluation,
    "evaluator_fixing": _evaluator_fixing,
    "context_exhaustion": _context_exhaustion,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_PLANNER: ("planner", "spec", "product spec", "brief"),
        AREA_GENERATOR: ("generator", "sprint", "implement", "code"),
        AREA_EVALUATOR: ("evaluator", "rubric", "criteria", "critique"),
        AREA_SCORING: ("score", "weight", "threshold", "rubric score"),
        AREA_ITERATION: ("iteration", "feedback loop", "loop", "iterate"),
        AREA_MODE: ("mode", "playwright", "screenshot", "code-only"),
    }
    for area in (AREA_PLANNER, AREA_GENERATOR, AREA_EVALUATOR,
                 AREA_SCORING, AREA_ITERATION, AREA_MODE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_PLANNER


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_PLANNER])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def gan_style_harness_patterns_planner_spec_decision(ok: bool) -> dict:
    """Decide the planner_spec decision.

    Grounded in the gan_style_harness_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"planner_spec": bool, "reason": str}``.
    """
    if ok:
        return {"planner_spec": True, "reason": "Expand the brief into an ambitious spec with explicit evaluation criteria before any code"}
    return {"planner_spec": False, "reason": "the planner_spec idiom is not satisfied"}
def gan_style_harness_patterns_generator_sprint_decision(ok: bool) -> dict:
    """Decide the generator_sprint decision.

    Grounded in the gan_style_harness_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"generator_sprint": bool, "reason": str}``.
    """
    if ok:
        return {"generator_sprint": True, "reason": "Work in sprints and read feedback-NNN.md at the start of every iteration"}
    return {"generator_sprint": False, "reason": "the generator_sprint idiom is not satisfied"}
def gan_style_harness_patterns_evaluator_criteria_decision(ok: bool) -> dict:
    """Decide the evaluator_criteria decision.

    Grounded in the gan_style_harness_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"evaluator_criteria": bool, "reason": str}``.
    """
    if ok:
        return {"evaluator_criteria": True, "reason": "Interact with the live app and score ruthlessly against the rubric"}
    return {"evaluator_criteria": False, "reason": "the evaluator_criteria idiom is not satisfied"}
def gan_style_harness_patterns_scoring_threshold_decision(ok: bool) -> dict:
    """Decide the scoring_threshold decision.

    Grounded in the gan_style_harness_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"scoring_threshold": bool, "reason": str}``.
    """
    if ok:
        return {"scoring_threshold": True, "reason": "Weight the four criteria and pass only at or above the configured threshold"}
    return {"scoring_threshold": False, "reason": "the scoring_threshold idiom is not satisfied"}
def gan_style_harness_patterns_iteration_loop_decision(ok: bool) -> dict:
    """Decide the iteration_loop decision.

    Grounded in the gan_style_harness_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"iteration_loop": bool, "reason": str}``.
    """
    if ok:
        return {"iteration_loop": True, "reason": "Cap the feedback loop and flag plateaus for human review"}
    return {"iteration_loop": False, "reason": "the iteration_loop idiom is not satisfied"}
def gan_style_harness_patterns_mode_selection_decision(ok: bool) -> dict:
    """Decide the mode_selection decision.

    Grounded in the gan_style_harness_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"mode_selection": bool, "reason": str}``.
    """
    if ok:
        return {"mode_selection": True, "reason": "Pick the weakest evaluation mode that still proves the quality bar"}
    return {"mode_selection": False, "reason": "the mode_selection idiom is not satisfied"}
def gan_style_harness_patterns_anti_lenient_evaluator_decision(clean: bool) -> dict:
    """Decide the gan_style_harness_patterns anti-lenient_evaluator decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Evaluator passes everything on iteration 1 because the rubric is too generous"}
    return {"clean": False, "reason": "anti-pattern present: Evaluator passes everything on iteration 1 because the rubric is too generous"}
def gan_style_harness_patterns_anti_feedback_ignored_decision(clean: bool) -> dict:
    """Decide the gan_style_harness_patterns anti-feedback_ignored decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Generator never reads evaluator feedback because it was passed inline instead of as a file"}
    return {"clean": False, "reason": "anti-pattern present: Generator never reads evaluator feedback because it was passed inline instead of as a file"}
def gan_style_harness_patterns_anti_infinite_loop_decision(clean: bool) -> dict:
    """Decide the gan_style_harness_patterns anti-infinite_loop decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Unbounded generator-evaluator loop with no maximum iteration cap"}
    return {"clean": False, "reason": "anti-pattern present: Unbounded generator-evaluator loop with no maximum iteration cap"}
def gan_style_harness_patterns_anti_superficial_evaluation_decision(clean: bool) -> dict:
    """Decide the gan_style_harness_patterns anti-superficial_evaluation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Evaluator screenshots the app instead of interacting with the live app"}
    return {"clean": False, "reason": "anti-pattern present: Evaluator screenshots the app instead of interacting with the live app"}
def gan_style_harness_patterns_anti_evaluator_fixing_decision(clean: bool) -> dict:
    """Decide the gan_style_harness_patterns anti-evaluator_fixing decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Evaluator suggests and then evaluates its own fixes instead of critiquing only"}
    return {"clean": False, "reason": "anti-pattern present: Evaluator suggests and then evaluates its own fixes instead of critiquing only"}
def gan_style_harness_patterns_anti_context_exhaustion_decision(clean: bool) -> dict:
    """Decide the gan_style_harness_patterns anti-context_exhaustion decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Long harness sessions run without compaction or context resets"}
    return {"clean": False, "reason": "anti-pattern present: Long harness sessions run without compaction or context resets"}


@dataclass(frozen=True)
class GanStyleHarnessReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_gan_style_harness_code(code: str) -> GanStyleHarnessReview:
    area = classify_pattern_area(code)
    return GanStyleHarnessReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: GanStyleHarnessReview) -> str:
    lines = [
        "# GAN-Style Harness Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
