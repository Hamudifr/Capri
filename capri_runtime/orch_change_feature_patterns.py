"""Orchestrate Change Feature patterns core (S509).

Deterministic, stdlib-only model of ECC's `orch-change-feature` skill:
altering an existing working feature to new desired behavior.
Behavior is not broken (that is `orch-fix-defect`) and the capability
already exists (that is `orch-add-feature`). Small size floor, phase
mask 0 -> (1 if research) -> light 2 -> 4 -> 5 -> 6, and the
distinctive first move: update the existing tests to express the new
desired behavior before changing the implementation. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> change area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (test-after change, treated-as-fix, treated-as-add,
  heavy plan overkill, skipped security review, unscoped change,
  broken behavior claim);
* ``OrchChangeFeatureReview`` / ``review_orch_change_feature_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_FIRST_MOVE", "AREA_PHASES", "AREA_SIZE", "AREA_DISTINCT", "AREA_GATES",
    "AREA_SECURITY", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "OrchChangeFeatureReview", "review_orch_change_feature_code", "format_review",
"orch_change_feature_patterns_test_first_move_decision", "orch_change_feature_patterns_phase_mask_decision", "orch_change_feature_patterns_size_floor_decision", "orch_change_feature_patterns_distinct_from_siblings_decision", "orch_change_feature_patterns_human_gates_decision", "orch_change_feature_patterns_security_review_decision", "orch_change_feature_patterns_anti_test_after_change_decision", "orch_change_feature_patterns_anti_treated_as_fix_decision", "orch_change_feature_patterns_anti_treated_as_add_decision", "orch_change_feature_patterns_anti_heavy_plan_decision", "orch_change_feature_patterns_anti_skipped_security_decision", "orch_change_feature_patterns_anti_unscoped_change_decision", "orch_change_feature_patterns_anti_broken_claim_decision", ]

AREA_FIRST_MOVE = "test_first_move"
AREA_PHASES = "phase_mask"
AREA_SIZE = "size_floor"
AREA_DISTINCT = "distinct_from_siblings"
AREA_GATES = "human_gates"
AREA_SECURITY = "security_review"

PATTERN_AREAS: Dict[str, str] = {
    AREA_FIRST_MOVE: "First move: update existing tests to the new behavior before code",
    AREA_PHASES: "Phase mask: 0 -> (1 light) -> light 2 -> 4 -> 5 -> 6",
    AREA_SIZE: "Size floor: small; only standard+ warrants the full planner pass",
    AREA_DISTINCT: "Distinct: works but differs — not fix, not add",
    AREA_GATES: "Human gates: Gate 1 changed-test approval, Gate 2 pre-commit",
    AREA_SECURITY: "Security review: security-reviewer when a trigger is touched",
}

IDIOMS: Dict[str, str] = {
    AREA_FIRST_MOVE: "Update existing tests to the new spec, then change the impl",
    AREA_PHASES: "Run the light phase mask; research only if needed",
    AREA_SIZE: "Keep the plan light unless the change is standard+ size",
    AREA_DISTINCT: "Classify as change: works, desired behavior differs",
    AREA_GATES: "Stop at Gate 1 for changed-test approval and Gate 2 before commit",
    AREA_SECURITY: "Add security-reviewer when the diff touches a security trigger",
}


def _test_after(code: str) -> bool:
    return bool(re.search(r"(?i)(change|impl|implement)", code)) and bool(
        re.search(r"(?i)(test.*after|after.*test|test.?last|skip.*update.*test)", code)
    ) and not bool(re.search(r"(?i)(test.?first|update.*test.*first)", code))


def _treated_as_fix(code: str) -> bool:
    return bool(re.search(r"(?i)(change|tweak|treat|behavior|capability)", code)) and bool(
        re.search(r"(?i)(treat.*as.*fix|broken|bug|fix.*instead)", code)
    ) and not bool(re.search(r"(?i)(not.*fix|working|works.?but.?different)", code))


def _treated_as_add(code: str) -> bool:
    return bool(re.search(r"(?i)(change|tweak|treat|behavior|capability)", code)) and bool(
        re.search(r"(?i)(treat.*as.*add|new.*capability|add.*instead)", code)
    ) and not bool(re.search(r"(?i)(not.*add|existing|already.*exists)", code))


def _heavy_plan(code: str) -> bool:
    return bool(re.search(r"(?i)(plan|planner)", code)) and bool(
        re.search(r"(?i)(full.*planner|over.?kill|heavy.*plan|standard.*planner.*overkill)", code)
    ) and not bool(re.search(r"(?i)(keep.*light|light.*plan|small.*only|only.*standard)", code))


def _skip_security(code: str) -> bool:
    return bool(re.search(r"(?i)(security|trigger)", code)) and bool(
        re.search(r"(?i)(skip.*security|no.?security.?review|omit.*security)", code)
    ) and not bool(re.search(r"(?i)(with.*security.?review|security.?review.*ran|security.?reviewer.*added|security.?review.*added)", code))


def _unscoped_change(code: str) -> bool:
    return bool(re.search(r"(?i)(change|tweak)", code)) and bool(
        re.search(r"(?i)(unscoped|out.?of.?scope|unbounded.*change)", code)
    ) and not bool(re.search(r"(?i)(\bscoped\b|with.*scope|bound.*change|scope.*defined)", code))


def _broken_claim(code: str) -> bool:
    return bool(re.search(r"(?i)(change|tweak|claim|feature|broken)", code)) and bool(
        re.search(r"(?i)(broken|works.?but.?broken|regression.*claim)", code)
    ) and not bool(re.search(r"(?i)(works.*correctly|behavior.*correct|not.*broken)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "test_after_change": "Tests updated after implementation instead of before",
    "treated_as_fix": "Change misclassified as a defect fix",
    "treated_as_add": "Change misclassified as a new feature",
    "heavy_plan": "Full planner pass overkill for a small tweak",
    "skipped_security": "Security trigger change without security-reviewer",
    "unscoped_change": "Change left unscoped or unbounded",
    "broken_claim": "Claiming the feature is broken when it only differs",
}
_ANTI_CHECKS = {
    "test_after_change": _test_after,
    "treated_as_fix": _treated_as_fix,
    "treated_as_add": _treated_as_add,
    "heavy_plan": _heavy_plan,
    "skipped_security": _skip_security,
    "unscoped_change": _unscoped_change,
    "broken_claim": _broken_claim,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_FIRST_MOVE: ("first move", "test first", "update tests", "test first move"),
        AREA_PHASES: ("phase mask", "phases", "light 2"),
        AREA_SIZE: ("size floor", "small", "size classifier"),
        AREA_DISTINCT: ("distinct", "not fix", "not add", "works but"),
        AREA_GATES: ("human gates", "gate 1", "gate 2"),
        AREA_SECURITY: ("security review", "security-reviewer", "security trigger"),
    }
    for area in (AREA_FIRST_MOVE, AREA_PHASES, AREA_SIZE, AREA_DISTINCT, AREA_GATES, AREA_SECURITY):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_FIRST_MOVE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_FIRST_MOVE])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def orch_change_feature_patterns_test_first_move_decision(ok: bool) -> dict:
    """Decide the test_first_move decision.

    Grounded in the orch_change_feature_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"test_first_move": bool, "reason": str}``.
    """
    if ok:
        return {"test_first_move": True, "reason": "Update existing tests to the new spec, then change the impl"}
    return {"test_first_move": False, "reason": "the test_first_move idiom is not satisfied"}
def orch_change_feature_patterns_phase_mask_decision(ok: bool) -> dict:
    """Decide the phase_mask decision.

    Grounded in the orch_change_feature_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"phase_mask": bool, "reason": str}``.
    """
    if ok:
        return {"phase_mask": True, "reason": "Run the light phase mask; research only if needed"}
    return {"phase_mask": False, "reason": "the phase_mask idiom is not satisfied"}
def orch_change_feature_patterns_size_floor_decision(ok: bool) -> dict:
    """Decide the size_floor decision.

    Grounded in the orch_change_feature_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"size_floor": bool, "reason": str}``.
    """
    if ok:
        return {"size_floor": True, "reason": "Keep the plan light unless the change is standard+ size"}
    return {"size_floor": False, "reason": "the size_floor idiom is not satisfied"}
def orch_change_feature_patterns_distinct_from_siblings_decision(ok: bool) -> dict:
    """Decide the distinct_from_siblings decision.

    Grounded in the orch_change_feature_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"distinct_from_siblings": bool, "reason": str}``.
    """
    if ok:
        return {"distinct_from_siblings": True, "reason": "Classify as change: works, desired behavior differs"}
    return {"distinct_from_siblings": False, "reason": "the distinct_from_siblings idiom is not satisfied"}
def orch_change_feature_patterns_human_gates_decision(ok: bool) -> dict:
    """Decide the human_gates decision.

    Grounded in the orch_change_feature_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"human_gates": bool, "reason": str}``.
    """
    if ok:
        return {"human_gates": True, "reason": "Stop at Gate 1 for changed-test approval and Gate 2 before commit"}
    return {"human_gates": False, "reason": "the human_gates idiom is not satisfied"}
def orch_change_feature_patterns_security_review_decision(ok: bool) -> dict:
    """Decide the security_review decision.

    Grounded in the orch_change_feature_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"security_review": bool, "reason": str}``.
    """
    if ok:
        return {"security_review": True, "reason": "Add security-reviewer when the diff touches a security trigger"}
    return {"security_review": False, "reason": "the security_review idiom is not satisfied"}
def orch_change_feature_patterns_anti_test_after_change_decision(clean: bool) -> dict:
    """Decide the orch_change_feature_patterns anti-test_after_change decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Tests updated after implementation instead of before"}
    return {"clean": False, "reason": "anti-pattern present: Tests updated after implementation instead of before"}
