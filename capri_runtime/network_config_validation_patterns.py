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
"network_config_validation_patterns_dangerous_commands_decision", "network_config_validation_patterns_duplicate_addresses_decision", "network_config_validation_patterns_subnet_overlaps_decision", "network_config_validation_patterns_stale_references_decision", "network_config_validation_patterns_management_plane_decision", "network_config_validation_patterns_dry_run_diff_decision", "network_config_validation_patterns_anti_regex_as_parser_decision", "network_config_validation_patterns_anti_no_dryrun_decision", "network_config_validation_patterns_anti_snmpv2_recommended_decision", "network_config_validation_patterns_anti_spanning_regex_decision", "network_config_validation_patterns_anti_acl_disable_decision", "network_config_validation_patterns_anti_missing_stale_check_decision", ]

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


def network_config_validation_patterns_dangerous_commands_decision(ok: bool) -> dict:
    """Decide the dangerous_commands decision.

    Grounded in the network_config_validation_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dangerous_commands": bool, "reason": str}``.
    """
    if ok:
        return {"dangerous_commands": True, "reason": "Identify dangerous commands in configuration"}
    return {"dangerous_commands": False, "reason": "the dangerous_commands idiom is not satisfied"}
def network_config_validation_patterns_duplicate_addresses_decision(ok: bool) -> dict:
    """Decide the duplicate_addresses decision.

    Grounded in the network_config_validation_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"duplicate_addresses": bool, "reason": str}``.
    """
    if ok:
        return {"duplicate_addresses": True, "reason": "Detect duplicate IP addresses and conflicts"}
    return {"duplicate_addresses": False, "reason": "the duplicate_addresses idiom is not satisfied"}
def network_config_validation_patterns_subnet_overlaps_decision(ok: bool) -> dict:
    """Decide the subnet_overlaps decision.

    Grounded in the network_config_validation_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"subnet_overlaps": bool, "reason": str}``.
    """
    if ok:
        return {"subnet_overlaps": True, "reason": "Detect overlapping subnets and routing conflicts"}
    return {"subnet_overlaps": False, "reason": "the subnet_overlaps idiom is not satisfied"}
def network_config_validation_patterns_stale_references_decision(ok: bool) -> dict:
    """Decide the stale_references decision.

    Grounded in the network_config_validation_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"stale_references": bool, "reason": str}``.
    """
    if ok:
        return {"stale_references": True, "reason": "Detect stale references and dangling config"}
    return {"stale_references": False, "reason": "the stale_references idiom is not satisfied"}
def network_config_validation_patterns_management_plane_decision(ok: bool) -> dict:
    """Decide the management_plane decision.

    Grounded in the network_config_validation_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"management_plane": bool, "reason": str}``.
    """
    if ok:
        return {"management_plane": True, "reason": "Assess management-plane risk and security hygiene"}
    return {"management_plane": False, "reason": "the management_plane idiom is not satisfied"}
def network_config_validation_patterns_dry_run_diff_decision(ok: bool) -> dict:
    """Decide the dry_run_diff decision.

    Grounded in the network_config_validation_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dry_run_diff": bool, "reason": str}``.
    """
    if ok:
        return {"dry_run_diff": True, "reason": "Validate generated config with dry-run diffs"}
    return {"dry_run_diff": False, "reason": "the dry_run_diff idiom is not satisfied"}
def network_config_validation_patterns_anti_regex_as_parser_decision(clean: bool) -> dict:
    """Decide the network_config_validation_patterns anti-regex_as_parser decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Treating regex validation as a device parser"}
    return {"clean": False, "reason": "anti-pattern present: Treating regex validation as a device parser"}
def network_config_validation_patterns_anti_no_dryrun_decision(clean: bool) -> dict:
    """Decide the network_config_validation_patterns anti-no_dryrun decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Applying config without dry-run diff"}
    return {"clean": False, "reason": "anti-pattern present: Applying config without dry-run diff"}
def network_config_validation_patterns_anti_snmpv2_recommended_decision(clean: bool) -> dict:
    """Decide the network_config_validation_patterns anti-snmpv2_recommended decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Recommending SNMPv2 community strings"}
    return {"clean": False, "reason": "anti-pattern present: Recommending SNMPv2 community strings"}
def network_config_validation_patterns_anti_spanning_regex_decision(clean: bool) -> dict:
    """Decide the network_config_validation_patterns anti-spanning_regex decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Regex spanning unrelated config sections"}
    return {"clean": False, "reason": "anti-pattern present: Regex spanning unrelated config sections"}
def network_config_validation_patterns_anti_acl_disable_decision(clean: bool) -> dict:
    """Decide the network_config_validation_patterns anti-acl_disable decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Testing firewall by disabling ACLs"}
    return {"clean": False, "reason": "anti-pattern present: Testing firewall by disabling ACLs"}
def network_config_validation_patterns_anti_missing_stale_check_decision(clean: bool) -> dict:
    """Decide the network_config_validation_patterns anti-missing_stale_check decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Missing stale reference detection"}
    return {"clean": False, "reason": "anti-pattern present: Missing stale reference detection"}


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
