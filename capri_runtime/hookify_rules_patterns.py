"""Hookify Rules patterns core (S690).

Deterministic, stdlib-only model of ECC's `hookify-rules` skill: Creating and configuring hookify rules as markdown files with YAML frontmatter that match events by regex and show warn or block messages The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (no_frontmatter, match_too_broad, block_without_message, warn_when_block, exempt_sensitive, no_event_type);
* ``HookifyRulesReview`` / ``review_hookify_rules_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_CREATION", "AREA_FRONTMATTER", "AREA_MATCHING", "AREA_WARN_BLOCK", "AREA_GUARDRAILS", "AREA_CONFIG",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "HookifyRulesReview", "review_hookify_rules_code", "format_review",
]

AREA_CREATION = "rule_creation"
AREA_FRONTMATTER = "yaml_frontmatter"
AREA_MATCHING = "event_matching"
AREA_WARN_BLOCK = "warn_vs_block"
AREA_GUARDRAILS = "pattern_guardrails"
AREA_CONFIG = "config_management"

PATTERN_AREAS: Dict[str, str] = {
    AREA_CREATION: 'Rule creation: write markdown rules with YAML frontmatter',
    AREA_FRONTMATTER: 'YAML frontmatter: define event type, match patterns, and message in frontmatter',
    AREA_MATCHING: 'Event matching: regex patterns for bash, file, prompt, and stop events',
    AREA_WARN_BLOCK: 'Warn vs block: choose warn for advisory, block for enforcement',
    AREA_GUARDRAILS: 'Pattern guardrails: block dangerous commands, env edits, and debug code',
    AREA_CONFIG: 'Config management: install hookify, configure exemptions, and manage rules',
}

IDIOMS: Dict[str, str] = {
    AREA_CREATION: 'Write hookify rules as markdown files',
    AREA_FRONTMATTER: 'Define event type and match patterns in YAML frontmatter',
    AREA_MATCHING: 'Use regex patterns to match bash, file, prompt, and stop events',
    AREA_WARN_BLOCK: 'Use warn for advisory and block for enforcement',
    AREA_GUARDRAILS: 'Add guardrails for dangerous commands and sensitive edits',
    AREA_CONFIG: 'Install hookify and manage rule configuration',
}

ANTI_PATTERNS: Dict[str, str] = {
    'no_frontmatter': 'Hookify rules without YAML frontmatter',
    'match_too_broad': 'Regex patterns that match too broadly',
    'block_without_message': 'Block without a clear message',
    'warn_when_block': 'Warn when blocking is needed',
    'exempt_sensitive': 'Exempt sensitive paths from rules',
    'no_event_type': 'Rules without explicit event type',
}

def _check_no_frontmatter(code: str) -> bool:
    if not re.search(r"hookify\ rules\ written\ without\ yaml\ frontmatter", code, re.IGNORECASE):
        return False
    return not re.search(r"\bhookify\ rules\ written\ with\ yaml\ frontmatter\b", code, re.IGNORECASE)

def _check_match_too_broad(code: str) -> bool:
    if not re.search(r"regex\ patterns\ matching\ too\ broadly\ and\ catching\ unintended\ events", code, re.IGNORECASE):
        return False
    return not re.search(r"\bregex\ patterns\ scoped\ to\ specific\ event\ patterns\b", code, re.IGNORECASE)

def _check_block_without_message(code: str) -> bool:
    if not re.search(r"block\ actions\ without\ a\ clear\ explanatory\ message", code, re.IGNORECASE):
        return False
    return not re.search(r"\bblock\ actions\ paired\ with\ clear\ explanatory\ messages\b", code, re.IGNORECASE)

def _check_warn_when_block(code: str) -> bool:
    if not re.search(r"warn\ used\ when\ blocking\ is\ the\ appropriate\ action", code, re.IGNORECASE):
        return False
    return not re.search(r"\bblock\ used\ for\ enforcement,\ warn\ for\ advisory\b", code, re.IGNORECASE)

def _check_exempt_sensitive(code: str) -> bool:
    if not re.search(r"sensitive\ paths\ exempted\ from\ hookify\ rules", code, re.IGNORECASE):
        return False
    return not re.search(r"\bsensitive\ paths\ covered\ by\ hookify\ guardrails\b", code, re.IGNORECASE)

def _check_no_event_type(code: str) -> bool:
    if not re.search(r"hookify\ rules\ without\ an\ explicit\ event\ type", code, re.IGNORECASE):
        return False
    return not re.search(r"\bhookify\ rules\ with\ explicit\ event\ types\ defined\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'no_frontmatter': _check_no_frontmatter,
    'match_too_broad': _check_match_too_broad,
    'block_without_message': _check_block_without_message,
    'warn_when_block': _check_warn_when_block,
    'exempt_sensitive': _check_exempt_sensitive,
    'no_event_type': _check_no_event_type
}

_CLASSIFY_SIGNALS = {
    AREA_CREATION: ['rule creation', 'write markdown rules', 'hookify rules', 'markdown rules'],
    AREA_FRONTMATTER: ['yaml frontmatter', 'frontmatter', 'event type', 'match patterns'],
    AREA_MATCHING: ['event matching', 'regex patterns', 'bash file prompt stop', 'match events'],
    AREA_WARN_BLOCK: ['warn vs block', 'warn advisory', 'block enforcement', 'warn block'],
    AREA_GUARDRAILS: ['pattern guardrails', 'dangerous commands', 'env edits', 'debug code'],
    AREA_CONFIG: ['config management', 'install hookify', 'configure exemptions', 'manage rules'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_CREATION, AREA_FRONTMATTER, AREA_MATCHING, AREA_WARN_BLOCK, AREA_GUARDRAILS, AREA_CONFIG):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_CREATION


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_CREATION])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class HookifyRulesReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_hookify_rules_code(code: str) -> HookifyRulesReview:
    area = classify_pattern_area(code)
    return HookifyRulesReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: HookifyRulesReview) -> str:
    lines = ["# Hookify Rules Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
