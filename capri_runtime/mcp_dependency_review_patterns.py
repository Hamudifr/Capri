"""MCP Dependency Review patterns core (S704).

Deterministic, stdlib-only model of ECC's `mcp-dependency-review` skill: Statically reviewing MCP configuration for mutable package references before approval or CI without executing discovered MCP servers The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (overclaim_vulnerability, pin_latest, execute_servers, no_uncertainty_record, scope_confusion, missing_ci);
* ``MCPDependencyReviewReview`` / ``review_mcp_dependency_review_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_REVIEW", "AREA_MUTABLE", "AREA_IMPACT", "AREA_PINNING", "AREA_SCOPE", "AREA_CI",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "MCPDependencyReviewReview", "review_mcp_dependency_review_code", "format_review",
]

AREA_REVIEW = "static_review"
AREA_MUTABLE = "mutable_references"
AREA_IMPACT = "impact_assessment"
AREA_PINNING = "version_pinning"
AREA_SCOPE = "config_scope"
AREA_CI = "ci_integration"

PATTERN_AREAS: Dict[str, str] = {
    AREA_REVIEW: 'Static review: reviewing MCP config without execution',
    AREA_MUTABLE: 'Mutable references: identifying mutable package references like @latest',
    AREA_IMPACT: 'Impact assessment: establishing actual security impact separately',
    AREA_PINNING: 'Version pinning: pinning reviewed versions and recording uncertainty',
    AREA_SCOPE: 'Config scope: reviewing repo-scoped MCP config for multiple tools',
    AREA_CI: 'CI integration: integrating MCP review into CI before approval',
}

IDIOMS: Dict[str, str] = {
    AREA_REVIEW: 'Review MCP config statically without execution',
    AREA_MUTABLE: 'Identify mutable package references like @latest',
    AREA_IMPACT: 'Establish actual security impact separately from mutability',
    AREA_PINNING: 'Pin reviewed versions and record uncertainty',
    AREA_SCOPE: 'Review repo-scoped MCP config for multiple tools',
    AREA_CI: 'Integrate MCP review into CI before approval',
}

ANTI_PATTERNS: Dict[str, str] = {
    'overclaim_vulnerability': 'Calling every mutable reference a vulnerability',
    'pin_latest': 'Pinning whatever is latest today',
    'execute_servers': 'Executing discovered MCP servers during review',
    'no_uncertainty_record': 'Not recording uncertainty when evidence unavailable',
    'scope_confusion': 'Confusing repo-scoped config with global config',
    'missing_ci': 'MCP review not integrated into CI',
}

def _check_overclaim_vulnerability(code: str) -> bool:
    if not re.search(r"every\ mutable\ reference\ called\ a\ vulnerability\ without\ impact\ assessment", code, re.IGNORECASE):
        return False
    return not re.search(r"\bsecurity\ impact\ assessed\ separately\ from\ mutable\ references\b", code, re.IGNORECASE)

def _check_pin_latest(code: str) -> bool:
    if not re.search(r"mutable\ selector\ replaced\ with\ current\ registry\ version\ and\ called\ fixed", code, re.IGNORECASE):
        return False
    return not re.search(r"\bversion\ pinned\ to\ a\ team-reviewed\ version\ with\ evidence\b", code, re.IGNORECASE)

def _check_execute_servers(code: str) -> bool:
    if not re.search(r"discovered\ mcp\ servers\ executed\ during\ static\ review", code, re.IGNORECASE):
        return False
    return not re.search(r"\bmcp\ servers\ reviewed\ statically\ without\ execution\b", code, re.IGNORECASE)

def _check_no_uncertainty_record(code: str) -> bool:
    if not re.search(r"uncertainty\ not\ recorded\ when\ reviewed\ version\ evidence\ unavailable", code, re.IGNORECASE):
        return False
    return not re.search(r"\buncertainty\ recorded\ when\ reviewed\ version\ evidence\ unavailable\b", code, re.IGNORECASE)

def _check_scope_confusion(code: str) -> bool:
    if not re.search(r"repo-scoped\ mcp\ config\ confused\ with\ global\ configuration", code, re.IGNORECASE):
        return False
    return not re.search(r"\brepo-scoped\ mcp\ config\ reviewed\ in\ its\ own\ scope\b", code, re.IGNORECASE)

def _check_missing_ci(code: str) -> bool:
    if not re.search(r"mcp\ dependency\ review\ not\ integrated\ into\ ci\ pipelines", code, re.IGNORECASE):
        return False
    return not re.search(r"\bmcp\ dependency\ review\ integrated\ into\ ci\ before\ approval\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'overclaim_vulnerability': _check_overclaim_vulnerability,
    'pin_latest': _check_pin_latest,
    'execute_servers': _check_execute_servers,
    'no_uncertainty_record': _check_no_uncertainty_record,
    'scope_confusion': _check_scope_confusion,
    'missing_ci': _check_missing_ci
}

_CLASSIFY_SIGNALS = {
    AREA_REVIEW: ['static review', 'reviewing mcp config', 'without execution', 'statically'],
    AREA_MUTABLE: ['mutable references', 'mutable package references', '@latest'],
    AREA_IMPACT: ['impact assessment', 'security impact', 'impact separately'],
    AREA_PINNING: ['version pinning', 'pinned versions', 'record uncertainty'],
    AREA_SCOPE: ['config scope', 'repo-scoped', 'mcp config', 'config for multiple tools'],
    AREA_CI: ['ci integration', 'ci pipelines', 'before approval', 'ci before'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_REVIEW, AREA_MUTABLE, AREA_IMPACT, AREA_PINNING, AREA_SCOPE, AREA_CI):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_REVIEW


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_REVIEW])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class MCPDependencyReviewReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_mcp_dependency_review_code(code: str) -> MCPDependencyReviewReview:
    area = classify_pattern_area(code)
    return MCPDependencyReviewReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: MCPDependencyReviewReview) -> str:
    lines = ["# MCP Dependency Review Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
