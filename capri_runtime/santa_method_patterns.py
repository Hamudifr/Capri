"""Santa Method patterns core (S737).

Deterministic, stdlib-only model of ECC's `santa-method` skill: Dual independent reviewer method with a naughty-or-nice verdict gate and a fix-until-nice convergence loop for generated output The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (single_reviewer, verdict_bypass, partial_fix, rubric_gap, shared_context, unbounded_loop);
* ``SantaMethodReview`` / ``review_santa_method_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_DUAL", "AREA_VERDICT", "AREA_FIX", "AREA_RUBRIC", "AREA_INDEPENDENCE", "AREA_ESCALATION",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "SantaMethodReview", "review_santa_method_code", "format_review",
]

AREA_DUAL = "dual_review"
AREA_VERDICT = "verdict_gate"
AREA_FIX = "fix_cycle"
AREA_RUBRIC = "rubric_design"
AREA_INDEPENDENCE = "reviewer_independence"
AREA_ESCALATION = "escalation_limit"

PATTERN_AREAS: Dict[str, str] = {
    AREA_DUAL: 'Dual review: two independent reviewers run the same rubric without shared context',
    AREA_VERDICT: 'Verdict gate: both reviewers must pass before the output is declared nice',
    AREA_FIX: 'Fix cycle: collect every flagged issue, fix them all, and re-review both reviewers',
    AREA_RUBRIC: 'Rubric design: build the evaluation rubric with domain-specific extensions',
    AREA_INDEPENDENCE: 'Reviewer independence: the two reviewers share no context or prior conclusions',
    AREA_ESCALATION: 'Escalation limit: stop the fix loop after the maximum iteration count and escalate',
}

IDIOMS: Dict[str, str] = {
    AREA_DUAL: 'Spawn two independent reviewers on the same task with no shared context between them',
    AREA_VERDICT: 'Require both reviewers to pass before the output is considered nice, with no exceptions',
    AREA_FIX: 'Collect every flagged issue, fix them all together, and re-run both reviewers',
    AREA_RUBRIC: 'Design the evaluation rubric first and add domain-specific extensions where relevant',
    AREA_INDEPENDENCE: 'Keep the two reviewers fully independent with no shared context or prior conclusions',
    AREA_ESCALATION: 'Stop the fix loop when the maximum iteration count is exceeded and escalate to the user',
}

ANTI_PATTERNS: Dict[str, str] = {
    'single_reviewer': 'Only one reviewer checks the output',
    'verdict_bypass': 'Verdict gate bypassed with one-sided approval',
    'partial_fix': 'Only some flagged issues fixed before re-review',
    'rubric_gap': 'Rubric missing domain-specific checks',
    'shared_context': 'Reviewers share context defeating independence',
    'unbounded_loop': 'Fix loop runs without an iteration limit',
}

def _check_single_reviewer(code: str) -> bool:
    if not re.search(r"output reviewed by a single reviewer instead of two independent reviewers", code, re.IGNORECASE):
        return False
    return not re.search(r"output reviewed by two independent reviewers with no shared context", code, re.IGNORECASE)

def _check_verdict_bypass(code: str) -> bool:
    if not re.search(r"verdict declared nice with only one reviewer passing", code, re.IGNORECASE):
        return False
    return not re.search(r"verdict declared nice only when both reviewers pass", code, re.IGNORECASE)

def _check_partial_fix(code: str) -> bool:
    if not re.search(r"only some of the flagged issues fixed before re-review", code, re.IGNORECASE):
        return False
    return not re.search(r"all flagged issues fixed before re-review is run", code, re.IGNORECASE)

def _check_rubric_gap(code: str) -> bool:
    if not re.search(r"rubric lacks domain-specific extensions for the task", code, re.IGNORECASE):
        return False
    return not re.search(r"rubric includes domain-specific extensions for the task", code, re.IGNORECASE)

def _check_shared_context(code: str) -> bool:
    if not re.search(r"reviewers share context or prior conclusions with each other", code, re.IGNORECASE):
        return False
    return not re.search(r"reviewers share no context or prior conclusions with each other", code, re.IGNORECASE)

def _check_unbounded_loop(code: str) -> bool:
    if not re.search(r"fix loop continues without a maximum iteration count", code, re.IGNORECASE):
        return False
    return not re.search(r"fix loop bounded by a maximum iteration count with escalation", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'single_reviewer': _check_single_reviewer,
    'verdict_bypass': _check_verdict_bypass,
    'partial_fix': _check_partial_fix,
    'rubric_gap': _check_rubric_gap,
    'shared_context': _check_shared_context,
    'unbounded_loop': _check_unbounded_loop
}

_CLASSIFY_SIGNALS = {
    AREA_DUAL: ['dual review', 'independent reviewers', 'two reviewers'],
    AREA_VERDICT: ['verdict gate', 'both reviewers pass', 'naughty or nice'],
    AREA_FIX: ['fix cycle', 'fix them all', 're-review'],
    AREA_RUBRIC: ['rubric design', 'evaluation rubric', 'rubric extensions'],
    AREA_INDEPENDENCE: ['reviewer independence', 'no shared context', 'shared conclusions'],
    AREA_ESCALATION: ['escalation limit', 'maximum iteration', 'iteration count'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_DUAL, AREA_VERDICT, AREA_FIX, AREA_RUBRIC, AREA_INDEPENDENCE, AREA_ESCALATION):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_DUAL


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_DUAL])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class SantaMethodReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_santa_method_code(code: str) -> SantaMethodReview:
    area = classify_pattern_area(code)
    return SantaMethodReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: SantaMethodReview) -> str:
    lines = ["# Santa Method Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
