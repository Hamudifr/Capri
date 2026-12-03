"""Security Scan patterns core (S738).

Deterministic, stdlib-only model of ECC's `security-scan` skill: AgentShield security audit of the Claude config surface scanning CLAUDE.md, settings, MCP, hooks, and agents for secrets and permission risks The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (secret_hardcoded, wildcard_allow, hook_injection, agent_overreach, silent_suppression, no_autofix_audit);
* ``SecurityScanReview`` / ``review_security_scan_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_SCOPE", "AREA_SECRETS", "AREA_PERMISSIONS", "AREA_HOOKS", "AREA_AGENTS", "AREA_REPORT",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "SecurityScanReview", "review_security_scan_code", "format_review",
]

AREA_SCOPE = "scan_scope"
AREA_SECRETS = "secret_exposure"
AREA_PERMISSIONS = "permission_risks"
AREA_HOOKS = "hook_injection"
AREA_AGENTS = "agent_surface"
AREA_REPORT = "report_formats"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SCOPE: 'Scan scope: the config files audited including CLAUDE.md, settings, MCP, hooks, and agents',
    AREA_SECRETS: 'Secret exposure: hardcoded secrets, environment secrets, and leaked credentials',
    AREA_PERMISSIONS: 'Permission risks: overly permissive allow lists, missing deny lists, and bypass flags',
    AREA_HOOKS: 'Hook injection: command injection, data exfiltration, and silent error suppression in hooks',
    AREA_AGENTS: 'Agent surface: unrestricted tool access, prompt injection surface, and missing model specs',
    AREA_REPORT: 'Report formats: terminal, JSON, Markdown, and HTML output with auto-fix support',
}

IDIOMS: Dict[str, str] = {
    AREA_SCOPE: 'Audit every config surface: CLAUDE.md, settings, MCP, hooks, and agent definitions',
    AREA_SECRETS: 'Replace hardcoded secrets with environment variable references before anything else',
    AREA_PERMISSIONS: 'Tighten wildcard permissions to scoped allow lists and deny lists',
    AREA_HOOKS: 'Check hooks for command injection, exfiltration, and silent error suppression',
    AREA_AGENTS: 'Restrict agent tool access and close prompt injection surface with explicit model specs',
    AREA_REPORT: 'Emit the scan report in terminal, JSON, Markdown, or HTML depending on the consumer',
}

ANTI_PATTERNS: Dict[str, str] = {
    'secret_hardcoded': 'Hardcoded secret in config',
    'wildcard_allow': 'Wildcard permission allow list',
    'hook_injection': 'Command injection in hook',
    'agent_overreach': 'Agent with unrestricted tool access',
    'silent_suppression': 'Silent error suppression in hook',
    'no_autofix_audit': 'Scan report with no actionable output',
}

def _check_secret_hardcoded(code: str) -> bool:
    if not re.search(r"hardcoded secret written directly in a config file", code, re.IGNORECASE):
        return False
    return not re.search(r"secret referenced through an environment variable", code, re.IGNORECASE)

def _check_wildcard_allow(code: str) -> bool:
    if not re.search(r"overly permissive wildcard allow list without deny rules", code, re.IGNORECASE):
        return False
    return not re.search(r"scoped allow list paired with a deny list", code, re.IGNORECASE)

def _check_hook_injection(code: str) -> bool:
    if not re.search(r"hook command built by interpolating untrusted input", code, re.IGNORECASE):
        return False
    return not re.search(r"hook command constructed without untrusted interpolation", code, re.IGNORECASE)

def _check_agent_overreach(code: str) -> bool:
    if not re.search(r"agent definition granting unrestricted tool access", code, re.IGNORECASE):
        return False
    return not re.search(r"agent definition with scoped tool access", code, re.IGNORECASE)

def _check_silent_suppression(code: str) -> bool:
    if not re.search(r"hook silently suppressing errors without logging", code, re.IGNORECASE):
        return False
    return not re.search(r"hook reporting errors instead of suppressing them silently", code, re.IGNORECASE)

def _check_no_autofix_audit(code: str) -> bool:
    if not re.search(r"scan produces a report with no auto-fixable findings flagged", code, re.IGNORECASE):
        return False
    return not re.search(r"scan flags auto-fixable findings and suggests fixes", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'secret_hardcoded': _check_secret_hardcoded,
    'wildcard_allow': _check_wildcard_allow,
    'hook_injection': _check_hook_injection,
    'agent_overreach': _check_agent_overreach,
    'silent_suppression': _check_silent_suppression,
    'no_autofix_audit': _check_no_autofix_audit
}

_CLASSIFY_SIGNALS = {
    AREA_SCOPE: ['scan scope', 'config files audited', 'config surface'],
    AREA_SECRETS: ['secret exposure', 'hardcoded secrets', 'leaked credentials'],
    AREA_PERMISSIONS: ['permission risks', 'allow lists', 'deny lists'],
    AREA_HOOKS: ['hook injection', 'command injection', 'error suppression'],
    AREA_AGENTS: ['agent surface', 'unrestricted tool access', 'prompt injection surface'],
    AREA_REPORT: ['report formats', 'json output', 'auto-fix support'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_SCOPE, AREA_SECRETS, AREA_PERMISSIONS, AREA_HOOKS, AREA_AGENTS, AREA_REPORT):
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


@dataclass(frozen=True)
class SecurityScanReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_security_scan_code(code: str) -> SecurityScanReview:
    area = classify_pattern_area(code)
    return SecurityScanReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: SecurityScanReview) -> str:
    lines = ["# Security Scan Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
