"""Ponytail patterns core (S754).

Deterministic, stdlib-only model of ECC's `ponytail` skill: Lazy senior dev mode: the smallest complete change that fully solves the task, walking the reuse ladder and never cutting validation, security, or accessibility The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection with provenance, review, decision-ladder, and level** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (scope_skipped, ladder_bypassed, reuse_missed, bloat_added, root_cause_ignored,
  safeguard_cut, dependency_for_few_lines, one_liner_needs_decode, check_omitted,
  comment_what_not_why, value_reformed, structure_diverged);
* ``EXTRACTED`` / ``INFERRED`` provenance tags: each detected anti-pattern is
  tagged ``EXTRACTED`` when its exact affirmative phrase is present in the
  input (read directly) or ``INFERRED`` when only a looser paraphrase fires
  (derived by the module) -- the Graphify edge-provenance discipline applied
  to review findings;
* ``detect_anti_patterns_with_provenance(code)`` -> ``[(key, provenance), ...]``;
* ``LADDER_RUNGS`` / ``walk_ladder(...)`` -> the first ladder rung that fully
  works, encoded as ordered data plus executable selection;
* ``LEVELS`` / ``level_behavior(level)`` -> the lite/full/ultra behavior;
* ``PonytailReview`` / ``review_ponytail_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
"AREA_SCOPE", "AREA_LADDER", "AREA_REUSE", "AREA_MINIMALISM", "AREA_CORRECTNESS", "AREA_SAFEGUARDS",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "EXTRACTED", "INFERRED", "AMBIGUOUS", "PROVENANCE_TIERS",
    "LADDER_RUNGS", "LEVELS", "DEFAULT_LEVEL",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "detect_anti_patterns_with_provenance",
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

# Provenance tags for review findings. EXTRACTED = the exact affirmative
# phrase is present in the input (read directly); INFERRED = only a looser
# paraphrase fired (derived by the module); AMBIGUOUS = only a weak
# uncertainty marker fired (flag for review, never omit). Three-tier,
# matching Graphify's full EXTRACTED/INFERRED/AMBIGUOUS edge-provenance
# discipline.
EXTRACTED = "EXTRACTED"
INFERRED = "INFERRED"
AMBIGUOUS = "AMBIGUOUS"
PROVENANCE_TIERS: Tuple[str, ...] = (EXTRACTED, INFERRED, AMBIGUOUS)

# Each anti-pattern is data: a human description, the exact affirmative regex
# (EXTRACTED path), a looser inferred affirmative regex (INFERRED path), a
# weak uncertainty marker (AMBIGUOUS path), and the guard regex that
# suppresses a false positive when the positive restatement is present.
_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    'scope_skipped': {
        'description': 'Change made without listing every place it must reach',
        'affirm': r"change written without listing every place it must reach",
        'inferred': r"change proceeded without first mapping its full reach",
        'ambiguous': r"change made without clear scope",
        'guard': r"change written after listing every place it must reach",
    },
    'ladder_bypassed': {
        'description': 'New code written before checking existing options',
        'affirm': r"new code written before checking the codebase or standard library",
        'inferred': r"wrote new code before checking what already exists",
        'ambiguous': r"code written without checking first",
        'guard': r"code chosen after walking the decision ladder",
    },
    'reuse_missed': {
        'description': 'Reinventing what already exists',
        'affirm': r"new helper or component written when one already exists in the codebase",
        'inferred': r"rebuilt a helper that the codebase already provides",
        'ambiguous': r"something rebuilt that may already exist",
        'guard': r"existing codebase helper or component reused",
    },
    'bloat_added': {
        'description': 'Unrequested abstraction or boilerplate added',
        'affirm': r"unrequested abstraction wrapper or boilerplate added for later use",
        'inferred': r"added wrappers and abstractions for future use that was never requested",
        'ambiguous': r"extra layer added unclearly needed",
        'guard': r"no unrequested abstraction or boilerplate added",
    },
    'root_cause_ignored': {
        'description': 'Bug fixed at the call site instead of the root',
        'affirm': r"bug fixed at the call site instead of once in the shared code",
        'inferred': r"patched each caller instead of fixing the shared root",
        'ambiguous': r"fix applied unclearly at the root",
        'guard': r"root cause fixed once in the shared code",
    },
    'safeguard_cut': {
        'description': 'Trust-boundary validation or security cut for brevity',
        'affirm': r"trust-boundary validation or security cut to keep the code small",
        'inferred': r"dropped validation or security to shrink the code",
        'ambiguous': r"validation possibly trimmed",
        'guard': r"trust-boundary validation and security preserved",
    },
    'dependency_for_few_lines': {
        'description': 'Dependency added for a few lines of code',
        'affirm': r"dependency added for a few lines of code",
        'inferred': r"pulled in a dependency for a handful of lines",
        'ambiguous': r"dependency added unclearly justified",
        'guard': r"no dependency added for a few lines of code",
    },
    'one_liner_needs_decode': {
        'description': 'A one-liner that needs decoding added',
        'affirm': r"one-liner that needs decoding",
        'inferred': r"a terse line that needs explanation to understand",
        'ambiguous': r"short code unclearly readable",
        'guard': r"one-liner a reader gets at a glance",
    },
    'check_omitted': {
        'description': 'New non-trivial logic left without a check',
        'affirm': r"new non-trivial logic left without a check",
        'inferred': r"new logic added with no test or self-check",
        'ambiguous': r"new logic possibly untested",
        'guard': r"new non-trivial logic leaves a small test",
    },
    'comment_what_not_why': {
        'description': 'Comment explains what the code does instead of why',
        'affirm': r"comment explains what the code does instead of the why",
        'inferred': r"comments restate what the code does rather than the reasoning",
        'ambiguous': r"comment unclearly explains why",
        'guard': r"comment explains only the why the code cannot show",
    },
    'value_reformed': {
        'description': 'Values kept in a different form than the platform provides',
        'affirm': r"values kept in a different form than the platform provides",
        'inferred': r"values reshaped away from the platform's native form",
        'ambiguous': r"values possibly reformed from platform form",
        'guard': r"values kept in the form the platform already gives",
    },
    'structure_diverged': {
        'description': 'Code structure diverged from the codebase existing layers',
        'affirm': r"code structure diverged from the codebase existing layers",
        'inferred': r"new structure that departs from the codebase's existing layers",
        'ambiguous': r"structure possibly diverging from codebase",
        'guard': r"code structure kept the codebase existing layers",
    },
}

ANTI_PATTERNS: Dict[str, str] = {
    key: defs["description"] for key, defs in _ANTI_DEFS.items()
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


def _check_anti(defs: Dict[str, str], code: str) -> Optional[str]:
    """Return the provenance tag for an anti-pattern, or None if not fired.

    EXTRACTED fires first (the exact affirmative is present); otherwise the
    looser inferred affirmative is tried; otherwise the weak uncertainty
    marker (AMBIGUOUS). The guard suppresses a hit whenever the positive
    restatement is present, regardless of which path fired.
    """
    guard = re.compile(defs["guard"], re.IGNORECASE)
    if not guard.search(code):
        if re.search(defs["affirm"], code, re.IGNORECASE):
            return EXTRACTED
        if re.search(defs["inferred"], code, re.IGNORECASE):
            return INFERRED
        if re.search(defs["ambiguous"], code, re.IGNORECASE):
            return AMBIGUOUS
    return None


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


def detect_anti_patterns_with_provenance(code: str) -> List[Tuple[str, str]]:
    """Return sorted ``(anti_pattern_key, provenance)`` pairs fired by the text.

    Provenance is ``EXTRACTED`` when the exact affirmative phrase is present
    (read directly) or ``INFERRED`` when only a looser paraphrase fired
    (derived by the module).
    """
    hits = []
    for name, defs in _ANTI_DEFS.items():
        provenance = _check_anti(defs, code)
        if provenance is not None:
            hits.append((name, provenance))
    return sorted(hits, key=lambda pair: pair[0])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    return [key for key, _ in detect_anti_patterns_with_provenance(code)]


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
    provenance: Tuple[Tuple[str, str], ...]
    idiom: str


def review_ponytail_code(code: str) -> PonytailReview:
    area = classify_pattern_area(code)
    provenance = detect_anti_patterns_with_provenance(code)
    return PonytailReview(
        area=area,
        anti_patterns=tuple(key for key, _ in provenance),
        provenance=tuple(provenance),
        idiom=select_idiom(area),
    )


def format_review(review: PonytailReview) -> str:
    lines = ["# Ponytail Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        tagged = ", ".join(f"{key} [{prov}]" for key, prov in review.provenance)
        lines.append("anti-patterns: " + tagged)
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
