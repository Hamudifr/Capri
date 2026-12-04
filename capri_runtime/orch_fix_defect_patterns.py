"""Orchestrate Fix Defect patterns core (S510).

Deterministic, stdlib-only model of ECC's `orch-fix-defect` skill:
fixing a bug by reproducing it as a failing regression test, fixing
to green, reviewing, and gating the commit. Small size floor, phase
mask 0 -> (light 2 if root cause unclear) -> 4 -> 5 -> 6, with the
distinctive first move: prove the bug exists as a new failing test
before touching the implementation. The adoptable deterministic core
is the **classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> fix area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (fix without reproduction, unscoped root cause,
  treated-as-change, missing regression test, skipped review,
  oversized fix, security path missed);
* ``OrchFixDefectReview`` / ``review_orch_fix_defect_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_REPRO", "AREA_PHASES", "AREA_ROOT_CAUSE", "AREA_DISTINCT", "AREA_GATES",
    "AREA_REGRESSION", "AREA_SECURITY", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "OrchFixDefectReview", "review_orch_fix_defect_code", "format_review",
"orch_fix_defect_patterns_reproduce_first_decision", "orch_fix_defect_patterns_phase_mask_decision", "orch_fix_defect_patterns_root_cause_scope_decision", "orch_fix_defect_patterns_distinct_from_siblings_decision", "orch_fix_defect_patterns_human_gates_decision", "orch_fix_defect_patterns_regression_test_decision", "orch_fix_defect_patterns_security_review_decision", "orch_fix_defect_patterns_anti_fix_without_repro_decision", "orch_fix_defect_patterns_anti_unscoped_root_cause_decision", "orch_fix_defect_patterns_anti_treated_as_change_decision", "orch_fix_defect_patterns_anti_missing_regression_decision", "orch_fix_defect_patterns_anti_skipped_review_decision", "orch_fix_defect_patterns_anti_oversized_fix_decision", "orch_fix_defect_patterns_anti_missed_security_decision", ]

AREA_REPRO = "reproduce_first"
AREA_PHASES = "phase_mask"
AREA_ROOT_CAUSE = "root_cause_scope"
AREA_DISTINCT = "distinct_from_siblings"
AREA_GATES = "human_gates"
AREA_REGRESSION = "regression_test"
AREA_SECURITY = "security_review"

PATTERN_AREAS: Dict[str, str] = {
    AREA_REPRO: "Reproduce first: write a new failing test proving the bug",
    AREA_PHASES: "Phase mask: 0 -> (light 2) -> 4 -> 5 -> 6; research usually skipped",
    AREA_ROOT_CAUSE: "Root cause: scope with code-explorer when unclear; escalate builds",
    AREA_DISTINCT: "Distinct: broken — not change, not add",
    AREA_GATES: "Human gates: Gate 2 pre-commit (Gate 1 only if a plan was made)",
    AREA_REGRESSION: "Regression test: a new failing test, fixed to green",
    AREA_SECURITY: "Security review: security-reviewer in security-sensitive paths",
}

IDIOMS: Dict[str, str] = {
    AREA_REPRO: "Write the failing test reproducing the bug before fixing",
    AREA_PHASES: "Run the light phase mask; research is usually skipped",
    AREA_ROOT_CAUSE: "Scope the root cause with code-explorer when it is unclear",
    AREA_DISTINCT: "Classify as fix: behavior is broken or wrong",
    AREA_GATES: "Stop at Gate 2 before commit; Gate 1 only if a plan exists",
    AREA_REGRESSION: "Keep the regression test green; it proves the fix",
    AREA_SECURITY: "Add security-reviewer when the defect sits in a sensitive path",
}


def _fix_no_repro(code: str) -> bool:
    return bool(re.search(r"(?i)(fix|defect|bug)", code)) and bool(
        re.search(r"(?i)(no.?reproduc|fix.*without.*test|change.*code.*first)", code)
    ) and not bool(re.search(r"(?i)(failing.*test|reproduce)", code))


def _unscoped_root(code: str) -> bool:
    return bool(re.search(r"(?i)(root.?cause|fix)", code)) and bool(
        re.search(r"(?i)(unscoped|shotgun|guess|without.*explor)", code)
    ) and not bool(re.search(r"(?i)(code.?explorer|explor.*root.*cause|root.*explored|scoped.*root|with.*scope)", code))


def _treated_as_change(code: str) -> bool:
    return bool(re.search(r"(?i)(fix|defect|treat|behavior)", code)) and bool(
        re.search(r"(?i)(treat.*as.*change|behavior.*different.*not.*broken|change.*instead)", code)
    ) and not bool(re.search(r"(?i)(actually.*broken|truly.*broken|is.*broken)", code))


def _missing_regression(code: str) -> bool:
    return bool(re.search(r"(?i)(fix|test)", code)) and bool(
        re.search(r"(?i)(no.?regression|skip.*test|no.*test.*added)", code)
    ) and not bool(re.search(r"(?i)(add.*regression.*test|regression.*test.*written|new.*failing.*test)", code))


def _skipped_review(code: str) -> bool:
    return bool(re.search(r"(?i)(review|code.?review)", code)) and bool(
        re.search(r"(?i)(skip.*review|no.*review|omit.*review)", code)
    ) and not bool(re.search(r"(?i)(reviewer|review.*ran)", code))


def _oversized_fix(code: str) -> bool:
    return bool(re.search(r"(?i)(fix)", code)) and bool(
        re.search(r"(?i)(over.?sized|refactor.*instead.*fix|scope.*creep)", code)
    ) and not bool(re.search(r"(?i)(minimal|small)", code))


def _missed_security(code: str) -> bool:
    return bool(re.search(r"(?i)(security|sensitive|path)", code)) and bool(
        re.search(r"(?i)(miss.*security|no.*security.?review|omit.*reviewer)", code)
    ) and not bool(re.search(r"(?i)(with.*security.?review|security.?review.*ran|security.?reviewer.*added)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "fix_without_repro": "Fixing without a failing reproduction test first",
    "unscoped_root_cause": "Shotgun fixing without root-cause exploration",
    "treated_as_change": "Defect misclassified as a feature change",
    "missing_regression": "No regression test added for the fix",
    "skipped_review": "Fix committed without code review",
    "oversized_fix": "Fix scope creeping into a refactor",
    "missed_security": "Security-sensitive defect without security-reviewer",
}
_ANTI_CHECKS = {
    "fix_without_repro": _fix_no_repro,
    "unscoped_root_cause": _unscoped_root,
    "treated_as_change": _treated_as_change,
    "missing_regression": _missing_regression,
    "skipped_review": _skipped_review,
    "oversized_fix": _oversized_fix,
    "missed_security": _missed_security,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_REPRO: ("reproduce first", "reproduce", "failing test"),
        AREA_PHASES: ("phase mask", "phases", "light 2"),
        AREA_ROOT_CAUSE: ("root cause", "root-cause scope", "code-explorer"),
        AREA_DISTINCT: ("distinct", "not change", "not add", "broken"),
        AREA_GATES: ("human gates", "gate 2", "gate 1"),
        AREA_REGRESSION: ("regression test", "regression", "test to green"),
        AREA_SECURITY: ("security review", "security-reviewer", "security-sensitive"),
    }
    for area in (AREA_REPRO, AREA_PHASES, AREA_ROOT_CAUSE, AREA_DISTINCT, AREA_GATES, AREA_REGRESSION, AREA_SECURITY):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_REPRO


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_REPRO])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def orch_fix_defect_patterns_reproduce_first_decision(ok: bool) -> dict:
    """Decide the reproduce_first decision.

    Grounded in the orch_fix_defect_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"reproduce_first": bool, "reason": str}``.
    """
    if ok:
        return {"reproduce_first": True, "reason": "Write the failing test reproducing the bug before fixing"}
    return {"reproduce_first": False, "reason": "the reproduce_first idiom is not satisfied"}
def orch_fix_defect_patterns_phase_mask_decision(ok: bool) -> dict:
    """Decide the phase_mask decision.

    Grounded in the orch_fix_defect_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"phase_mask": bool, "reason": str}``.
    """
    if ok:
        return {"phase_mask": True, "reason": "Run the light phase mask; research is usually skipped"}
    return {"phase_mask": False, "reason": "the phase_mask idiom is not satisfied"}
def orch_fix_defect_patterns_root_cause_scope_decision(ok: bool) -> dict:
    """Decide the root_cause_scope decision.

    Grounded in the orch_fix_defect_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"root_cause_scope": bool, "reason": str}``.
    """
    if ok:
        return {"root_cause_scope": True, "reason": "Scope the root cause with code-explorer when it is unclear"}
    return {"root_cause_scope": False, "reason": "the root_cause_scope idiom is not satisfied"}
def orch_fix_defect_patterns_distinct_from_siblings_decision(ok: bool) -> dict:
    """Decide the distinct_from_siblings decision.

    Grounded in the orch_fix_defect_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"distinct_from_siblings": bool, "reason": str}``.
    """
    if ok:
        return {"distinct_from_siblings": True, "reason": "Classify as fix: behavior is broken or wrong"}
    return {"distinct_from_siblings": False, "reason": "the distinct_from_siblings idiom is not satisfied"}
def orch_fix_defect_patterns_human_gates_decision(ok: bool) -> dict:
    """Decide the human_gates decision.

    Grounded in the orch_fix_defect_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"human_gates": bool, "reason": str}``.
    """
    if ok:
        return {"human_gates": True, "reason": "Stop at Gate 2 before commit; Gate 1 only if a plan exists"}
    return {"human_gates": False, "reason": "the human_gates idiom is not satisfied"}
def orch_fix_defect_patterns_regression_test_decision(ok: bool) -> dict:
    """Decide the regression_test decision.

    Grounded in the orch_fix_defect_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"regression_test": bool, "reason": str}``.
    """
    if ok:
        return {"regression_test": True, "reason": "Keep the regression test green; it proves the fix"}
    return {"regression_test": False, "reason": "the regression_test idiom is not satisfied"}
def orch_fix_defect_patterns_security_review_decision(ok: bool) -> dict:
    """Decide the security_review decision.

    Grounded in the orch_fix_defect_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"security_review": bool, "reason": str}``.
    """
    if ok:
        return {"security_review": True, "reason": "Add security-reviewer when the defect sits in a sensitive path"}
    return {"security_review": False, "reason": "the security_review idiom is not satisfied"}
def orch_fix_defect_patterns_anti_fix_without_repro_decision(clean: bool) -> dict:
    """Decide the orch_fix_defect_patterns anti-fix_without_repro decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Fixing without a failing reproduction test first"}
    return {"clean": False, "reason": "anti-pattern present: Fixing without a failing reproduction test first"}
