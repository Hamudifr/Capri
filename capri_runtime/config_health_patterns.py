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
"config_health_patterns_hook_wiring_decision", "config_health_patterns_rule_references_decision", "config_health_patterns_guard_staleness_decision", "config_health_patterns_path_resolution_decision", "config_health_patterns_audit_output_decision", "config_health_patterns_drift_warning_decision", "config_health_patterns_anti_blind_spot_hidden_decision", "config_health_patterns_anti_pretool_default_decision", "config_health_patterns_anti_unclosed_quote_ignored_decision", "config_health_patterns_anti_placeholder_silent_decision", "config_health_patterns_anti_settings_unreadable_decision", "config_health_patterns_anti_block_on_monitor_decision", ]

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


def config_health_patterns_hook_wiring_decision(ok: bool) -> dict:
    """Decide the hook_wiring decision.

    Grounded in the config_health_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"hook_wiring": bool, "reason": str}``.
    """
    if ok:
        return {"hook_wiring": True, "reason": "Audit hook wiring against the files on disk"}
    return {"hook_wiring": False, "reason": "the hook_wiring idiom is not satisfied"}
def config_health_patterns_rule_references_decision(ok: bool) -> dict:
    """Decide the rule_references decision.

    Grounded in the config_health_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"rule_references": bool, "reason": str}``.
    """
    if ok:
        return {"rule_references": True, "reason": "Check that every referenced rule file exists"}
    return {"rule_references": False, "reason": "the rule_references idiom is not satisfied"}
def config_health_patterns_guard_staleness_decision(ok: bool) -> dict:
    """Decide the guard_staleness decision.

    Grounded in the config_health_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"guard_staleness": bool, "reason": str}``.
    """
    if ok:
        return {"guard_staleness": True, "reason": "Detect guard staleness from the health log"}
    return {"guard_staleness": False, "reason": "the guard_staleness idiom is not satisfied"}
def config_health_patterns_path_resolution_decision(ok: bool) -> dict:
    """Decide the path_resolution decision.

    Grounded in the config_health_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"path_resolution": bool, "reason": str}``.
    """
    if ok:
        return {"path_resolution": True, "reason": "Resolve hook paths across all audited roots"}
    return {"path_resolution": False, "reason": "the path_resolution idiom is not satisfied"}
def config_health_patterns_audit_output_decision(ok: bool) -> dict:
    """Decide the audit_output decision.

    Grounded in the config_health_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"audit_output": bool, "reason": str}``.
    """
    if ok:
        return {"audit_output": True, "reason": "Report unaudited paths in the check output"}
    return {"audit_output": False, "reason": "the audit_output idiom is not satisfied"}
def config_health_patterns_drift_warning_decision(ok: bool) -> dict:
    """Decide the drift_warning decision.

    Grounded in the config_health_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"drift_warning": bool, "reason": str}``.
    """
    if ok:
        return {"drift_warning": True, "reason": "Warn on config drift without blocking"}
    return {"drift_warning": False, "reason": "the drift_warning idiom is not satisfied"}
def config_health_patterns_anti_blind_spot_hidden_decision(clean: bool) -> dict:
    """Decide the config_health_patterns anti-blind_spot_hidden decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Hide unaudited hook paths without reporting"}
    return {"clean": False, "reason": "anti-pattern present: Hide unaudited hook paths without reporting"}
def config_health_patterns_anti_pretool_default_decision(clean: bool) -> dict:
    """Decide the config_health_patterns anti-pretool_default decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Wire per-tool monitoring as the default instead of opt-in"}
    return {"clean": False, "reason": "anti-pattern present: Wire per-tool monitoring as the default instead of opt-in"}
def config_health_patterns_anti_unclosed_quote_ignored_decision(clean: bool) -> dict:
    """Decide the config_health_patterns anti-unclosed_quote_ignored decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Ignore hook commands with unclosed quotes"}
    return {"clean": False, "reason": "anti-pattern present: Ignore hook commands with unclosed quotes"}
def config_health_patterns_anti_placeholder_silent_decision(clean: bool) -> dict:
    """Decide the config_health_patterns anti-placeholder_silent decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Skip unresolvable placeholders silently without count"}
    return {"clean": False, "reason": "anti-pattern present: Skip unresolvable placeholders silently without count"}
def config_health_patterns_anti_settings_unreadable_decision(clean: bool) -> dict:
    """Decide the config_health_patterns anti-settings_unreadable decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Treat a malformed settings file as healthy"}
    return {"clean": False, "reason": "anti-pattern present: Treat a malformed settings file as healthy"}
def config_health_patterns_anti_block_on_monitor_decision(clean: bool) -> dict:
    """Decide the config_health_patterns anti-block_on_monitor decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The monitor blocks instead of warning on config drift"}
    return {"clean": False, "reason": "anti-pattern present: The monitor blocks instead of warning on config drift"}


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
