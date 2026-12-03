"""Intent-Driven Development patterns core (S692).

Deterministic, stdlib-only model of ECC's `intent-driven-development` skill: Turning ambiguous or high-impact changes into scoped, verifiable acceptance criteria before or alongside implementation The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (ceremony, unverifiable_ac, over_asking, skip_context, no_risk_review, stale_handoff);
* ``IntentDrivenDevelopmentReview`` / ``review_intent_driven_development_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_INSPECT", "AREA_DEPTH", "AREA_QUESTIONS", "AREA_CRITERIA", "AREA_RISK", "AREA_HANDOFF",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "IntentDrivenDevelopmentReview", "review_intent_driven_development_code", "format_review",
]

AREA_INSPECT = "context_inspection"
AREA_DEPTH = "depth_selection"
AREA_QUESTIONS = "minimal_questions"
AREA_CRITERIA = "observable_criteria"
AREA_RISK = "risk_review"
AREA_HANDOFF = "handoff_artifacts"

PATTERN_AREAS: Dict[str, str] = {
    AREA_INSPECT: 'Context inspection: read repo, docs, schemas, and test infrastructure first',
    AREA_DEPTH: 'Depth selection: choose Quick Capture or Full Acceptance Brief by risk',
    AREA_QUESTIONS: 'Minimal questions: ask only what cannot be inferred and materially changes scope',
    AREA_CRITERIA: 'Observable criteria: write AC-NNN with starting condition, trigger, and outcome',
    AREA_RISK: 'Risk review: review security, data, migration, and integration risks',
    AREA_HANDOFF: 'Handoff artifacts: prepare verifiable handoffs, reconcile current state',
}

IDIOMS: Dict[str, str] = {
    AREA_INSPECT: 'Inspect context first before asking any question',
    AREA_DEPTH: 'Choose depth based on the risk profile',
    AREA_QUESTIONS: 'Ask only questions that cannot be inferred',
    AREA_CRITERIA: 'Write observable acceptance criteria with starting conditions',
    AREA_RISK: 'Review risks for high-impact changes',
    AREA_HANDOFF: 'Prepare handoffs with reconciled current state',
}

ANTI_PATTERNS: Dict[str, str] = {
    'ceremony': 'Turn specification into ceremony',
    'unverifiable_ac': 'Write unverifiable acceptance criteria',
    'over_asking': 'Ask questions whose answers are inferable',
    'skip_context': 'Ask before inspecting context',
    'no_risk_review': 'Skip risk review for high-impact changes',
    'stale_handoff': 'Handoff without reconciling current state',
}

def _check_ceremony(code: str) -> bool:
    if not re.search(r"specification\ turned\ into\ unnecessary\ ceremony\ instead\ of\ useful\ criteria", code, re.IGNORECASE):
        return False
    return not re.search(r"\bacceptance\ criteria\ written\ without\ ceremony\b", code, re.IGNORECASE)

def _check_unverifiable_ac(code: str) -> bool:
    if not re.search(r"acceptance\ criteria\ written\ that\ cannot\ be\ verified\ or\ tested", code, re.IGNORECASE):
        return False
    return not re.search(r"\bacceptance\ criteria\ written\ to\ be\ observable\ and\ verifiable\b", code, re.IGNORECASE)

def _check_over_asking(code: str) -> bool:
    if not re.search(r"questions\ asked\ whose\ answers\ can\ be\ inferred\ from\ context", code, re.IGNORECASE):
        return False
    return not re.search(r"\bonly\ questions\ asked\ that\ cannot\ be\ inferred\ from\ context\b", code, re.IGNORECASE)

def _check_skip_context(code: str) -> bool:
    if not re.search(r"questions\ asked\ before\ inspecting\ the\ available\ context", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcontext\ inspected\ before\ asking\ any\ question\b", code, re.IGNORECASE)

def _check_no_risk_review(code: str) -> bool:
    if not re.search(r"risk\ review\ skipped\ for\ high-impact\ security\ data\ or\ migration\ changes", code, re.IGNORECASE):
        return False
    return not re.search(r"\brisk\ review\ performed\ for\ all\ high-impact\ changes\b", code, re.IGNORECASE)

def _check_stale_handoff(code: str) -> bool:
    if not re.search(r"handoff\ prepared\ without\ reconciling\ the\ current\ issue\ state", code, re.IGNORECASE):
        return False
    return not re.search(r"\bhandoff\ prepared\ with\ reconciled\ current\ state\ and\ evidence\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'ceremony': _check_ceremony,
    'unverifiable_ac': _check_unverifiable_ac,
    'over_asking': _check_over_asking,
    'skip_context': _check_skip_context,
    'no_risk_review': _check_no_risk_review,
    'stale_handoff': _check_stale_handoff
}

_CLASSIFY_SIGNALS = {
    AREA_INSPECT: ['context inspection', 'read repo', 'inspect context', 'docs schemas'],
    AREA_DEPTH: ['depth selection', 'quick capture', 'full acceptance brief', 'risk profile'],
    AREA_QUESTIONS: ['minimal questions', 'ask only', 'cannot be inferred', 'materially changes scope'],
    AREA_CRITERIA: ['observable criteria', 'ac-nnn', 'starting condition', 'verifiable criteria'],
    AREA_RISK: ['risk review', 'security data migration', 'high-impact changes', 'risk profile'],
    AREA_HANDOFF: ['handoff artifacts', 'verifiable handoffs', 'reconcile current', 'handoff'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_INSPECT, AREA_DEPTH, AREA_QUESTIONS, AREA_CRITERIA, AREA_RISK, AREA_HANDOFF):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_INSPECT


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_INSPECT])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class IntentDrivenDevelopmentReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_intent_driven_development_code(code: str) -> IntentDrivenDevelopmentReview:
    area = classify_pattern_area(code)
    return IntentDrivenDevelopmentReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: IntentDrivenDevelopmentReview) -> str:
    lines = ["# Intent-Driven Development Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
