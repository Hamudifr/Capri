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
]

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
