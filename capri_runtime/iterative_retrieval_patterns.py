"""Iterative Retrieval patterns core (S694).

Deterministic, stdlib-only model of ECC's `iterative-retrieval` skill: A pattern for progressively refining context retrieval to solve the subagent context problem across multiple passes The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (over_specified_query, no_gap_tracking, never_stop, keep_low_relevance, single_pass, no_exclusion);
* ``IterativeRetrievalReview`` / ``review_iterative_retrieval_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_BROAD", "AREA_TERMS", "AREA_GAPS", "AREA_STOP", "AREA_EXCLUDE", "AREA_REFINE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "IterativeRetrievalReview", "review_iterative_retrieval_code", "format_review",
]

AREA_BROAD = "broad_start"
AREA_TERMS = "terminology_learning"
AREA_GAPS = "gap_tracking"
AREA_STOP = "relevance_stopping"
AREA_EXCLUDE = "exclusion"
AREA_REFINE = "refinement_cycles"

PATTERN_AREAS: Dict[str, str] = {
    AREA_BROAD: 'Broad start: begin with broad queries, narrow progressively',
    AREA_TERMS: 'Terminology learning: learn codebase naming conventions from first cycle',
    AREA_GAPS: 'Gap tracking: explicitly identify what is missing to drive refinement',
    AREA_STOP: 'Relevance stopping: stop at good enough, 3 high-relevance beats 10 mediocre',
    AREA_EXCLUDE: 'Exclusion: exclude confidently irrelevant files from consideration',
    AREA_REFINE: 'Refinement cycles: iterate retrieval passes with progressive narrowing',
}

IDIOMS: Dict[str, str] = {
    AREA_BROAD: 'Start broad and narrow progressively',
    AREA_TERMS: 'Learn codebase terminology from the first cycle',
    AREA_GAPS: 'Track what is missing to drive refinement',
    AREA_STOP: 'Stop at good enough with high-relevance results',
    AREA_EXCLUDE: 'Exclude low-relevance files confidently',
    AREA_REFINE: 'Refine retrieval across iteration passes',
}

ANTI_PATTERNS: Dict[str, str] = {
    'over_specified_query': 'Over-specify initial queries',
    'no_gap_tracking': 'Not tracking what is missing',
    'never_stop': 'Continue retrieval past good enough',
    'keep_low_relevance': 'Keep low-relevance files',
    'single_pass': 'Retrieval in a single pass',
    'no_exclusion': 'Not excluding irrelevant files',
}

def _check_over_specified_query(code: str) -> bool:
    if not re.search(r"initial\ queries\ over-specified\ instead\ of\ starting\ broad", code, re.IGNORECASE):
        return False
    return not re.search(r"\binitial\ queries\ broad,\ narrowed\ progressively\b", code, re.IGNORECASE)

def _check_no_gap_tracking(code: str) -> bool:
    if not re.search(r"missing\ context\ not\ tracked\ to\ drive\ refinement", code, re.IGNORECASE):
        return False
    return not re.search(r"\bgaps\ explicitly\ identified\ to\ drive\ refinement\b", code, re.IGNORECASE)

def _check_never_stop(code: str) -> bool:
    if not re.search(r"retrieval\ continued\ past\ good\ enough\ with\ diminishing\ returns", code, re.IGNORECASE):
        return False
    return not re.search(r"\bretrieval\ stopped\ when\ sufficient\ high-relevance\ context\ is\ found\b", code, re.IGNORECASE)

def _check_keep_low_relevance(code: str) -> bool:
    if not re.search(r"low-relevance\ files\ kept\ in\ the\ retrieval\ set", code, re.IGNORECASE):
        return False
    return not re.search(r"\blow-relevance\ files\ excluded\ confidently\b", code, re.IGNORECASE)

def _check_single_pass(code: str) -> bool:
    if not re.search(r"retrieval\ performed\ in\ a\ single\ pass\ without\ refinement", code, re.IGNORECASE):
        return False
    return not re.search(r"\bretrieval\ refined\ across\ multiple\ iteration\ passes\b", code, re.IGNORECASE)

def _check_no_exclusion(code: str) -> bool:
    if not re.search(r"irrelevant\ files\ not\ excluded\ from\ the\ retrieval\ set", code, re.IGNORECASE):
        return False
    return not re.search(r"\birrelevant\ files\ excluded\ confidently\ from\ consideration\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'over_specified_query': _check_over_specified_query,
    'no_gap_tracking': _check_no_gap_tracking,
    'never_stop': _check_never_stop,
    'keep_low_relevance': _check_keep_low_relevance,
    'single_pass': _check_single_pass,
    'no_exclusion': _check_no_exclusion
}

_CLASSIFY_SIGNALS = {
    AREA_BROAD: ['broad start', 'start broad', 'narrow progressively', 'initial queries'],
    AREA_TERMS: ['terminology learning', 'learn codebase', 'naming conventions', 'first cycle'],
    AREA_GAPS: ['gap tracking', 'track what is missing', 'missing context', 'explicit gap identification'],
    AREA_STOP: ['relevance stopping', 'stop at good enough', 'high-relevance', 'sufficient context'],
    AREA_EXCLUDE: ['exclusion', 'exclude confidently', 'low-relevance files', 'irrelevant files'],
    AREA_REFINE: ['refinement cycles', 'iterate retrieval', 'progressive narrowing', 'iteration passes'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_BROAD, AREA_TERMS, AREA_GAPS, AREA_STOP, AREA_EXCLUDE, AREA_REFINE):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_BROAD


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_BROAD])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class IterativeRetrievalReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_iterative_retrieval_code(code: str) -> IterativeRetrievalReview:
    area = classify_pattern_area(code)
    return IterativeRetrievalReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: IterativeRetrievalReview) -> str:
    lines = ["# Iterative Retrieval Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
