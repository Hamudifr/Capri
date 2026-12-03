"""Agent Sort patterns core (S657).

Deterministic, stdlib-only model of ECC's `agent-sort` skill: a deterministic classification of a repo's agents, skills, hooks, and rules into daily-loaded and library buckets with a stack-verified install plan The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (guess_without_evidence, daily_library_confused, delete_library, off_stack_install, second_install_system, stale_stack_drift);
* ``AgentSortReview`` / ``review_agent_sort_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_INVENTORY", "AREA_CLASSIFY", "AREA_STACK", "AREA_PLAN", "AREA_LIBRARY", "AREA_VERIFY",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "AgentSortReview", "review_agent_sort_code", "format_review",
]

AREA_INVENTORY = "inventory"
AREA_CLASSIFY = "classification"
AREA_STACK = "stack_match"
AREA_PLAN = "install_plan"
AREA_LIBRARY = "library_router"
AREA_VERIFY = "verify_plan"

PATTERN_AREAS: Dict[str, str] = {
    AREA_INVENTORY: 'Inventory: list agents, skills, hooks, rules, and commands and their source before classifying',
    AREA_CLASSIFY: 'Classification: assign each item to daily or library using repo and lockfile evidence',
    AREA_STACK: "Stack match: verify each hook or rule is compatible with the repo's actual stack",
    AREA_PLAN: 'Install plan: build the ordered install plan from the classification',
    AREA_LIBRARY: 'Library router: the optional search-based access layer for library items',
    AREA_VERIFY: 'Verify plan: re-run the classification against the live repo stack to catch drift',
}

IDIOMS: Dict[str, str] = {
    AREA_INVENTORY: 'Enumerate every agent, skill, hook, rule, and command before bucketing',
    AREA_CLASSIFY: 'Bucket on repo and lockfile evidence, not name intuition',
    AREA_STACK: 'Keep only stack-compatible hooks and rules in the daily set',
    AREA_PLAN: 'Derive the install order from the classification, not a fixed list',
    AREA_LIBRARY: 'Let library items stay accessible through search rather than deletion',
    AREA_VERIFY: 'Re-run classification against the live repo to detect stack drift',
}

ANTI_PATTERNS: Dict[str, str] = {
    'guess_without_evidence': 'Classify by gut feel instead of repo evidence',
    'daily_library_confused': 'Merge daily and library buckets into one loading decision',
    'delete_library': 'Delete library items instead of keeping them accessible',
    'off_stack_install': 'Install hooks and rules the repo stack cannot use',
    'second_install_system': 'Introduce a second install system alongside the ecc surfaces',
    'stale_stack_drift': 'Let the install plan drift from the actual repo stack',
}

def _check_guess_without_evidence(code: str) -> bool:
    if not re.search(r"classify\ components\ by\ gut\ feel\ and\ intuition", code, re.IGNORECASE):
        return False
    return not re.search(r"\bclassification\ backed\ by\ lockfile\ and\ repo\ evidence\b", code, re.IGNORECASE)

def _check_daily_library_confused(code: str) -> bool:
    if not re.search(r"daily\ and\ library\ buckets\ are\ merged\ into\ one\ loading\ decision", code, re.IGNORECASE):
        return False
    return not re.search(r"\bdaily\ and\ library\ buckets\ kept\ strictly\ separate\b", code, re.IGNORECASE)

def _check_delete_library(code: str) -> bool:
    if not re.search(r"library\ items\ are\ deleted\ outright", code, re.IGNORECASE):
        return False
    return not re.search(r"\blibrary\ items\ kept\ reachable\ through\ search\b", code, re.IGNORECASE)

def _check_off_stack_install(code: str) -> bool:
    if not re.search(r"hooks\ and\ rules\ installed\ that\ the\ repo\ stack\ cannot\ use", code, re.IGNORECASE):
        return False
    return not re.search(r"\bonly\ stack\-matching\ hooks\ and\ rules\ installed\b", code, re.IGNORECASE)

def _check_second_install_system(code: str) -> bool:
    if not re.search(r"a\ second\ install\ system\ introduced\ alongside\ the\ existing\ one", code, re.IGNORECASE):
        return False
    return not re.search(r"\becc\-native\ surfaces\ used\ for\ the\ install\b", code, re.IGNORECASE)

def _check_stale_stack_drift(code: str) -> bool:
    if not re.search(r"the\ install\ plan\ drifts\ from\ the\ actual\ repo\ stack", code, re.IGNORECASE):
        return False
    return not re.search(r"\binstall\ plan\ verified\ against\ the\ live\ repo\ stack\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'guess_without_evidence': _check_guess_without_evidence,
    'daily_library_confused': _check_daily_library_confused,
    'delete_library': _check_delete_library,
    'off_stack_install': _check_off_stack_install,
    'second_install_system': _check_second_install_system,
    'stale_stack_drift': _check_stale_stack_drift
}

_CLASSIFY_SIGNALS = {
    AREA_INVENTORY: ['enumerate every', 'inventory of', 'before bucketing'],
    AREA_CLASSIFY: ['assign each item', 'daily or library set', 'using evidence'],
    AREA_STACK: ['compatible with the actual stack', 'stack compatibility'],
    AREA_PLAN: ['ordered install steps', 'install steps from'],
    AREA_LIBRARY: ['search router', 'reachable through'],
    AREA_VERIFY: ['re-run the plan', 'catch drift', 'against the live repo'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_INVENTORY, AREA_CLASSIFY, AREA_STACK, AREA_PLAN, AREA_LIBRARY, AREA_VERIFY):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_INVENTORY


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_INVENTORY])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class AgentSortReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_agent_sort_code(code: str) -> AgentSortReview:
    area = classify_pattern_area(code)
    return AgentSortReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: AgentSortReview) -> str:
    lines = ["# Agent Sort Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
