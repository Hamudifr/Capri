"""Network Config Validation patterns core (S711).

Deterministic, stdlib-only model of ECC's `network-config-validation` skill: Pre-deployment checks for router and switch configuration covering dangerous commands, duplicate addresses, subnet overlaps, stale references, and management-plane risk The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (regex_as_parser, no_dryrun, snmpv2_recommended, spanning_regex, acl_disable, missing_stale_check);
* ``NetworkConfigValidationReview`` / ``review_network_config_validation_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_DANGEROUS", "AREA_ADDRESSES", "AREA_SUBNETS", "AREA_STALE", "AREA_MGMT", "AREA_DRYRUN",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "NetworkConfigValidationReview", "review_network_config_validation_code", "format_review",
]

AREA_DANGEROUS = "dangerous_commands"
AREA_ADDRESSES = "duplicate_addresses"
AREA_SUBNETS = "subnet_overlaps"
AREA_STALE = "stale_references"
AREA_MGMT = "management_plane"
AREA_DRYRUN = "dry_run_diff"

PATTERN_AREAS: Dict[str, str] = {
    AREA_DANGEROUS: 'Dangerous commands: identifying dangerous commands and risky configuration',
    AREA_ADDRESSES: 'Duplicate addresses: detecting duplicate IP addresses and conflicts',
    AREA_SUBNETS: 'Subnet overlaps: detecting overlapping subnets and routing conflicts',
    AREA_STALE: 'Stale references: detecting stale references and dangling config',
    AREA_MGMT: 'Management plane: management-plane risk and security hygiene',
    AREA_DRYRUN: 'Dry-run diff: validating generated config with dry-run diffs',
}

IDIOMS: Dict[str, str] = {
    AREA_DANGEROUS: 'Identify dangerous commands in configuration',
    AREA_ADDRESSES: 'Detect duplicate IP addresses and conflicts',
    AREA_SUBNETS: 'Detect overlapping subnets and routing conflicts',
    AREA_STALE: 'Detect stale references and dangling config',
    AREA_MGMT: 'Assess management-plane risk and security hygiene',
    AREA_DRYRUN: 'Validate generated config with dry-run diffs',
}

ANTI_PATTERNS: Dict[str, str] = {
    'regex_as_parser': 'Treating regex validation as a device parser',
    'no_dryrun': 'Applying config without dry-run diff',
    'snmpv2_recommended': 'Recommending SNMPv2 community strings',
    'spanning_regex': 'Regex spanning unrelated config sections',
    'acl_disable': 'Testing firewall by disabling ACLs',
    'missing_stale_check': 'Missing stale reference detection',
}

def _check_regex_as_parser(code: str) -> bool:
    if not re.search(r"regex\ validation\ treated\ as\ a\ device\ parser\ for\ configuration", code, re.IGNORECASE):
        return False
    return not re.search(r"\bregex\ validation\ used\ as\ a\ check,\ not\ a\ device\ parser\b", code, re.IGNORECASE)

def _check_no_dryrun(code: str) -> bool:
    if not re.search(r"generated\ config\ applied\ without\ a\ dry-run\ diff", code, re.IGNORECASE):
        return False
    return not re.search(r"\bgenerated\ config\ validated\ with\ a\ dry-run\ diff\b", code, re.IGNORECASE)

def _check_snmpv2_recommended(code: str) -> bool:
    if not re.search(r"snmpv2 community strings recommended as monitoring requirement", code, re.IGNORECASE):
        return False
    return not re.search(r"snmpv3 or secure monitoring used instead of snmpv2 community strings", code, re.IGNORECASE)

def _check_spanning_regex(code: str) -> bool:
    if not re.search(r"regex\ checking\ vty\ blocks\ that\ spans\ unrelated\ config\ sections", code, re.IGNORECASE):
        return False
    return not re.search(r"\bregex\ scoped\ to\ specific\ config\ sections\b", code, re.IGNORECASE)

def _check_acl_disable(code: str) -> bool:
    if not re.search(r"firewall\ behavior\ tested\ by\ disabling\ acls\ instead\ of\ reading\ counters", code, re.IGNORECASE):
        return False
    return not re.search(r"\bfirewall\ behavior\ verified\ by\ reading\ counters\ and\ logs\b", code, re.IGNORECASE)

def _check_missing_stale_check(code: str) -> bool:
    if not re.search(r"stale\ references\ and\ dangling\ config\ not\ detected", code, re.IGNORECASE):
        return False
    return not re.search(r"\bstale\ references\ and\ dangling\ config\ detected\ before\ deployment\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'regex_as_parser': _check_regex_as_parser,
    'no_dryrun': _check_no_dryrun,
    'snmpv2_recommended': _check_snmpv2_recommended,
    'spanning_regex': _check_spanning_regex,
    'acl_disable': _check_acl_disable,
    'missing_stale_check': _check_missing_stale_check
}

_CLASSIFY_SIGNALS = {
    AREA_DANGEROUS: ['dangerous commands', 'risky configuration', 'dangerous config'],
    AREA_ADDRESSES: ['duplicate addresses', 'duplicate ip', 'ip conflicts'],
    AREA_SUBNETS: ['subnet overlaps', 'overlapping subnets', 'routing conflicts'],
    AREA_STALE: ['stale references', 'dangling config', 'stale config'],
    AREA_MGMT: ['management plane', 'management-plane risk', 'security hygiene'],
    AREA_DRYRUN: ['dry-run diff', 'dry run', 'validated config', 'config diff'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_DANGEROUS, AREA_ADDRESSES, AREA_SUBNETS, AREA_STALE, AREA_MGMT, AREA_DRYRUN):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_DANGEROUS


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_DANGEROUS])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class NetworkConfigValidationReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_network_config_validation_code(code: str) -> NetworkConfigValidationReview:
    area = classify_pattern_area(code)
    return NetworkConfigValidationReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: NetworkConfigValidationReview) -> str:
    lines = ["# Network Config Validation Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
