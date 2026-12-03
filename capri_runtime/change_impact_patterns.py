"""Change Impact patterns core (S662).

Deterministic, stdlib-only model of ECC's `change-impact` skill: evidence-backed impact analysis before a change and alignment of the planned impact with the actual diff after implementation The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (guess_dependencies, impact_report_drift, high_risk_no_rollback, unverified_consumers, scope_drift_ignored, destructive_without_approval);
* ``ChangeImpactReview`` / ``review_change_impact_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_CODE", "AREA_DATA", "AREA_INTERFACE", "AREA_ROUTING", "AREA_DIFF", "AREA_RISK",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ChangeImpactReview", "review_change_impact_code", "format_review",
]

AREA_CODE = "code_paths"
AREA_DATA = "data_schema"
AREA_INTERFACE = "interfaces"
AREA_ROUTING = "routing_rules"
AREA_DIFF = "diff_alignment"
AREA_RISK = "risk_report"

PATTERN_AREAS: Dict[str, str] = {
    AREA_CODE: 'Code paths: prove entry points, callers, and consumers from real imports',
    AREA_DATA: 'Data and schema: map schemas, migrations, serialization, and caches',
    AREA_INTERFACE: 'Interfaces: identify API, message, and file-format consumers and providers',
    AREA_ROUTING: 'Routing rules: route durable decisions to ADRs and contracts',
    AREA_DIFF: 'Diff alignment: compare the actual diff with the planned impact',
    AREA_RISK: 'Risk report: report scope drift, unverified consumers, and remaining risk',
}

IDIOMS: Dict[str, str] = {
    AREA_CODE: 'Prove call paths from real imports and calls',
    AREA_DATA: 'Map schema, migration, and serialization impact',
    AREA_INTERFACE: 'Identify every consumer and provider of a changed interface',
    AREA_ROUTING: 'Route durable decisions to the ADR and contract set',
    AREA_DIFF: 'Compare the actual diff against the planned impact',
    AREA_RISK: 'Report scope drift and remaining risk after implementation',
}

ANTI_PATTERNS: Dict[str, str] = {
    'guess_dependencies': 'Guess call relationships from directory names',
    'impact_report_drift': 'Turn the impact report into a drifting requirements document',
    'high_risk_no_rollback': 'Deliver a high-risk change without rollback steps',
    'unverified_consumers': 'Declare consumers unverified after implementation',
    'scope_drift_ignored': 'Ignore scope drift between planned and actual diff',
    'destructive_without_approval': 'Take destructive actions without explicit approval',
}

def _check_guess_dependencies(code: str) -> bool:
    if not re.search(r"call\ relationships\ guessed\ from\ directory\ names", code, re.IGNORECASE):
        return False
    return not re.search(r"\bdependencies\ proven\ from\ real\ imports\ and\ calls\b", code, re.IGNORECASE)

def _check_impact_report_drift(code: str) -> bool:
    if not re.search(r"the\ impact\ report\ becomes\ a\ drifting\ requirements\ document", code, re.IGNORECASE):
        return False
    return not re.search(r"\bimpact\ report\ kept\ as\ evidence,\ not\ a\ second\ spec\b", code, re.IGNORECASE)

def _check_high_risk_no_rollback(code: str) -> bool:
    if not re.search(r"a\ high\-risk\ change\ delivered\ without\ rollback\ steps", code, re.IGNORECASE):
        return False
    return not re.search(r"\bhigh\-risk\ changes\ delivered\ with\ rollback\ and\ recovery\ steps\b", code, re.IGNORECASE)

def _check_unverified_consumers(code: str) -> bool:
    if not re.search(r"consumers\ declared\ unverified\ after\ implementation", code, re.IGNORECASE):
        return False
    return not re.search(r"\ball\ consumers\ verified\ against\ the\ actual\ diff\b", code, re.IGNORECASE)

def _check_scope_drift_ignored(code: str) -> bool:
    if not re.search(r"scope\ drift\ between\ planned\ and\ actual\ diff\ ignored", code, re.IGNORECASE):
        return False
    return not re.search(r"\bscope\ drift\ reconciled\ against\ the\ planned\ impact\b", code, re.IGNORECASE)

def _check_destructive_without_approval(code: str) -> bool:
    if not re.search(r"destructive\ actions\ taken\ without\ explicit\ approval", code, re.IGNORECASE):
        return False
    return not re.search(r"\bdestructive\ actions\ gated\ on\ explicit\ user\ approval\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'guess_dependencies': _check_guess_dependencies,
    'impact_report_drift': _check_impact_report_drift,
    'high_risk_no_rollback': _check_high_risk_no_rollback,
    'unverified_consumers': _check_unverified_consumers,
    'scope_drift_ignored': _check_scope_drift_ignored,
    'destructive_without_approval': _check_destructive_without_approval
}

_CLASSIFY_SIGNALS = {
    AREA_CODE: ['real imports before', 'prove call paths'],
    AREA_DATA: ['schema, migration', 'serialization impact'],
    AREA_INTERFACE: ['consumer and provider', 'every consumer'],
    AREA_ROUTING: ['adr and contract', 'durable decisions'],
    AREA_DIFF: ['actual diff against', 'planned impact'],
    AREA_RISK: ['scope drift and', 'remaining risk'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_CODE, AREA_DATA, AREA_INTERFACE, AREA_ROUTING, AREA_DIFF, AREA_RISK):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_CODE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_CODE])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class ChangeImpactReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_change_impact_code(code: str) -> ChangeImpactReview:
    area = classify_pattern_area(code)
    return ChangeImpactReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: ChangeImpactReview) -> str:
    lines = ["# Change Impact Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
