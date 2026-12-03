"""Healthcare CDSS Patterns patterns core (S688).

Deterministic, stdlib-only model of ECC's `healthcare-cdss-patterns` skill: Clinical Decision Support System patterns for drug interaction checking, dose validation, clinical scoring, alert severity, and EMR integration The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (optional_checks, toast_alerts, any_types, hardcoded_pairs, silent_catch, skip_weight_validation);
* ``HealthcareCDSSPatternsReview`` / ``review_healthcare_cdss_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_INTERACTIONS", "AREA_DOSE", "AREA_SCORING", "AREA_ALERT", "AREA_EMR", "AREA_FAILURE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "HealthcareCDSSPatternsReview", "review_healthcare_cdss_patterns_code", "format_review",
]

AREA_INTERACTIONS = "drug_interactions"
AREA_DOSE = "dose_validation"
AREA_SCORING = "clinical_scoring"
AREA_ALERT = "alert_severity"
AREA_EMR = "emr_integration"
AREA_FAILURE = "failure_surfacing"

PATTERN_AREAS: Dict[str, str] = {
    AREA_INTERACTIONS: 'Drug interactions: documented interaction pairs, severity, and evidence-based checks',
    AREA_DOSE: 'Dose validation: weight-based dosing, max doses, and blocking on missing weight',
    AREA_SCORING: 'Clinical scoring: NEWS2, qSOFA, and standardized clinical scoring systems',
    AREA_ALERT: 'Alert severity: classify alerts by severity, block critical, warn on minor',
    AREA_EMR: 'EMR integration: embed CDSS in workflows, show alerts in context',
    AREA_FAILURE: 'Failure surfacing: loud failures, no silent catches, surface every CDSS error',
}

IDIOMS: Dict[str, str] = {
    AREA_INTERACTIONS: 'Use documented, maintainable interaction data structures',
    AREA_DOSE: 'Validate doses with weight-based checks and block on missing weight',
    AREA_SCORING: 'Apply standardized clinical scoring systems',
    AREA_ALERT: 'Classify alerts by severity and block critical alerts',
    AREA_EMR: 'Embed CDSS alerts in the EMR workflow context',
    AREA_FAILURE: 'Surface every CDSS failure loudly, never silently',
}

ANTI_PATTERNS: Dict[str, str] = {
    'optional_checks': 'Make CDSS checks optional without documented reason',
    'toast_alerts': 'Implement interaction checks as toast notifications',
    'any_types': 'Use any types for drug or clinical data',
    'hardcoded_pairs': 'Hardcode interaction pairs',
    'silent_catch': 'Silently catch errors in CDSS engine',
    'skip_weight_validation': 'Skip weight-based validation when weight unavailable',
}

def _check_optional_checks(code: str) -> bool:
    if not re.search(r"cdss\ checks\ made\ optional\ without\ a\ documented\ reason", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcdss\ checks\ enforced\ with\ documented\ justification\b", code, re.IGNORECASE)

def _check_toast_alerts(code: str) -> bool:
    if not re.search(r"interaction\ checks\ implemented\ as\ toast\ notifications", code, re.IGNORECASE):
        return False
    return not re.search(r"\binteraction\ checks\ embedded\ in\ the\ clinical\ workflow\b", code, re.IGNORECASE)

def _check_any_types(code: str) -> bool:
    if not re.search(r"any\ types\ used\ for\ drug\ or\ clinical\ data\ structures", code, re.IGNORECASE):
        return False
    return not re.search(r"\btyped\ data\ structures\ used\ for\ clinical\ data\b", code, re.IGNORECASE)

def _check_hardcoded_pairs(code: str) -> bool:
    if not re.search(r"interaction\ pairs\ hardcoded\ instead\ of\ in\ a\ data\ structure", code, re.IGNORECASE):
        return False
    return not re.search(r"\binteraction\ pairs\ stored\ in\ a\ maintainable\ data\ structure\b", code, re.IGNORECASE)

def _check_silent_catch(code: str) -> bool:
    if not re.search(r"errors\ silently\ caught\ in\ the\ cdss\ engine", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcdss\ errors\ surfaced\ loudly\ with\ no\ silent\ catches\b", code, re.IGNORECASE)

def _check_skip_weight_validation(code: str) -> bool:
    if not re.search(r"weight-based\ validation\ skipped\ when\ weight\ is\ unavailable", code, re.IGNORECASE):
        return False
    return not re.search(r"\bweight-based\ validation\ blocks\ when\ weight\ is\ unavailable\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'optional_checks': _check_optional_checks,
    'toast_alerts': _check_toast_alerts,
    'any_types': _check_any_types,
    'hardcoded_pairs': _check_hardcoded_pairs,
    'silent_catch': _check_silent_catch,
    'skip_weight_validation': _check_skip_weight_validation
}

_CLASSIFY_SIGNALS = {
    AREA_INTERACTIONS: ['drug interactions', 'interaction pairs', 'evidence-based checks'],
    AREA_DOSE: ['dose validation', 'weight-based dosing', 'max doses', 'missing weight'],
    AREA_SCORING: ['clinical scoring', 'news2', 'qsofa', 'scoring systems'],
    AREA_ALERT: ['alert severity', 'classify alerts', 'block critical', 'alert severity'],
    AREA_EMR: ['emr integration', 'embed cdss', 'workflow context', 'clinical workflow'],
    AREA_FAILURE: ['failure surfacing', 'loud failures', 'silent catches', 'surface errors'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_INTERACTIONS, AREA_DOSE, AREA_SCORING, AREA_ALERT, AREA_EMR, AREA_FAILURE):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_INTERACTIONS


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_INTERACTIONS])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class HealthcareCDSSPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_healthcare_cdss_patterns_code(code: str) -> HealthcareCDSSPatternsReview:
    area = classify_pattern_area(code)
    return HealthcareCDSSPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: HealthcareCDSSPatternsReview) -> str:
    lines = ["# Healthcare CDSS Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