def orch_fix_defect_patterns_anti_unscoped_root_cause_decision(clean: bool) -> dict:
    """Decide the orch_fix_defect_patterns anti-unscoped_root_cause decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Shotgun fixing without root-cause exploration"}
    return {"clean": False, "reason": "anti-pattern present: Shotgun fixing without root-cause exploration"}
def orch_fix_defect_patterns_anti_treated_as_change_decision(clean: bool) -> dict:
    """Decide the orch_fix_defect_patterns anti-treated_as_change decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Defect misclassified as a feature change"}
    return {"clean": False, "reason": "anti-pattern present: Defect misclassified as a feature change"}
def orch_fix_defect_patterns_anti_missing_regression_decision(clean: bool) -> dict:
    """Decide the orch_fix_defect_patterns anti-missing_regression decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No regression test added for the fix"}
    return {"clean": False, "reason": "anti-pattern present: No regression test added for the fix"}
def orch_fix_defect_patterns_anti_skipped_review_decision(clean: bool) -> dict:
    """Decide the orch_fix_defect_patterns anti-skipped_review decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Fix committed without code review"}
    return {"clean": False, "reason": "anti-pattern present: Fix committed without code review"}
def orch_fix_defect_patterns_anti_oversized_fix_decision(clean: bool) -> dict:
    """Decide the orch_fix_defect_patterns anti-oversized_fix decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Fix scope creeping into a refactor"}
    return {"clean": False, "reason": "anti-pattern present: Fix scope creeping into a refactor"}
def orch_fix_defect_patterns_anti_missed_security_decision(clean: bool) -> dict:
    """Decide the orch_fix_defect_patterns anti-missed_security decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Security-sensitive defect without security-reviewer"}
    return {"clean": False, "reason": "anti-pattern present: Security-sensitive defect without security-reviewer"}


@dataclass(frozen=True)
class OrchFixDefectReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_orch_fix_defect_code(code: str) -> OrchFixDefectReview:
    area = classify_pattern_area(code)
    return OrchFixDefectReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: OrchFixDefectReview) -> str:
    lines = ["# Orchestrate Fix Defect Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
