"""Cisco IOS Patterns patterns core (S663).

Deterministic, stdlib-only model of ECC's `cisco-ios-patterns` skill: safe IOS configuration workflow covering change windows, ACLs, VLANs, routing, interface hygiene, and verification with read-only show commands The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (unsaved_before_check, subnet_as_wildcard, wrong_acl_direction, troubleshoot_by_disabling, full_config_leak, generated_config_blind);
* ``CiscoIOSPatternsReview`` / ``review_cisco_ios_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_SHOW", "AREA_DIFF", "AREA_MASKS", "AREA_ACL", "AREA_HYGIENE", "AREA_WINDOW",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "CiscoIOSPatternsReview", "review_cisco_ios_code", "format_review",
]

AREA_SHOW = "read_only_show"
AREA_DIFF = "candidate_diff"
AREA_MASKS = "wildcard_masks"
AREA_ACL = "acl_placement"
AREA_HYGIENE = "interface_hygiene"
AREA_WINDOW = "change_window"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SHOW: 'Read-only show: capture current state with read-only show commands',
    AREA_DIFF: 'Candidate diff: review the exact candidate config before applying',
    AREA_MASKS: 'Wildcard masks: use wildcard masks in ACL and routing statements',
    AREA_ACL: 'ACL placement: check ACL direction and interface placement',
    AREA_HYGIENE: 'Interface hygiene: clear descriptions, switchport mode, native VLAN',
    AREA_WINDOW: 'Change window: run before/after verification in the change window',
}

IDIOMS: Dict[str, str] = {
    AREA_SHOW: 'Capture state with read-only show commands first',
    AREA_DIFF: 'Review the device-specific candidate diff before applying',
    AREA_MASKS: 'Use wildcard masks where IOS expects them',
    AREA_ACL: 'Confirm ACL direction before applying',
    AREA_HYGIENE: 'Document interfaces with clear descriptions and modes',
    AREA_WINDOW: 'Verify with before/after checks in the change window',
}

ANTI_PATTERNS: Dict[str, str] = {
    'unsaved_before_check': 'Save configuration before post-change checks pass',
    'subnet_as_wildcard': 'Use a subnet mask where IOS expects a wildcard mask',
    'wrong_acl_direction': 'Apply an ACL to the wrong interface direction',
    'troubleshoot_by_disabling': 'Troubleshoot by disabling ACLs, route policies, or authentication',
    'full_config_leak': 'Paste full configs into public tools without sanitizing',
    'generated_config_blind': 'Apply a generated config without a device-specific diff',
}

def _check_unsaved_before_check(code: str) -> bool:
    if not re.search(r"configuration\ saved\ before\ post\-change\ checks\ pass", code, re.IGNORECASE):
        return False
    return not re.search(r"\bconfiguration\ saved\ only\ after\ validation\ checks\ pass\b", code, re.IGNORECASE)

def _check_subnet_as_wildcard(code: str) -> bool:
    if not re.search(r"a\ subnet\ mask\ used\ where\ ios\ expects\ a\ wildcard\ mask", code, re.IGNORECASE):
        return False
    return not re.search(r"\bwildcard\ masks\ used\ in\ acl\ and\ routing\ statements\b", code, re.IGNORECASE)

def _check_wrong_acl_direction(code: str) -> bool:
    if not re.search(r"an\ acl\ applied\ to\ the\ wrong\ interface\ direction", code, re.IGNORECASE):
        return False
    return not re.search(r"\bacl\ direction\ confirmed\ before\ application\b", code, re.IGNORECASE)

def _check_troubleshoot_by_disabling(code: str) -> bool:
    if not re.search(r"troubleshooting\ done\ by\ disabling\ acls\ or\ authentication", code, re.IGNORECASE):
        return False
    return not re.search(r"\btroubleshooting\ done\ with\ read\-only\ show\ commands\b", code, re.IGNORECASE)

def _check_full_config_leak(code: str) -> bool:
    if not re.search(r"full\ configs\ pasted\ into\ public\ tools\ without\ sanitizing", code, re.IGNORECASE):
        return False
    return not re.search(r"\bconfigs\ sanitized\ before\ any\ public\ sharing\b", code, re.IGNORECASE)

def _check_generated_config_blind(code: str) -> bool:
    if not re.search(r"a\ generated\ config\ applied\ without\ a\ device\-specific\ diff", code, re.IGNORECASE):
        return False
    return not re.search(r"\bdevice\-specific\ diff\ reviewed\ before\ applying\ config\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'unsaved_before_check': _check_unsaved_before_check,
    'subnet_as_wildcard': _check_subnet_as_wildcard,
    'wrong_acl_direction': _check_wrong_acl_direction,
    'troubleshoot_by_disabling': _check_troubleshoot_by_disabling,
    'full_config_leak': _check_full_config_leak,
    'generated_config_blind': _check_generated_config_blind
}

_CLASSIFY_SIGNALS = {
    AREA_SHOW: ['read-only show', 'show commands'],
    AREA_DIFF: ['candidate config', 'review the exact'],
    AREA_MASKS: ['wildcard masks', 'in acl and routing'],
    AREA_ACL: ['acl direction', 'confirm acl'],
    AREA_HYGIENE: ['clear descriptions', 'interfaces with clear'],
    AREA_WINDOW: ['before and after checks', 'change window'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_SHOW, AREA_DIFF, AREA_MASKS, AREA_ACL, AREA_HYGIENE, AREA_WINDOW):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_SHOW


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SHOW])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class CiscoIOSPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_cisco_ios_code(code: str) -> CiscoIOSPatternsReview:
    area = classify_pattern_area(code)
    return CiscoIOSPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: CiscoIOSPatternsReview) -> str:
    lines = ["# Cisco IOS Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
