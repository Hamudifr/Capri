"""Prompt Optimizer patterns core (S554).

Deterministic, stdlib-only model of ECC's `prompt-optimizer` skill:
six-phase advisory prompt-optimization pipeline for already-written
prompts — analyze the prompt, check constraints, run selected
optimization techniques, draft and score an optimized version,
validate against regression risks, and produce an advisory report
(never applying destructive changes automatically). The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> optimizer area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (skip analyze, auto-apply destructive, constraint
  dropped, no scoring, no regression check, one-shot only);
* ``PromptOptimizerReview`` / ``review_prompt_optimizer_code(code)`` ->
  a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_ANALYZE", "AREA_CONSTRAINTS", "AREA_TECHNIQUES", "AREA_DRAFT", "AREA_VALIDATE", "AREA_REPORT",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "PromptOptimizerReview", "review_prompt_optimizer_code", "format_review",
"prompt_optimizer_patterns_analyze_decision", "prompt_optimizer_patterns_constraints_check_decision", "prompt_optimizer_patterns_techniques_decision", "prompt_optimizer_patterns_draft_and_score_decision", "prompt_optimizer_patterns_validate_regression_decision", "prompt_optimizer_patterns_report_output_decision", "prompt_optimizer_patterns_anti_skip_analyze_decision", "prompt_optimizer_patterns_anti_auto_apply_destructive_decision", "prompt_optimizer_patterns_anti_constraint_dropped_decision", "prompt_optimizer_patterns_anti_no_scoring_decision", "prompt_optimizer_patterns_anti_no_regression_check_decision", "prompt_optimizer_patterns_anti_one_shot_only_decision", ]

AREA_ANALYZE = "analyze"
AREA_CONSTRAINTS = "constraints_check"
AREA_TECHNIQUES = "techniques"
AREA_DRAFT = "draft_and_score"
AREA_VALIDATE = "validate_regression"
AREA_REPORT = "report_output"

PATTERN_AREAS: Dict[str, str] = {
    AREA_ANALYZE: "Analyze: structure, tone, instruction clarity, examples, constraints, ambiguity",
    AREA_CONSTRAINTS: "Constraints check: language, length, format, audience, tone, tools, refusals",
    AREA_TECHNIQUES: "Techniques: apply selected structural, instruction, language, conciseness, or formatting techniques",
    AREA_DRAFT: "Draft and score: optimized prompt with coverage, completeness, clarity, structure, tone",
    AREA_VALIDATE: "Validate regression: compare against the original for dropped instructions",
    AREA_REPORT: "Report output: advisory report with changes, reasoning, risk, and the final prompt",
}

IDIOMS: Dict[str, str] = {
    AREA_ANALYZE: "Analyze structure, tone, clarity, examples, and ambiguity first",
    AREA_CONSTRAINTS: "Check language, length, format, and audience constraints",
    AREA_TECHNIQUES: "Apply only the selected optimization techniques",
    AREA_DRAFT: "Draft an optimized version and score it",
    AREA_VALIDATE: "Validate against dropped instructions before reporting",
    AREA_REPORT: "Output an advisory report, never an automatic destructive edit",
}


def _skip_analyze(code: str) -> bool:
    return bool(re.search(r"(?i)(analyze|optimize)", code)) and bool(
        re.search(r"(?i)(skip.*analyze|optimize.*without.*analyze|no.*analyze.*step)", code)
    ) and not bool(re.search(r"(?i)(analyze.*before|analyze.*first)", code))


def _auto_apply_destructive(code: str) -> bool:
    return bool(re.search(r"(?i)(apply|destructive|write)", code)) and bool(
        re.search(r"(?i)(auto.*apply.*destructive|apply.*destructive.*automatically|write.*destructive.*without.*report)", code)
    ) and not bool(re.search(r"(?i)(advisory|report.*before.*apply|never.*apply|manual.*approval)", code))


def _constraint_dropped(code: str) -> bool:
    return bool(re.search(r"(?i)(constraint|language|format)", code)) and bool(
        re.search(r"(?i)(drop.*constraint|constraint.*dropped|ignore.*constraint)", code)
    ) and not bool(re.search(r"(?i)(preserve.*constraint|keep.*constraint|check.*constraint)", code))


def _no_scoring(code: str) -> bool:
    return bool(re.search(r"(?i)(draft|score|optimized)", code)) and bool(
        re.search(r"(?i)(draft.*without.*score|optimized.*without.*score|skip.*score)", code)
    ) and not bool(re.search(r"(?i)(score.*draft|score.*optimized|scored)", code))


def _no_regression_check(code: str) -> bool:
    return bool(re.search(r"(?i)(regression|validate)", code)) and bool(
        re.search(r"(?i)(no.*regression.*check|skip.*regression|validate.*omitted|no.*regression.*check)", code)
    ) and not bool(re.search(r"(?i)(regression.*check|validate.*against|check.*regression)", code))


def _one_shot_only(code: str) -> bool:
    return bool(re.search(r"(?i)(one.?shot|iterate|refine)", code)) and bool(
        re.search(r"(?i)(one.?shot.*only|no.*iteration|skip.*iteration.*one.?shot)", code)
    ) and not bool(re.search(r"(?i)(iterate|multi.*pass|refine.*twice)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "skip_analyze": "Optimizing without the analyze phase",
    "auto_apply_destructive": "Applying destructive changes automatically",
    "constraint_dropped": "Dropping a constraint during optimization",
    "no_scoring": "Producing an optimized draft without scoring",
    "no_regression_check": "Skipping the regression validation",
    "one_shot_only": "Optimizing in one shot without iteration",
}
_ANTI_CHECKS = {
    "skip_analyze": _skip_analyze,
    "auto_apply_destructive": _auto_apply_destructive,
    "constraint_dropped": _constraint_dropped,
    "no_scoring": _no_scoring,
    "no_regression_check": _no_regression_check,
    "one_shot_only": _one_shot_only,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_ANALYZE: ("analyze", "structure", "tone", "ambiguity", "instruction clarity"),
        AREA_CONSTRAINTS: ("constraints check", "constraints", "language", "audience", "format"),
        AREA_TECHNIQUES: ("techniques", "structural", "conciseness", "formatting technique"),
        AREA_DRAFT: ("draft and score", "draft", "score", "optimized prompt"),
        AREA_VALIDATE: ("validate regression", "regression", "dropped instruction"),
        AREA_REPORT: ("report output", "advisory report", "final prompt"),
    }
    for area in (AREA_ANALYZE, AREA_CONSTRAINTS, AREA_TECHNIQUES, AREA_DRAFT, AREA_VALIDATE, AREA_REPORT):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_ANALYZE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_ANALYZE])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def prompt_optimizer_patterns_analyze_decision(ok: bool) -> dict:
    """Decide the analyze decision.

    Grounded in the prompt_optimizer_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"analyze": bool, "reason": str}``.
    """
    if ok:
        return {"analyze": True, "reason": "Analyze structure, tone, clarity, examples, and ambiguity first"}
    return {"analyze": False, "reason": "the analyze idiom is not satisfied"}
def prompt_optimizer_patterns_constraints_check_decision(ok: bool) -> dict:
    """Decide the constraints_check decision.

    Grounded in the prompt_optimizer_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"constraints_check": bool, "reason": str}``.
    """
    if ok:
        return {"constraints_check": True, "reason": "Check language, length, format, and audience constraints"}
    return {"constraints_check": False, "reason": "the constraints_check idiom is not satisfied"}
def prompt_optimizer_patterns_techniques_decision(ok: bool) -> dict:
    """Decide the techniques decision.

    Grounded in the prompt_optimizer_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"techniques": bool, "reason": str}``.
    """
    if ok:
        return {"techniques": True, "reason": "Apply only the selected optimization techniques"}
    return {"techniques": False, "reason": "the techniques idiom is not satisfied"}
def prompt_optimizer_patterns_draft_and_score_decision(ok: bool) -> dict:
    """Decide the draft_and_score decision.

    Grounded in the prompt_optimizer_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"draft_and_score": bool, "reason": str}``.
    """
    if ok:
        return {"draft_and_score": True, "reason": "Draft an optimized version and score it"}
    return {"draft_and_score": False, "reason": "the draft_and_score idiom is not satisfied"}
def prompt_optimizer_patterns_validate_regression_decision(ok: bool) -> dict:
    """Decide the validate_regression decision.

    Grounded in the prompt_optimizer_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"validate_regression": bool, "reason": str}``.
    """
    if ok:
        return {"validate_regression": True, "reason": "Validate against dropped instructions before reporting"}
    return {"validate_regression": False, "reason": "the validate_regression idiom is not satisfied"}
def prompt_optimizer_patterns_report_output_decision(ok: bool) -> dict:
    """Decide the report_output decision.

    Grounded in the prompt_optimizer_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"report_output": bool, "reason": str}``.
    """
    if ok:
        return {"report_output": True, "reason": "Output an advisory report, never an automatic destructive edit"}
    return {"report_output": False, "reason": "the report_output idiom is not satisfied"}
def prompt_optimizer_patterns_anti_skip_analyze_decision(clean: bool) -> dict:
    """Decide the prompt_optimizer_patterns anti-skip_analyze decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Optimizing without the analyze phase"}
    return {"clean": False, "reason": "anti-pattern present: Optimizing without the analyze phase"}
