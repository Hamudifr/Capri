"""Config Health patterns core (S667).

Deterministic, stdlib-only model of ECC's `config-health` skill: checking Claude Code configuration health across hook wiring, rule references, guard staleness, and path resolution The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (blind_spot_hidden, pretool_default, unclosed_quote_ignored, placeholder_silent, settings_unreadable, block_on_monitor);
* ``ConfigHealthReview`` / ``review_config_health_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_HOOKS", "AREA_RULES", "AREA_STALENESS", "AREA_PATHS", "AREA_AUDIT", "AREA_DRIFT",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ConfigHealthReview", "review_config_health_code", "format_review",
]

AREA_HOOKS = "hook_wiring"
AREA_RULES = "rule_references"
AREA_STALENESS = "guard_staleness"
AREA_PATHS = "path_resolution"
AREA_AUDIT = "audit_output"
AREA_DRIFT = "drift_warning"

PATTERN_AREAS: Dict[str, str] = {
    AREA_HOOKS: 'Hook wiring: audit hook references against the files on disk',
    AREA_RULES: 'Rule references: check that referenced rule files exist',
    AREA_STALENESS: 'Guard staleness: detect stale guards from the rule health log',
    AREA_PATHS: 'Path resolution: resolve hook paths across the audited roots',
    AREA_AUDIT: 'Audit output: report unaudited paths in the check output',
    AREA_DRIFT: 'Drift warning: warn on config drift without blocking',
}

IDIOMS: Dict[str, str] = {
    AREA_HOOKS: 'Audit hook wiring against the files on disk',
    AREA_RULES: 'Check that every referenced rule file exists',
    AREA_STALENESS: 'Detect guard staleness from the health log',
    AREA_PATHS: 'Resolve hook paths across all audited roots',
    AREA_AUDIT: 'Report unaudited paths in the check output',
    AREA_DRIFT: 'Warn on config drift without blocking',
}

ANTI_PATTERNS: Dict[str, str] = {
    'blind_spot_hidden': 'Hide unaudited hook paths without reporting',
    'pretool_default': 'Wire per-tool monitoring as the default instead of opt-in',
    'unclosed_quote_ignored': 'Ignore hook commands with unclosed quotes',
    'placeholder_silent': 'Skip unresolvable placeholders silently without count',
    'settings_unreadable': 'Treat a malformed settings file as healthy',
    'block_on_monitor': 'The monitor blocks instead of warning on config drift',
}

def _check_blind_spot_hidden(code: str) -> bool:
    if not re.search(r"unaudited\ hook\ paths\ hidden\ without\ reporting", code, re.IGNORECASE):
        return False
    return not re.search(r"\bunaudited\ paths\ reported\ via\ the\ check\ output\b", code, re.IGNORECASE)

def _check_pretool_default(code: str) -> bool:
    if not re.search(r"per\-tool\ monitoring\ wired\ as\ the\ default\ instead\ of\ opt\-in", code, re.IGNORECASE):
        return False
    return not re.search(r"\bstartup\ monitoring\ kept\ as\ the\ default\ wiring\b", code, re.IGNORECASE)

def _check_unclosed_quote_ignored(code: str) -> bool:
    if not re.search(r"hook\ commands\ with\ unclosed\ quotes\ ignored", code, re.IGNORECASE):
        return False
    return not re.search(r"\bunclosed\ quote\ commands\ reported\ as\ findings\b", code, re.IGNORECASE)

def _check_placeholder_silent(code: str) -> bool:
    if not re.search(r"unresolvable\ placeholders\ silently\ skipped\ without\ count", code, re.IGNORECASE):
        return False
    return not re.search(r"\bskipped\ placeholders\ counted\ and\ reported\b", code, re.IGNORECASE)

def _check_settings_unreadable(code: str) -> bool:
    if not re.search(r"a\ malformed\ settings\ file\ treated\ as\ healthy", code, re.IGNORECASE):
        return False
    return not re.search(r"\bunreadable\ settings\ files\ flagged\ as\ a\ warning\b", code, re.IGNORECASE)

def _check_block_on_monitor(code: str) -> bool:
    if not re.search(r"the\ monitor\ blocking\ instead\ of\ warning\ on\ config\ drift", code, re.IGNORECASE):
        return False
    return not re.search(r"\bthe\ monitor\ warns\ on\ config\ drift\ without\ blocking\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'blind_spot_hidden': _check_blind_spot_hidden,
    'pretool_default': _check_pretool_default,
    'unclosed_quote_ignored': _check_unclosed_quote_ignored,
    'placeholder_silent': _check_placeholder_silent,
    'settings_unreadable': _check_settings_unreadable,
    'block_on_monitor': _check_block_on_monitor
}

_CLASSIFY_SIGNALS = {
    AREA_HOOKS: ['hook references', 'against files on disk'],
    AREA_RULES: ['referenced rule file', 'rule file exists'],
    AREA_STALENESS: ['health log', 'stale guards'],
    AREA_PATHS: ['hook paths across', 'audited roots'],
    AREA_AUDIT: ['unaudited paths', 'check output'],
    AREA_DRIFT: ['config drift', 'without blocking'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_HOOKS, AREA_RULES, AREA_STALENESS, AREA_PATHS, AREA_AUDIT, AREA_DRIFT):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_HOOKS


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_HOOKS])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class ConfigHealthReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_config_health_code(code: str) -> ConfigHealthReview:
    area = classify_pattern_area(code)
    return ConfigHealthReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: ConfigHealthReview) -> str:
    lines = ["# Config Health Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
