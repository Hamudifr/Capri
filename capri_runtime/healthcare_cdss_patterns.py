"""Healthcare CDSS patterns core (S458).

Deterministic, stdlib-only model of ECC's `healthcare-cdss-patterns`
skill: Clinical Decision Support System patterns — drug interaction
checking, dose validation, clinical scoring (NEWS2/qSOFA), alert
severity classification, and EMR integration. The CDSS engine is a pure
function library with zero side effects. The adoptable deterministic
core is the **classification, idiom selection, anti-pattern detection,
and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> CDSS area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (side effects in CDSS, silent failures, missing allergy
  checks, unidirectional interaction pairs, blocking on non-critical,
  missing dose factors);
* ``HealthcareCdssReview`` / ``review_healthcare_cdss_code(code)`` ->
  a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_INTERACTIONS", "AREA_DOSE", "AREA_SCORING", "AREA_ALERTS",
    "AREA_EMR", "AREA_SAFETY", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "HealthcareCdssReview", "review_healthcare_cdss_code", "format_review",
"healthcare_cdss_patterns_drug_interactions_decision", "healthcare_cdss_patterns_dose_validation_decision", "healthcare_cdss_patterns_clinical_scoring_decision", "healthcare_cdss_patterns_alert_severity_decision", "healthcare_cdss_patterns_emr_integration_decision", "healthcare_cdss_patterns_safety_gates_decision", "healthcare_cdss_patterns_anti_side_effects_in_cdss_decision", "healthcare_cdss_patterns_anti_silent_failures_decision", "healthcare_cdss_patterns_anti_missing_allergy_check_decision", "healthcare_cdss_patterns_anti_unidirectional_interactions_decision", "healthcare_cdss_patterns_anti_blocking_on_noncritical_decision", "healthcare_cdss_patterns_anti_missing_dose_factors_decision", ]

AREA_INTERACTIONS = "drug_interactions"
AREA_DOSE = "dose_validation"
AREA_SCORING = "clinical_scoring"
AREA_ALERTS = "alert_severity"
AREA_EMR = "emr_integration"
AREA_SAFETY = "safety_gates"

PATTERN_AREAS: Dict[str, str] = {
    AREA_INTERACTIONS: "Drug interaction checking against current meds and allergies",
    AREA_DOSE: "Weight/age/renal-adjusted dose validation",
    AREA_SCORING: "Clinical scoring systems (NEWS2, qSOFA, APACHE, GCS)",
    AREA_ALERTS: "Alert severity classification and escalation",
    AREA_EMR: "Integration into EMR workflows and inline alerts",
    AREA_SAFETY: "Patient-safety gates and zero-false-negative policy",
}

IDIOMS: Dict[str, str] = {
    AREA_INTERACTIONS: "Pure checkInteractions(newDrug, currentMeds, allergies) with severity-sorted alerts",
    AREA_DOSE: "validateDose blocking when required factors (weight/age/renal) are missing",
    AREA_SCORING: "calculateNEWS2 returning total score, risk level, and escalation guidance",
    AREA_ALERTS: "Classify severity (critical/major/minor) and sort alerts descending",
    AREA_EMR: "Return alerts to the EMR UI; block prescribing on critical interactions",
    AREA_SAFETY: "Zero tolerance for false negatives; never silently pass a safety check",
}


def _side_effects_in_cdss(code: str) -> bool:
    return bool(re.search(r"(?i)(fetch\s*\(|axios\.|\.save\s*\(|db\.|\.insert|\.update|\.delete\s*\(|mutate)", code))


def _silent_failures(code: str) -> bool:
    return bool(re.search(r"(?i)try\s*\{.*\}\s*catch\s*\([^)]*\)\s*\{\s*\}", code, re.DOTALL))


def _missing_allergy_check(code: str) -> bool:
    return bool(re.search(r"(?i)(checkInteractions|interaction|medication|drug)", code)) and bool(
        re.search(r"(?i)(def\s+\w+|function\s+\w+|=>)", code)
    ) and not bool(re.search(r"(?i)(allerg|cross.?react)", code))


def _unidirectional_interactions(code: str) -> bool:
    return bool(re.search(r"(?i)(interaction|interacts)", code)) and bool(
        re.search(r"(?i)(one.way|only.check|a.to.b|forward.only)", code)
    ) and not bool(re.search(r"(?i)(bidirectional|both.direction|reverse)", code))


def _blocking_on_noncritical(code: str) -> bool:
    return bool(re.search(r"(?i)(minor|low.severity)", code)) and bool(
        re.search(r"(?i)(throw|block|deny|reject|prevent)", code)
    ) and not bool(re.search(r"(?i)(critical|major)", code))


def _missing_dose_factors(code: str) -> bool:
    return bool(re.search(r"(?i)(validateDose|dose.validation|mg/kg)", code)) and bool(
        re.search(r"(?i)(def\s+\w+|function\s+\w+)", code)
    ) and not bool(re.search(r"(?i)(weight|age|renal|egfr)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "side_effects_in_cdss": "CDSS engine has side effects instead of being pure",
    "silent_failures": "swallowed failures in CDSS logic",
    "missing_allergy_check": "interaction logic without allergy/cross-reactivity checks",
    "unidirectional_interactions": "interaction pairs checked in one direction only",
    "blocking_on_noncritical": "blocking/throwing on minor-severity alerts",
    "missing_dose_factors": "dose validation missing weight/age/renal factors",
}
_ANTI_CHECKS = {
    "side_effects_in_cdss": _side_effects_in_cdss,
    "silent_failures": _silent_failures,
    "missing_allergy_check": _missing_allergy_check,
    "unidirectional_interactions": _unidirectional_interactions,
    "blocking_on_noncritical": _blocking_on_noncritical,
    "missing_dose_factors": _missing_dose_factors,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_INTERACTIONS: ("drug interaction", "interaction check", "checkinteractions", "medication"),
        AREA_DOSE: ("dose validation", "validatedose", "mg/kg", "dose"),
        AREA_SCORING: ("clinical scoring", "news2", "qsofa", "apache", "gcs", "scoring"),
        AREA_ALERTS: ("alert severity", "severity", "alert", "escalation"),
        AREA_EMR: ("emr integration", "emr workflow", "inline alert", "emr"),
        AREA_SAFETY: ("safety", "false negative", "patient safety", "safety gate"),
    }
    for area in (AREA_INTERACTIONS, AREA_DOSE, AREA_SCORING, AREA_ALERTS, AREA_EMR, AREA_SAFETY):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SAFETY


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SAFETY])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def healthcare_cdss_patterns_drug_interactions_decision(ok: bool) -> dict:
    """Decide the drug_interactions decision.

    Grounded in the healthcare_cdss_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"drug_interactions": bool, "reason": str}``.
    """
    if ok:
        return {"drug_interactions": True, "reason": "Pure checkInteractions(newDrug, currentMeds, allergies) with severity-sorted alerts"}
    return {"drug_interactions": False, "reason": "the drug_interactions idiom is not satisfied"}
def healthcare_cdss_patterns_dose_validation_decision(ok: bool) -> dict:
    """Decide the dose_validation decision.

    Grounded in the healthcare_cdss_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dose_validation": bool, "reason": str}``.
    """
    if ok:
        return {"dose_validation": True, "reason": "validateDose blocking when required factors (weight/age/renal) are missing"}
    return {"dose_validation": False, "reason": "the dose_validation idiom is not satisfied"}
def healthcare_cdss_patterns_clinical_scoring_decision(ok: bool) -> dict:
    """Decide the clinical_scoring decision.

    Grounded in the healthcare_cdss_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"clinical_scoring": bool, "reason": str}``.
    """
    if ok:
        return {"clinical_scoring": True, "reason": "calculateNEWS2 returning total score, risk level, and escalation guidance"}
    return {"clinical_scoring": False, "reason": "the clinical_scoring idiom is not satisfied"}
def healthcare_cdss_patterns_alert_severity_decision(ok: bool) -> dict:
    """Decide the alert_severity decision.

    Grounded in the healthcare_cdss_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"alert_severity": bool, "reason": str}``.
    """
    if ok:
        return {"alert_severity": True, "reason": "Classify severity (critical/major/minor) and sort alerts descending"}
    return {"alert_severity": False, "reason": "the alert_severity idiom is not satisfied"}
def healthcare_cdss_patterns_emr_integration_decision(ok: bool) -> dict:
    """Decide the emr_integration decision.

    Grounded in the healthcare_cdss_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"emr_integration": bool, "reason": str}``.
    """
    if ok:
        return {"emr_integration": True, "reason": "Return alerts to the EMR UI; block prescribing on critical interactions"}
    return {"emr_integration": False, "reason": "the emr_integration idiom is not satisfied"}
def healthcare_cdss_patterns_safety_gates_decision(ok: bool) -> dict:
    """Decide the safety_gates decision.

    Grounded in the healthcare_cdss_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"safety_gates": bool, "reason": str}``.
    """
    if ok:
        return {"safety_gates": True, "reason": "Zero tolerance for false negatives; never silently pass a safety check"}
    return {"safety_gates": False, "reason": "the safety_gates idiom is not satisfied"}
def healthcare_cdss_patterns_anti_side_effects_in_cdss_decision(clean: bool) -> dict:
    """Decide the healthcare_cdss_patterns anti-side_effects_in_cdss decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: CDSS engine has side effects instead of being pure"}
    return {"clean": False, "reason": "anti-pattern present: CDSS engine has side effects instead of being pure"}
