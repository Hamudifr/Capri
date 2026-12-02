"""AI-First Engineering patterns core (S480).

Deterministic, stdlib-only model of ECC's `ai-first-engineering` skill:
an engineering operating model for teams where AI agents generate a large
share of implementation output. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and review**
machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> ops area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (implicit behavior, style-only review, no eval coverage,
  no acceptance criteria, weak decomposition, no regression coverage,
  no integration checks);
* ``AiFirstEngineeringReview`` / ``review_ai_first_engineering_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_PROCESS", "AREA_ARCH", "AREA_REVIEW", "AREA_EVAL", "AREA_CRITERIA",
    "AREA_TESTING", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "AiFirstEngineeringReview", "review_ai_first_engineering_code",
    "format_review",
]

AREA_PROCESS = "process_shifts"
AREA_ARCH = "architecture"
AREA_REVIEW = "code_review"
AREA_EVAL = "eval_coverage"
AREA_CRITERIA = "acceptance_criteria"
AREA_TESTING = "testing_standard"

PATTERN_AREAS: Dict[str, str] = {
    AREA_PROCESS: "Process shifts: planning, eval, and review quality",
    AREA_ARCH: "Agent-friendly architecture with explicit boundaries",
    AREA_REVIEW: "Code review focused on behavior, not style",
    AREA_EVAL: "Eval coverage over anecdotal confidence",
    AREA_CRITERIA: "Measurable acceptance criteria for ambiguous work",
    AREA_TESTING: "Raised testing bar for generated code",
}

IDIOMS: Dict[str, str] = {
    AREA_PROCESS: "Prioritize planning quality and eval coverage over typing speed",
    AREA_ARCH: "Prefer explicit boundaries, stable contracts, typed interfaces, deterministic tests",
    AREA_REVIEW: "Review behavior regressions, security, data integrity, rollout safety",
    AREA_EVAL: "Measure with evals and regression checks, not anecdote",
    AREA_CRITERIA: "Define measurable acceptance criteria before execution",
    AREA_TESTING: "Require regression coverage, edge-case assertions, interface checks",
}


def _implicit_behavior(code: str) -> bool:
    return bool(re.search(r"(?i)(behavior|convention|implicit|hidden)", code)) and bool(
        re.search(r"(?i)(architecture|boundary|contract|spread)", code)
    ) and not bool(re.search(r"(?i)(explicit|typed|stable.?contract|boundary)", code))


def _style_only_review(code: str) -> bool:
    return bool(re.search(r"(?i)(review|style|format|lint)", code)) and bool(
        re.search(r"(?i)(ai.?generated|agent.?code|generated)", code)
    ) and not bool(re.search(r"(?i)(behavior|regression|security|integrity)", code))


def _no_eval_coverage(code: str) -> bool:
    return bool(re.search(r"(?i)(eval|coverage|measure|metric)", code)) and bool(
        re.search(r"(?i)(agent|ai.?first|generated)", code)
    ) and not bool(re.search(r"(?i)(eval.?coverage|regression|measured|eval)", code))


def _no_acceptance_criteria(code: str) -> bool:
    return bool(re.search(r"(?i)(plan|ambiguous|acceptance|criteria)", code)) and bool(
        re.search(r"(?i)(decompose|work|engineer)", code)
    ) and not bool(re.search(r"(?i)(measurable|acceptance.?criteria|defined)", code))


def _weak_decomposition(code: str) -> bool:
    return bool(re.search(r"(?i)(decompose|ambiguous|work|unit)", code)) and bool(
        re.search(r"(?i)(agent|ai.?first)", code)
    ) and not bool(re.search(r"(?i)(cleanly|decompos|verifiable|criteria)", code))


def _no_regression_coverage(code: str) -> bool:
    return bool(re.search(r"(?i)(test|coverage|generated.?code)", code)) and bool(
        re.search(r"(?i)(generated|ai.?first|agent)", code)
    ) and bool(re.search(r"(?i)(no|without|missing)\s+(regression|coverage)", code))


def _no_integration_checks(code: str) -> bool:
    return bool(re.search(r"(?i)(interface|boundary|integration)", code)) and bool(
        re.search(r"(?i)(test|check|verif)", code)
    ) and bool(re.search(r"(?i)(no|without|missing)\s+(integration|boundary|check)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "implicit_behavior": "Behavior spread across hidden implicit conventions",
    "style_only_review": "Review focused on style instead of system behavior",
    "no_eval_coverage": "Confidence without eval coverage",
    "no_acceptance_criteria": "Ambiguous work without measurable acceptance criteria",
    "weak_decomposition": "Work not cleanly decomposed",
    "no_regression_coverage": "Generated code without required regression coverage",
    "no_integration_checks": "Interface boundaries without integration checks",
}
_ANTI_CHECKS = {
    "implicit_behavior": _implicit_behavior,
    "style_only_review": _style_only_review,
    "no_eval_coverage": _no_eval_coverage,
    "no_acceptance_criteria": _no_acceptance_criteria,
    "weak_decomposition": _weak_decomposition,
    "no_regression_coverage": _no_regression_coverage,
    "no_integration_checks": _no_integration_checks,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_PROCESS: ("process shift", "planning quality", "process", "ops model"),
        AREA_ARCH: ("architecture", "agent-friendly", "boundary", "contract"),
        AREA_REVIEW: ("code review", "review", "review gate"),
        AREA_EVAL: ("eval coverage", "eval", "measure", "confidence"),
        AREA_CRITERIA: ("acceptance criteria", "measurable", "criteria"),
        AREA_TESTING: ("testing standard", "regression coverage", "testing bar"),
    }
    for area in (AREA_PROCESS, AREA_ARCH, AREA_REVIEW, AREA_EVAL, AREA_CRITERIA, AREA_TESTING):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_PROCESS


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_PROCESS])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class AiFirstEngineeringReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_ai_first_engineering_code(code: str) -> AiFirstEngineeringReview:
    area = classify_pattern_area(code)
    return AiFirstEngineeringReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: AiFirstEngineeringReview) -> str:
    lines = ["# AI-First Engineering Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
