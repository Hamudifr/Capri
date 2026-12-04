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
"santa_method_patterns_dual_review_decision", "santa_method_patterns_verdict_gate_decision", "santa_method_patterns_fix_cycle_decision", "santa_method_patterns_rubric_design_decision", "santa_method_patterns_reviewer_independence_decision", "santa_method_patterns_escalation_limit_decision", "santa_method_patterns_anti_single_reviewer_decision", "santa_method_patterns_anti_verdict_bypass_decision", "santa_method_patterns_anti_partial_fix_decision", "santa_method_patterns_anti_rubric_gap_decision", "santa_method_patterns_anti_shared_context_decision", "santa_method_patterns_anti_unbounded_loop_decision", ]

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


def santa_method_patterns_dual_review_decision(ok: bool) -> dict:
    """Decide the dual_review decision.

    Grounded in the santa_method_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dual_review": bool, "reason": str}``.
    """
    if ok:
        return {"dual_review": True, "reason": "Spawn two independent reviewers on the same task with no shared context between them"}
    return {"dual_review": False, "reason": "the dual_review idiom is not satisfied"}
def santa_method_patterns_verdict_gate_decision(ok: bool) -> dict:
    """Decide the verdict_gate decision.

    Grounded in the santa_method_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"verdict_gate": bool, "reason": str}``.
    """
    if ok:
        return {"verdict_gate": True, "reason": "Require both reviewers to pass before the output is considered nice, with no exceptions"}
    return {"verdict_gate": False, "reason": "the verdict_gate idiom is not satisfied"}
def santa_method_patterns_fix_cycle_decision(ok: bool) -> dict:
    """Decide the fix_cycle decision.

    Grounded in the santa_method_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"fix_cycle": bool, "reason": str}``.
    """
    if ok:
        return {"fix_cycle": True, "reason": "Collect every flagged issue, fix them all together, and re-run both reviewers"}
    return {"fix_cycle": False, "reason": "the fix_cycle idiom is not satisfied"}
def santa_method_patterns_rubric_design_decision(ok: bool) -> dict:
    """Decide the rubric_design decision.

    Grounded in the santa_method_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"rubric_design": bool, "reason": str}``.
    """
    if ok:
        return {"rubric_design": True, "reason": "Design the evaluation rubric first and add domain-specific extensions where relevant"}
    return {"rubric_design": False, "reason": "the rubric_design idiom is not satisfied"}
def santa_method_patterns_reviewer_independence_decision(ok: bool) -> dict:
    """Decide the reviewer_independence decision.

    Grounded in the santa_method_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"reviewer_independence": bool, "reason": str}``.
    """
    if ok:
        return {"reviewer_independence": True, "reason": "Keep the two reviewers fully independent with no shared context or prior conclusions"}
    return {"reviewer_independence": False, "reason": "the reviewer_independence idiom is not satisfied"}
def santa_method_patterns_escalation_limit_decision(ok: bool) -> dict:
    """Decide the escalation_limit decision.

    Grounded in the santa_method_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"escalation_limit": bool, "reason": str}``.
    """
    if ok:
        return {"escalation_limit": True, "reason": "Stop the fix loop when the maximum iteration count is exceeded and escalate to the user"}
    return {"escalation_limit": False, "reason": "the escalation_limit idiom is not satisfied"}
def santa_method_patterns_anti_single_reviewer_decision(clean: bool) -> dict:
    """Decide the santa_method_patterns anti-single_reviewer decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Only one reviewer checks the output"}
    return {"clean": False, "reason": "anti-pattern present: Only one reviewer checks the output"}
def santa_method_patterns_anti_verdict_bypass_decision(clean: bool) -> dict:
    """Decide the santa_method_patterns anti-verdict_bypass decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Verdict gate bypassed with one-sided approval"}
    return {"clean": False, "reason": "anti-pattern present: Verdict gate bypassed with one-sided approval"}
def santa_method_patterns_anti_partial_fix_decision(clean: bool) -> dict:
    """Decide the santa_method_patterns anti-partial_fix decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Only some flagged issues fixed before re-review"}
    return {"clean": False, "reason": "anti-pattern present: Only some flagged issues fixed before re-review"}
def santa_method_patterns_anti_rubric_gap_decision(clean: bool) -> dict:
    """Decide the santa_method_patterns anti-rubric_gap decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Rubric missing domain-specific checks"}
    return {"clean": False, "reason": "anti-pattern present: Rubric missing domain-specific checks"}
def santa_method_patterns_anti_shared_context_decision(clean: bool) -> dict:
    """Decide the santa_method_patterns anti-shared_context decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Reviewers share context defeating independence"}
    return {"clean": False, "reason": "anti-pattern present: Reviewers share context defeating independence"}
def santa_method_patterns_anti_unbounded_loop_decision(clean: bool) -> dict:
    """Decide the santa_method_patterns anti-unbounded_loop decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Fix loop runs without an iteration limit"}
    return {"clean": False, "reason": "anti-pattern present: Fix loop runs without an iteration limit"}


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