def healthcare_cdss_patterns_anti_silent_failures_decision(clean: bool) -> dict:
    """Decide the healthcare_cdss_patterns anti-silent_failures decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: swallowed failures in CDSS logic"}
    return {"clean": False, "reason": "anti-pattern present: swallowed failures in CDSS logic"}
def healthcare_cdss_patterns_anti_missing_allergy_check_decision(clean: bool) -> dict:
    """Decide the healthcare_cdss_patterns anti-missing_allergy_check decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: interaction logic without allergy/cross-reactivity checks"}
    return {"clean": False, "reason": "anti-pattern present: interaction logic without allergy/cross-reactivity checks"}
def healthcare_cdss_patterns_anti_unidirectional_interactions_decision(clean: bool) -> dict:
    """Decide the healthcare_cdss_patterns anti-unidirectional_interactions decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: interaction pairs checked in one direction only"}
    return {"clean": False, "reason": "anti-pattern present: interaction pairs checked in one direction only"}
def healthcare_cdss_patterns_anti_blocking_on_noncritical_decision(clean: bool) -> dict:
    """Decide the healthcare_cdss_patterns anti-blocking_on_noncritical decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: blocking/throwing on minor-severity alerts"}
    return {"clean": False, "reason": "anti-pattern present: blocking/throwing on minor-severity alerts"}
def healthcare_cdss_patterns_anti_missing_dose_factors_decision(clean: bool) -> dict:
    """Decide the healthcare_cdss_patterns anti-missing_dose_factors decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: dose validation missing weight/age/renal factors"}
    return {"clean": False, "reason": "anti-pattern present: dose validation missing weight/age/renal factors"}


@dataclass(frozen=True)
class HealthcareCdssReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_healthcare_cdss_code(code: str) -> HealthcareCdssReview:
    area = classify_pattern_area(code)
    return HealthcareCdssReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: HealthcareCdssReview) -> str:
    lines = ["# Healthcare CDSS Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