def prompt_optimizer_patterns_anti_auto_apply_destructive_decision(clean: bool) -> dict:
    """Decide the prompt_optimizer_patterns anti-auto_apply_destructive decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Applying destructive changes automatically"}
    return {"clean": False, "reason": "anti-pattern present: Applying destructive changes automatically"}
def prompt_optimizer_patterns_anti_constraint_dropped_decision(clean: bool) -> dict:
    """Decide the prompt_optimizer_patterns anti-constraint_dropped decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Dropping a constraint during optimization"}
    return {"clean": False, "reason": "anti-pattern present: Dropping a constraint during optimization"}
def prompt_optimizer_patterns_anti_no_scoring_decision(clean: bool) -> dict:
    """Decide the prompt_optimizer_patterns anti-no_scoring decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Producing an optimized draft without scoring"}
    return {"clean": False, "reason": "anti-pattern present: Producing an optimized draft without scoring"}
def prompt_optimizer_patterns_anti_no_regression_check_decision(clean: bool) -> dict:
    """Decide the prompt_optimizer_patterns anti-no_regression_check decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Skipping the regression validation"}
    return {"clean": False, "reason": "anti-pattern present: Skipping the regression validation"}
def prompt_optimizer_patterns_anti_one_shot_only_decision(clean: bool) -> dict:
    """Decide the prompt_optimizer_patterns anti-one_shot_only decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Optimizing in one shot without iteration"}
    return {"clean": False, "reason": "anti-pattern present: Optimizing in one shot without iteration"}


@dataclass(frozen=True)
class PromptOptimizerReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_prompt_optimizer_code(code: str) -> PromptOptimizerReview:
    area = classify_pattern_area(code)
    return PromptOptimizerReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: PromptOptimizerReview) -> str:
    lines = ["# Prompt Optimizer Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
