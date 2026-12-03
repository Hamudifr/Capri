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
]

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
