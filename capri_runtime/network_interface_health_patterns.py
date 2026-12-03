"""Network Interface Health patterns core (S712).

Deterministic, stdlib-only model of ECC's `network-interface-health` skill: Diagnosing interface errors, drops, CRCs, duplex mismatches, flapping, speed negotiation, and counter trends on routers, switches, and Linux hosts The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (clear_counters, one_side_only, all_crcs_active, duplex_mismatch, drops_as_cable, no_baseline);
* ``NetworkInterfaceHealthReview`` / ``review_network_interface_health_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_ERRORS", "AREA_DROPS", "AREA_DUPLEX", "AREA_FLAPPING", "AREA_COUNTERS", "AREA_BASELINE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "NetworkInterfaceHealthReview", "review_network_interface_health_code", "format_review",
]

AREA_ERRORS = "interface_errors"
AREA_DROPS = "interface_drops"
AREA_DUPLEX = "duplex_negotiation"
AREA_FLAPPING = "flapping_detection"
AREA_COUNTERS = "counter_trends"
AREA_BASELINE = "baseline_capture"

PATTERN_AREAS: Dict[str, str] = {
    AREA_ERRORS: 'Interface errors: error counters, CRC errors, and error trends',
    AREA_DROPS: 'Interface drops: output drops, input drops, and congestion analysis',
    AREA_DUPLEX: 'Duplex negotiation: duplex mismatches, auto-negotiation, and speed issues',
    AREA_FLAPPING: 'Flapping detection: interface flapping and stability analysis',
    AREA_COUNTERS: 'Counter trends: baseline counters, time windows, and trend analysis',
    AREA_BASELINE: 'Baseline capture: saving baseline counters before analysis',
}

IDIOMS: Dict[str, str] = {
    AREA_ERRORS: 'Diagnose interface errors and CRC counters',
    AREA_DROPS: 'Analyze output and input drops for congestion',
    AREA_DUPLEX: 'Check duplex negotiation and speed matching',
    AREA_FLAPPING: 'Detect and diagnose interface flapping',
    AREA_COUNTERS: 'Analyze counter trends with time windows',
    AREA_BASELINE: 'Capture baseline counters before analysis',
}

ANTI_PATTERNS: Dict[str, str] = {
    'clear_counters': 'Clearing counters before saving baseline',
    'one_side_only': 'Looking at only one side of a link',
    'all_crcs_active': 'Assuming all historical CRCs are active',
    'duplex_mismatch': 'Mixing auto-negotiation with fixed speed',
    'drops_as_cable': 'Treating output drops as a cable problem',
    'no_baseline': 'No baseline counters for trend analysis',
}

def _check_clear_counters(code: str) -> bool:
    if not re.search(r"counters\ cleared\ before\ saving\ a\ baseline", code, re.IGNORECASE):
        return False
    return not re.search(r"\bbaseline\ counters\ saved\ before\ clearing\ or\ analysis\b", code, re.IGNORECASE)

def _check_one_side_only(code: str) -> bool:
    if not re.search(r"link\ analyzed\ looking\ at\ only\ one\ side", code, re.IGNORECASE):
        return False
    return not re.search(r"\blink\ analyzed\ from\ both\ sides\b", code, re.IGNORECASE)

def _check_all_crcs_active(code: str) -> bool:
    if not re.search(r"all\ historical\ crcs\ assumed\ to\ be\ active\ problems\ without\ time\ window", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcrc\ errors\ analyzed\ with\ time\ windows\b", code, re.IGNORECASE)

def _check_duplex_mismatch(code: str) -> bool:
    if not re.search(r"auto-negotiation\ mixed\ with\ fixed\ speed\ or\ duplex\ on\ one\ side", code, re.IGNORECASE):
        return False
    return not re.search(r"\bspeed\ and\ duplex\ consistent\ on\ both\ sides\b", code, re.IGNORECASE)

def _check_drops_as_cable(code: str) -> bool:
    if not re.search(r"output\ drops\ treated\ as\ a\ cable\ problem\ before\ checking\ congestion", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcongestion\ checked\ before\ assuming\ cable\ problems\b", code, re.IGNORECASE)

def _check_no_baseline(code: str) -> bool:
    if not re.search(r"counter\ trends\ analyzed\ without\ baseline\ counters", code, re.IGNORECASE):
        return False
    return not re.search(r"\bbaseline\ counters\ captured\ for\ trend\ analysis\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'clear_counters': _check_clear_counters,
    'one_side_only': _check_one_side_only,
    'all_crcs_active': _check_all_crcs_active,
    'duplex_mismatch': _check_duplex_mismatch,
    'drops_as_cable': _check_drops_as_cable,
    'no_baseline': _check_no_baseline
}

_CLASSIFY_SIGNALS = {
    AREA_ERRORS: ['interface errors', 'error counters', 'crc errors', 'error trends'],
    AREA_DROPS: ['interface drops', 'output drops', 'input drops', 'congestion'],
    AREA_DUPLEX: ['duplex negotiation', 'duplex mismatches', 'auto-negotiation', 'speed'],
    AREA_FLAPPING: ['flapping detection', 'interface flapping', 'stability'],
    AREA_COUNTERS: ['counter trends', 'time windows', 'trend analysis'],
    AREA_BASELINE: ['baseline capture', 'baseline counters', 'saving baseline'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_ERRORS, AREA_DROPS, AREA_DUPLEX, AREA_FLAPPING, AREA_COUNTERS, AREA_BASELINE):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_ERRORS


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_ERRORS])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class NetworkInterfaceHealthReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_network_interface_health_code(code: str) -> NetworkInterfaceHealthReview:
    area = classify_pattern_area(code)
    return NetworkInterfaceHealthReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: NetworkInterfaceHealthReview) -> str:
    lines = ["# Network Interface Health Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
