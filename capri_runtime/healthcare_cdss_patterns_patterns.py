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
"healthcare_cdss_patterns_patterns_drug_interactions_decision", "healthcare_cdss_patterns_patterns_dose_validation_decision", "healthcare_cdss_patterns_patterns_clinical_scoring_decision", "healthcare_cdss_patterns_patterns_alert_severity_decision", "healthcare_cdss_patterns_patterns_emr_integration_decision", "healthcare_cdss_patterns_patterns_failure_surfacing_decision", "healthcare_cdss_patterns_patterns_anti_optional_checks_decision", "healthcare_cdss_patterns_patterns_anti_toast_alerts_decision", "healthcare_cdss_patterns_patterns_anti_any_types_decision", "healthcare_cdss_patterns_patterns_anti_hardcoded_pairs_decision", "healthcare_cdss_patterns_patterns_anti_silent_catch_decision", "healthcare_cdss_patterns_patterns_anti_skip_weight_validation_decision", ]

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


def healthcare_cdss_patterns_patterns_drug_interactions_decision(ok: bool) -> dict:
    """Decide the drug_interactions decision.

    Grounded in the healthcare_cdss_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"drug_interactions": bool, "reason": str}``.
    """
    if ok:
        return {"drug_interactions": True, "reason": "Use documented, maintainable interaction data structures"}
    return {"drug_interactions": False, "reason": "the drug_interactions idiom is not satisfied"}
def healthcare_cdss_patterns_patterns_dose_validation_decision(ok: bool) -> dict:
    """Decide the dose_validation decision.

    Grounded in the healthcare_cdss_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dose_validation": bool, "reason": str}``.
    """
    if ok:
        return {"dose_validation": True, "reason": "Validate doses with weight-based checks and block on missing weight"}
    return {"dose_validation": False, "reason": "the dose_validation idiom is not satisfied"}
def healthcare_cdss_patterns_patterns_clinical_scoring_decision(ok: bool) -> dict:
    """Decide the clinical_scoring decision.

    Grounded in the healthcare_cdss_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"clinical_scoring": bool, "reason": str}``.
    """
    if ok:
        return {"clinical_scoring": True, "reason": "Apply standardized clinical scoring systems"}
    return {"clinical_scoring": False, "reason": "the clinical_scoring idiom is not satisfied"}
def healthcare_cdss_patterns_patterns_alert_severity_decision(ok: bool) -> dict:
    """Decide the alert_severity decision.

    Grounded in the healthcare_cdss_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"alert_severity": bool, "reason": str}``.
    """
    if ok:
        return {"alert_severity": True, "reason": "Classify alerts by severity and block critical alerts"}
    return {"alert_severity": False, "reason": "the alert_severity idiom is not satisfied"}
def healthcare_cdss_patterns_patterns_emr_integration_decision(ok: bool) -> dict:
    """Decide the emr_integration decision.

    Grounded in the healthcare_cdss_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"emr_integration": bool, "reason": str}``.
    """
    if ok:
        return {"emr_integration": True, "reason": "Embed CDSS alerts in the EMR workflow context"}
    return {"emr_integration": False, "reason": "the emr_integration idiom is not satisfied"}
def healthcare_cdss_patterns_patterns_failure_surfacing_decision(ok: bool) -> dict:
    """Decide the failure_surfacing decision.

    Grounded in the healthcare_cdss_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"failure_surfacing": bool, "reason": str}``.
    """
    if ok:
        return {"failure_surfacing": True, "reason": "Surface every CDSS failure loudly, never silently"}
    return {"failure_surfacing": False, "reason": "the failure_surfacing idiom is not satisfied"}
def healthcare_cdss_patterns_patterns_anti_optional_checks_decision(clean: bool) -> dict:
    """Decide the healthcare_cdss_patterns_patterns anti-optional_checks decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Make CDSS checks optional without documented reason"}
    return {"clean": False, "reason": "anti-pattern present: Make CDSS checks optional without documented reason"}
def healthcare_cdss_patterns_patterns_anti_toast_alerts_decision(clean: bool) -> dict:
    """Decide the healthcare_cdss_patterns_patterns anti-toast_alerts decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Implement interaction checks as toast notifications"}
    return {"clean": False, "reason": "anti-pattern present: Implement interaction checks as toast notifications"}
def healthcare_cdss_patterns_patterns_anti_any_types_decision(clean: bool) -> dict:
    """Decide the healthcare_cdss_patterns_patterns anti-any_types decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Use any types for drug or clinical data"}
    return {"clean": False, "reason": "anti-pattern present: Use any types for drug or clinical data"}
def healthcare_cdss_patterns_patterns_anti_hardcoded_pairs_decision(clean: bool) -> dict:
    """Decide the healthcare_cdss_patterns_patterns anti-hardcoded_pairs decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Hardcode interaction pairs"}
    return {"clean": False, "reason": "anti-pattern present: Hardcode interaction pairs"}
def healthcare_cdss_patterns_patterns_anti_silent_catch_decision(clean: bool) -> dict:
    """Decide the healthcare_cdss_patterns_patterns anti-silent_catch decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Silently catch errors in CDSS engine"}
    return {"clean": False, "reason": "anti-pattern present: Silently catch errors in CDSS engine"}
def healthcare_cdss_patterns_patterns_anti_skip_weight_validation_decision(clean: bool) -> dict:
    """Decide the healthcare_cdss_patterns_patterns anti-skip_weight_validation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Skip weight-based validation when weight unavailable"}
    return {"clean": False, "reason": "anti-pattern present: Skip weight-based validation when weight unavailable"}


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
