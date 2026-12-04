"""Network BGP Diagnostics patterns core (S710).

Deterministic, stdlib-only model of ECC's `network-bgp-diagnostics` skill: Diagnostics-only BGP troubleshooting for neighbor state, route exchange, prefix policy, AS path inspection, and safe evidence collection The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (active_assumed_down, ignoring_vrf, broad_aspath, hard_reset, missing_routes_proof, disruptive_evidence);
* ``NetworkBGPDiagnosticsReview`` / ``review_network_bgp_diagnostics_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_NEIGHBOR", "AREA_ROUTES", "AREA_PREFIX", "AREA_ASPATH", "AREA_EVIDENCE", "AREA_RESET",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "NetworkBGPDiagnosticsReview", "review_network_bgp_diagnostics_code", "format_review",
"network_bgp_diagnostics_patterns_neighbor_state_decision", "network_bgp_diagnostics_patterns_route_exchange_decision", "network_bgp_diagnostics_patterns_prefix_policy_decision", "network_bgp_diagnostics_patterns_as_path_decision", "network_bgp_diagnostics_patterns_evidence_collection_decision", "network_bgp_diagnostics_patterns_reset_analysis_decision", "network_bgp_diagnostics_patterns_anti_active_assumed_down_decision", "network_bgp_diagnostics_patterns_anti_ignoring_vrf_decision", "network_bgp_diagnostics_patterns_anti_broad_aspath_decision", "network_bgp_diagnostics_patterns_anti_hard_reset_decision", "network_bgp_diagnostics_patterns_anti_missing_routes_proof_decision", "network_bgp_diagnostics_patterns_anti_disruptive_evidence_decision", ]

AREA_NEIGHBOR = "neighbor_state"
AREA_ROUTES = "route_exchange"
AREA_PREFIX = "prefix_policy"
AREA_ASPATH = "as_path"
AREA_EVIDENCE = "evidence_collection"
AREA_RESET = "reset_analysis"

PATTERN_AREAS: Dict[str, str] = {
    AREA_NEIGHBOR: 'Neighbor state: BGP neighbor status, sessions, and state transitions',
    AREA_ROUTES: 'Route exchange: route advertisement, reception, and exchange',
    AREA_PREFIX: 'Prefix policy: prefix filtering, policy, and route filtering',
    AREA_ASPATH: 'AS path: AS path inspection, token boundaries, and path analysis',
    AREA_EVIDENCE: 'Evidence collection: safe evidence gathering without disruption',
    AREA_RESET: 'Reset analysis: reset reason analysis and log inspection',
}

IDIOMS: Dict[str, str] = {
    AREA_NEIGHBOR: 'Diagnose BGP neighbor state transitions',
    AREA_ROUTES: 'Inspect route exchange and advertisement',
    AREA_PREFIX: 'Apply prefix policy and filtering',
    AREA_ASPATH: 'Inspect AS paths with token boundaries',
    AREA_EVIDENCE: 'Collect evidence safely without disruption',
    AREA_RESET: 'Analyze reset reasons from logs before action',
}

ANTI_PATTERNS: Dict[str, str] = {
    'active_assumed_down': 'Assuming Active means remote is down',
    'ignoring_vrf': 'Ignoring VRF and address family differences',
    'broad_aspath': 'Broad AS-path regex without boundaries',
    'hard_reset': 'Hard-resetting peer before reading logs',
    'missing_routes_proof': 'Treating missing received-routes as proof',
    'disruptive_evidence': 'Disruptive evidence collection',
}

def _check_active_assumed_down(code: str) -> bool:
    if not re.search(r"active\ neighbor\ state\ assumed\ to\ mean\ the\ remote\ side\ is\ down", code, re.IGNORECASE):
        return False
    return not re.search(r"\bneighbor\ state\ analyzed\ with\ full\ context\ before\ conclusion\b", code, re.IGNORECASE)

def _check_ignoring_vrf(code: str) -> bool:
    if not re.search(r"vrf\ and\ address\ family\ differences\ ignored\ in\ diagnostics", code, re.IGNORECASE):
        return False
    return not re.search(r"\bvrf\ and\ address\ family\ differences\ considered\ in\ diagnostics\b", code, re.IGNORECASE)

def _check_broad_aspath(code: str) -> bool:
    if not re.search(r"broad\ as-path\ regex\ used\ without\ token\ boundaries", code, re.IGNORECASE):
        return False
    return not re.search(r"\bas-path\ regex\ used\ with\ proper\ token\ boundaries\b", code, re.IGNORECASE)

def _check_hard_reset(code: str) -> bool:
    if not re.search(r"peer\ hard-reset\ before\ reading\ reset\ reason\ and\ logs", code, re.IGNORECASE):
        return False
    return not re.search(r"\breset\ reason\ and\ logs\ read\ before\ taking\ action\b", code, re.IGNORECASE)

def _check_missing_routes_proof(code: str) -> bool:
    if not re.search(r"missing\ received-routes\ output\ treated\ as\ proof\ no\ routes\ arrived", code, re.IGNORECASE):
        return False
    return not re.search(r"\breceived-routes\ output\ corroborated\ with\ other\ evidence\b", code, re.IGNORECASE)

def _check_disruptive_evidence(code: str) -> bool:
    if not re.search(r"evidence\ collected\ in\ a\ way\ that\ disrupts\ the\ network", code, re.IGNORECASE):
        return False
    return not re.search(r"\bevidence\ collected\ safely\ without\ network\ disruption\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'active_assumed_down': _check_active_assumed_down,
    'ignoring_vrf': _check_ignoring_vrf,
    'broad_aspath': _check_broad_aspath,
    'hard_reset': _check_hard_reset,
    'missing_routes_proof': _check_missing_routes_proof,
    'disruptive_evidence': _check_disruptive_evidence
}

_CLASSIFY_SIGNALS = {
    AREA_NEIGHBOR: ['neighbor state', 'bgp neighbor', 'sessions', 'state transitions'],
    AREA_ROUTES: ['route exchange', 'route advertisement', 'reception', 'exchange'],
    AREA_PREFIX: ['prefix policy', 'prefix filtering', 'policy', 'route filtering'],
    AREA_ASPATH: ['as path', 'as-path', 'token boundaries', 'path analysis'],
    AREA_EVIDENCE: ['evidence collection', 'safe evidence', 'gathering', 'without disruption'],
    AREA_RESET: ['reset analysis', 'reset reason', 'log inspection', 'logs'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_NEIGHBOR, AREA_ROUTES, AREA_PREFIX, AREA_ASPATH, AREA_EVIDENCE, AREA_RESET):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_NEIGHBOR


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_NEIGHBOR])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def network_bgp_diagnostics_patterns_neighbor_state_decision(ok: bool) -> dict:
    """Decide the neighbor_state decision.

    Grounded in the network_bgp_diagnostics_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"neighbor_state": bool, "reason": str}``.
    """
    if ok:
        return {"neighbor_state": True, "reason": "Diagnose BGP neighbor state transitions"}
    return {"neighbor_state": False, "reason": "the neighbor_state idiom is not satisfied"}
def network_bgp_diagnostics_patterns_route_exchange_decision(ok: bool) -> dict:
    """Decide the route_exchange decision.

    Grounded in the network_bgp_diagnostics_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"route_exchange": bool, "reason": str}``.
    """
    if ok:
        return {"route_exchange": True, "reason": "Inspect route exchange and advertisement"}
    return {"route_exchange": False, "reason": "the route_exchange idiom is not satisfied"}
def network_bgp_diagnostics_patterns_prefix_policy_decision(ok: bool) -> dict:
    """Decide the prefix_policy decision.

    Grounded in the network_bgp_diagnostics_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"prefix_policy": bool, "reason": str}``.
    """
    if ok:
        return {"prefix_policy": True, "reason": "Apply prefix policy and filtering"}
    return {"prefix_policy": False, "reason": "the prefix_policy idiom is not satisfied"}
def network_bgp_diagnostics_patterns_as_path_decision(ok: bool) -> dict:
    """Decide the as_path decision.

    Grounded in the network_bgp_diagnostics_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"as_path": bool, "reason": str}``.
    """
    if ok:
        return {"as_path": True, "reason": "Inspect AS paths with token boundaries"}
    return {"as_path": False, "reason": "the as_path idiom is not satisfied"}
def network_bgp_diagnostics_patterns_evidence_collection_decision(ok: bool) -> dict:
    """Decide the evidence_collection decision.

    Grounded in the network_bgp_diagnostics_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"evidence_collection": bool, "reason": str}``.
    """
    if ok:
        return {"evidence_collection": True, "reason": "Collect evidence safely without disruption"}
    return {"evidence_collection": False, "reason": "the evidence_collection idiom is not satisfied"}
def network_bgp_diagnostics_patterns_reset_analysis_decision(ok: bool) -> dict:
    """Decide the reset_analysis decision.

    Grounded in the network_bgp_diagnostics_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"reset_analysis": bool, "reason": str}``.
    """
    if ok:
        return {"reset_analysis": True, "reason": "Analyze reset reasons from logs before action"}
    return {"reset_analysis": False, "reason": "the reset_analysis idiom is not satisfied"}
def network_bgp_diagnostics_patterns_anti_active_assumed_down_decision(clean: bool) -> dict:
    """Decide the network_bgp_diagnostics_patterns anti-active_assumed_down decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Assuming Active means remote is down"}
    return {"clean": False, "reason": "anti-pattern present: Assuming Active means remote is down"}
