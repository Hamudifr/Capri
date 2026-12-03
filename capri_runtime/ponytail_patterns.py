"""Ponytail patterns core (S754).

Deterministic, stdlib-only model of ECC's `ponytail` skill: Lazy senior dev mode: the smallest complete change that fully solves the task, walking the reuse ladder and never cutting validation, security, or accessibility The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, review, decision-ladder, and level** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (scope_skipped, ladder_bypassed, reuse_missed, bloat_added, root_cause_ignored,
  safeguard_cut, dependency_for_few_lines, one_liner_needs_decode, check_omitted,
  comment_what_not_why, value_reformed, structure_diverged);
* ``LADDER_RUNGS`` / ``walk_ladder(...)`` -> the first ladder rung that fully
  works, encoded as ordered data plus executable selection;
* ``LEVELS`` / ``level_behavior(level)`` -> the lite/full/ultra behavior;
* ``PonytailReview`` / ``review_ponytail_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_SCOPE", "AREA_LADDER", "AREA_REUSE", "AREA_MINIMALISM", "AREA_CORRECTNESS", "AREA_SAFEGUARDS",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "LADDER_RUNGS", "LEVELS", "DEFAULT_LEVEL",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "walk_ladder", "level_behavior",
    "PonytailReview", "review_ponytail_code", "format_review",
]

AREA_SCOPE = "scope"
AREA_LADDER = "decision_ladder"
AREA_REUSE = "reuse_first"
AREA_MINIMALISM = "minimal_diff"
AREA_CORRECTNESS = "correctness_discipline"
AREA_SAFEGUARDS = "never_cut"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SCOPE: 'Scope: read the task and list every place the change must reach before writing',
    AREA_LADDER: 'Decision ladder: walk the rungs from does-it-need-to-exist through minimum code, taking the first that fully works',
    AREA_REUSE: 'Reuse first: use what the codebase, standard library, platform, or installed deps already provide before writing new',
    AREA_MINIMALISM: 'Minimal diff: no unrequested abstraction, wrapper, boilerplate, or for-later code; deletion beats addition',
    AREA_CORRECTNESS: 'Correctness discipline: finish every needed part, fix the root cause once, handle edge cases, and leave a small test',
    AREA_SAFEGUARDS: 'Never cut: validation at trust boundaries, error handling that prevents data loss, security, and accessibility',
}

IDIOMS: Dict[str, str] = {
    AREA_SCOPE: 'Read the task and list every place the change must reach before writing code',
    AREA_LADDER: 'Walk the decision ladder and take the first rung that fully works',
    AREA_REUSE: 'Reuse the codebase, standard library, platform, or installed dependency before writing new',
    AREA_MINIMALISM: 'Strip unrequested abstraction and boilerplate so deletion beats addition',
    AREA_CORRECTNESS: 'Fix the root cause once, handle edge cases, and leave a small test for non-trivial logic',
    AREA_SAFEGUARDS: 'Never cut trust-boundary validation, error handling, security, or accessibility',
}

ANTI_PATTERNS: Dict[str, str] = {
    'scope_skipped': 'Change made without listing every place it must reach',
    'ladder_bypassed': 'New code written before checking existing options',
    'reuse_missed': 'Reinventing what already exists',
    'bloat_added': 'Unrequested abstraction or boilerplate added',
    'root_cause_ignored': 'Bug fixed at the call site instead of the root',
    'safeguard_cut': 'Trust-boundary validation or security cut for brevity',
    'dependency_for_few_lines': 'Dependency added for a few lines of code',
    'one_liner_needs_decode': 'A one-liner that needs decoding added',
    'check_omitted': 'New non-trivial logic left without a check',
    'comment_what_not_why': 'Comment explains what the code does instead of why',
    'value_reformed': 'Values kept in a different form than the platform provides',
    'structure_diverged': 'Code structure diverged from the codebase existing layers',
}

# The 6-rung reuse decision ladder, in the order the source walks it. Each rung
# is (key, description); walk_ladder() returns the key of the first rung whose
# requirement is satisfied.
LADDER_RUNGS: Tuple[Tuple[str, str], ...] = (
    ("need_to_exist", "Does it need to exist — skip features, options and flexibility nobody asked for"),
    ("already_in_codebase", "Already in this codebase — use it the way the surrounding code does"),
    ("stdlib_platform", "Standard library or a platform feature — use it, unless the project has its own"),
    ("installed_dep", "An installed dependency — use it, never add one for a few lines"),
    ("one_line", "Can it be one line a reader gets at a glance"),
    ("minimum_code", "Otherwise — the minimum code that works"),
)

# The lite/full/ultra levels from the source's Levels table.
LEVELS: Dict[str, str] = {
    "lite": 'Build what was asked; name the smaller option in one line and let the user pick',
    "full": "The rules above (default)",
    "ultra": 'Also question the request: push back on any part the need does not justify',
}

DEFAULT_LEVEL = "full"


def _check_scope_skipped(code: str) -> bool:
    if not re.search(r"change written without listing every place it must reach", code, re.IGNORECASE):
        return False
    return not re.search(r"change written after listing every place it must reach", code, re.IGNORECASE)

def _check_ladder_bypassed(code: str) -> bool:
    if not re.search(r"new code written before checking the codebase or standard library", code, re.IGNORECASE):
        return False
    return not re.search(r"code chosen after walking the decision ladder", code, re.IGNORECASE)

def _check_reuse_missed(code: str) -> bool:
    if not re.search(r"new helper or component written when one already exists in the codebase", code, re.IGNORECASE):
        return False
    return not re.search(r"existing codebase helper or component reused", code, re.IGNORECASE)

def _check_bloat_added(code: str) -> bool:
    if not re.search(r"unrequested abstraction wrapper or boilerplate added for later use", code, re.IGNORECASE):
        return False
    return not re.search(r"no unrequested abstraction or boilerplate added", code, re.IGNORECASE)

def _check_root_cause_ignored(code: str) -> bool:
    if not re.search(r"bug fixed at the call site instead of once in the shared code", code, re.IGNORECASE):
        return False
    return not re.search(r"root cause fixed once in the shared code", code, re.IGNORECASE)

def _check_safeguard_cut(code: str) -> bool:
    if not re.search(r"trust-boundary validation or security cut to keep the code small", code, re.IGNORECASE):
        return False
    return not re.search(r"trust-boundary validation and security preserved", code, re.IGNORECASE)

def _check_dependency_for_few_lines(code: str) -> bool:
    if not re.search(r"dependency added for a few lines of code", code, re.IGNORECASE):
        return False
    return not re.search(r"no dependency added for a few lines of code", code, re.IGNORECASE)

def _check_one_liner_needs_decode(code: str) -> bool:
    if not re.search(r"one-liner that needs decoding", code, re.IGNORECASE):
        return False
    return not re.search(r"one-liner a reader gets at a glance", code, re.IGNORECASE)

def _check_check_omitted(code: str) -> bool:
    if not re.search(r"new non-trivial logic left without a check", code, re.IGNORECASE):
        return False
    return not re.search(r"new non-trivial logic leaves a small test", code, re.IGNORECASE)

def _check_comment_what_not_why(code: str) -> bool:
    if not re.search(r"comment explains what the code does instead of the why", code, re.IGNORECASE):
        return False
    return not re.search(r"comment explains only the why the code cannot show", code, re.IGNORECASE)

def _check_value_reformed(code: str) -> bool:
    if not re.search(r"values kept in a different form than the platform provides", code, re.IGNORECASE):
        return False
    return not re.search(r"values kept in the form the platform already gives", code, re.IGNORECASE)

def _check_structure_diverged(code: str) -> bool:
    if not re.search(r"code structure diverged from the codebase existing layers", code, re.IGNORECASE):
        return False
    return not re.search(r"code structure kept the codebase existing layers", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'scope_skipped': _check_scope_skipped,
    'ladder_bypassed': _check_ladder_bypassed,
    'reuse_missed': _check_reuse_missed,
    'bloat_added': _check_bloat_added,
    'root_cause_ignored': _check_root_cause_ignored,
    'safeguard_cut': _check_safeguard_cut,
    'dependency_for_few_lines': _check_dependency_for_few_lines,
    'one_liner_needs_decode': _check_one_liner_needs_decode,
    'check_omitted': _check_check_omitted,
    'comment_what_not_why': _check_comment_what_not_why,
    'value_reformed': _check_value_reformed,
    'structure_diverged': _check_structure_diverged
}

_CLASSIFY_SIGNALS = {
    AREA_SCOPE: ['scope reads the task', 'lists every place', 'before writing'],
    AREA_LADDER: ['decision ladder', 'first option that fully works', 'walks the rungs'],
    AREA_REUSE: ['reuse first', 'standard library', 'installed dependencies'],
    AREA_MINIMALISM: ['minimal diff', 'unrequested abstraction', 'deletion beats addition'],
    AREA_CORRECTNESS: ['correctness discipline', 'root cause once', 'leaves a small test'],
    AREA_SAFEGUARDS: ['never cut', 'trust-boundary validation', 'accessibility'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_SCOPE, AREA_LADDER, AREA_REUSE, AREA_MINIMALISM, AREA_CORRECTNESS, AREA_SAFEGUARDS):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_SCOPE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SCOPE])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def walk_ladder(*, needed: bool = True, in_codebase: bool = False,
                stdlib_platform: bool = False, installed_dep: bool = False,
                one_line: bool = False) -> str:
    """Return the key of the first ladder rung that fully works.

    Walks ``LADDER_RUNGS`` in order and takes the first rung whose requirement
    is satisfied: rung 1 resolves to a skip when the feature is not needed,
    then each subsequent rung is taken when its option is available. Falls
    through to ``minimum_code`` when nothing cheaper applies.
    """
    if not needed:
        return LADDER_RUNGS[0][0]
    if in_codebase:
        return LADDER_RUNGS[1][0]
    if stdlib_platform:
        return LADDER_RUNGS[2][0]
    if installed_dep:
        return LADDER_RUNGS[3][0]
    if one_line:
        return LADDER_RUNGS[4][0]
    return LADDER_RUNGS[5][0]


def level_behavior(level: str) -> str:
    """Return the behavior description for a level (lite/full/ultra)."""
    return LEVELS.get(level, LEVELS[DEFAULT_LEVEL])


@dataclass(frozen=True)
class PonytailReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_ponytail_code(code: str) -> PonytailReview:
    area = classify_pattern_area(code)
    return PonytailReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: PonytailReview) -> str:
    lines = ["# Ponytail Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
