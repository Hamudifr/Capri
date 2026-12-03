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
]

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