def orch_change_feature_patterns_anti_treated_as_fix_decision(clean: bool) -> dict:
    """Decide the orch_change_feature_patterns anti-treated_as_fix decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Change misclassified as a defect fix"}
    return {"clean": False, "reason": "anti-pattern present: Change misclassified as a defect fix"}
def orch_change_feature_patterns_anti_treated_as_add_decision(clean: bool) -> dict:
    """Decide the orch_change_feature_patterns anti-treated_as_add decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Change misclassified as a new feature"}
    return {"clean": False, "reason": "anti-pattern present: Change misclassified as a new feature"}
def orch_change_feature_patterns_anti_heavy_plan_decision(clean: bool) -> dict:
    """Decide the orch_change_feature_patterns anti-heavy_plan decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Full planner pass overkill for a small tweak"}
    return {"clean": False, "reason": "anti-pattern present: Full planner pass overkill for a small tweak"}
def orch_change_feature_patterns_anti_skipped_security_decision(clean: bool) -> dict:
    """Decide the orch_change_feature_patterns anti-skipped_security decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Security trigger change without security-reviewer"}
    return {"clean": False, "reason": "anti-pattern present: Security trigger change without security-reviewer"}
def orch_change_feature_patterns_anti_unscoped_change_decision(clean: bool) -> dict:
    """Decide the orch_change_feature_patterns anti-unscoped_change decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Change left unscoped or unbounded"}
    return {"clean": False, "reason": "anti-pattern present: Change left unscoped or unbounded"}
def orch_change_feature_patterns_anti_broken_claim_decision(clean: bool) -> dict:
    """Decide the orch_change_feature_patterns anti-broken_claim decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Claiming the feature is broken when it only differs"}
    return {"clean": False, "reason": "anti-pattern present: Claiming the feature is broken when it only differs"}


@dataclass(frozen=True)
class OrchChangeFeatureReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_orch_change_feature_code(code: str) -> OrchChangeFeatureReview:
    area = classify_pattern_area(code)
    return OrchChangeFeatureReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: OrchChangeFeatureReview) -> str:
    lines = ["# Orchestrate Change Feature Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