def network_bgp_diagnostics_patterns_anti_ignoring_vrf_decision(clean: bool) -> dict:
    """Decide the network_bgp_diagnostics_patterns anti-ignoring_vrf decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Ignoring VRF and address family differences"}
    return {"clean": False, "reason": "anti-pattern present: Ignoring VRF and address family differences"}
def network_bgp_diagnostics_patterns_anti_broad_aspath_decision(clean: bool) -> dict:
    """Decide the network_bgp_diagnostics_patterns anti-broad_aspath decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Broad AS-path regex without boundaries"}
    return {"clean": False, "reason": "anti-pattern present: Broad AS-path regex without boundaries"}
def network_bgp_diagnostics_patterns_anti_hard_reset_decision(clean: bool) -> dict:
    """Decide the network_bgp_diagnostics_patterns anti-hard_reset decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Hard-resetting peer before reading logs"}
    return {"clean": False, "reason": "anti-pattern present: Hard-resetting peer before reading logs"}
def network_bgp_diagnostics_patterns_anti_missing_routes_proof_decision(clean: bool) -> dict:
    """Decide the network_bgp_diagnostics_patterns anti-missing_routes_proof decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Treating missing received-routes as proof"}
    return {"clean": False, "reason": "anti-pattern present: Treating missing received-routes as proof"}
def network_bgp_diagnostics_patterns_anti_disruptive_evidence_decision(clean: bool) -> dict:
    """Decide the network_bgp_diagnostics_patterns anti-disruptive_evidence decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Disruptive evidence collection"}
    return {"clean": False, "reason": "anti-pattern present: Disruptive evidence collection"}


@dataclass(frozen=True)
class NetworkBGPDiagnosticsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_network_bgp_diagnostics_code(code: str) -> NetworkBGPDiagnosticsReview:
    area = classify_pattern_area(code)
    return NetworkBGPDiagnosticsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: NetworkBGPDiagnosticsReview) -> str:
    lines = ["# Network BGP Diagnostics Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
