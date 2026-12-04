"""Healthcare EMR patterns core (S459).

Deterministic, stdlib-only model of ECC's `healthcare-emr-patterns`
skill: EMR/EHR development patterns — patient safety first, single-page
encounter flow, smart templates, medication safety, locked encounters,
clinical UI, and healthcare accessibility. The adoptable deterministic
core is the **classification, idiom selection, anti-pattern detection,
and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> EMR area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (silent drug interactions, missing audit trail,
  dismissable red flags, tab-switching encounter, unlocked encounters,
  low-contrast clinical UI);
* ``HealthcareEmrReview`` / ``review_healthcare_emr_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_SAFETY", "AREA_ENCOUNTER", "AREA_TEMPLATES", "AREA_MED_SAFETY",
    "AREA_LOCKED", "AREA_UI", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "HealthcareEmrReview", "review_healthcare_emr_code", "format_review",
"healthcare_emr_patterns_patient_safety_decision", "healthcare_emr_patterns_encounter_flow_decision", "healthcare_emr_patterns_smart_templates_decision", "healthcare_emr_patterns_medication_safety_decision", "healthcare_emr_patterns_locked_encounters_decision", "healthcare_emr_patterns_clinical_ui_decision", "healthcare_emr_patterns_anti_silent_drug_interactions_decision", "healthcare_emr_patterns_anti_missing_audit_trail_decision", "healthcare_emr_patterns_anti_dismissable_red_flags_decision", "healthcare_emr_patterns_anti_tab_switching_encounter_decision", "healthcare_emr_patterns_anti_unlocked_encounters_decision", "healthcare_emr_patterns_anti_low_contrast_ui_decision", ]

AREA_SAFETY = "patient_safety"
AREA_ENCOUNTER = "encounter_flow"
AREA_TEMPLATES = "smart_templates"
AREA_MED_SAFETY = "medication_safety"
AREA_LOCKED = "locked_encounters"
AREA_UI = "clinical_ui"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SAFETY: "Patient-safety-first design decisions",
    AREA_ENCOUNTER: "Single-page vertical encounter workflow",
    AREA_TEMPLATES: "Smart clinical templates with red flags",
    AREA_MED_SAFETY: "Medication safety with interaction/dose checks",
    AREA_LOCKED: "Locked/signed encounters with addendum pattern",
    AREA_UI: "Clinical UI patterns and healthcare accessibility",
}

IDIOMS: Dict[str, str] = {
    AREA_SAFETY: "Evaluate every design decision against 'could this harm a patient?'",
    AREA_ENCOUNTER: "Flow the encounter vertically on a single page, no tab switching",
    AREA_TEMPLATES: "Templates with red flags that trigger non-dismissable alerts",
    AREA_MED_SAFETY: "Block prescribing on critical interactions; require documented override",
    AREA_LOCKED: "Sign to lock; only addendum after signing, with audit trail",
    AREA_UI: "Vitals/lab displays with range highlighting and WCAG AA accessibility",
}


def _silent_drug_interactions(code: str) -> bool:
    return bool(re.search(r"(?i)(prescribe|prescription|medication|drug)", code)) and bool(
        re.search(r"(?i)(no.?alert|silently|ignore|skip.check)", code)
    )


def _missing_audit_trail(code: str) -> bool:
    return bool(re.search(r"(?i)(encounter|clinical|patient|sign)", code)) and bool(
        re.search(r"(?i)(update|edit|modify|save|write)", code)
    ) and not bool(re.search(r"(?i)(audit|log|audit_trail)", code))


def _dismissable_red_flags(code: str) -> bool:
    return bool(re.search(r"(?i)(red.?flag|critical|alert)", code)) and bool(
        re.search(r"(?i)(dismiss|toast|snooze|ignore)", code)
    ) and not bool(re.search(r"(?i)(non.?dismissable|blocking)", code))


def _tab_switching_encounter(code: str) -> bool:
    return bool(re.search(r"(?i)(encounter|clinical)", code)) and bool(
        re.search(r"(?i)(tab|switch.tab|route.tab)", code)
    ) and not bool(re.search(r"(?i)(single.page|vertical|scroll)", code))


def _unlocked_encounters(code: str) -> bool:
    return bool(re.search(r"(?i)(sign|lock|encounter)", code)) and bool(
        re.search(r"(?i)(edit|update|modify)", code)
    ) and not bool(re.search(r"(?i)(lock|addendum|signed|immutable)", code))


def _low_contrast_ui(code: str) -> bool:
    return bool(re.search(r"(?i)(contrast|color|ui|style)", code)) and bool(
        re.search(r"(?i)(#[0-9a-f]{3,6}|rgba?\s*\(|color\s*:)", code)
    ) and not bool(re.search(r"(?i)(4\.5|wcag|aa|contrast.ratio)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "silent_drug_interactions": "drug interactions that silently pass without alerting",
    "missing_audit_trail": "clinical data modification without an audit trail",
    "dismissable_red_flags": "red-flag/critical alerts that are dismissable",
    "tab_switching_encounter": "encounter flow split across tabs instead of one page",
    "unlocked_encounters": "signed encounters that can still be edited",
    "low_contrast_ui": "clinical UI without WCAG AA contrast consideration",
}
_ANTI_CHECKS = {
    "silent_drug_interactions": _silent_drug_interactions,
    "missing_audit_trail": _missing_audit_trail,
    "dismissable_red_flags": _dismissable_red_flags,
    "tab_switching_encounter": _tab_switching_encounter,
    "unlocked_encounters": _unlocked_encounters,
    "low_contrast_ui": _low_contrast_ui,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_SAFETY: ("patient safety", "safety first", "harm a patient"),
        AREA_ENCOUNTER: ("encounter flow", "encounter workflow", "single page", "encounter"),
        AREA_TEMPLATES: ("smart template", "clinical template", "template", "red flag"),
        AREA_MED_SAFETY: ("medication safety", "prescription", "medication", "drug interaction"),
        AREA_LOCKED: ("locked encounter", "sign and lock", "addendum", "signed encounter"),
        AREA_UI: ("clinical ui", "vitals display", "lab results", "accessibility", "wcag"),
    }
    for area in (AREA_SAFETY, AREA_LOCKED, AREA_TEMPLATES, AREA_MED_SAFETY, AREA_ENCOUNTER, AREA_UI):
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


def healthcare_emr_patterns_patient_safety_decision(ok: bool) -> dict:
    """Decide the patient_safety decision.

    Grounded in the healthcare_emr_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"patient_safety": bool, "reason": str}``.
    """
    if ok:
        return {"patient_safety": True, "reason": "Evaluate every design decision against 'could this harm a patient?'"}
    return {"patient_safety": False, "reason": "the patient_safety idiom is not satisfied"}
def healthcare_emr_patterns_encounter_flow_decision(ok: bool) -> dict:
    """Decide the encounter_flow decision.

    Grounded in the healthcare_emr_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"encounter_flow": bool, "reason": str}``.
    """
    if ok:
        return {"encounter_flow": True, "reason": "Flow the encounter vertically on a single page, no tab switching"}
    return {"encounter_flow": False, "reason": "the encounter_flow idiom is not satisfied"}
def healthcare_emr_patterns_smart_templates_decision(ok: bool) -> dict:
    """Decide the smart_templates decision.

    Grounded in the healthcare_emr_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"smart_templates": bool, "reason": str}``.
    """
    if ok:
        return {"smart_templates": True, "reason": "Templates with red flags that trigger non-dismissable alerts"}
    return {"smart_templates": False, "reason": "the smart_templates idiom is not satisfied"}
def healthcare_emr_patterns_medication_safety_decision(ok: bool) -> dict:
    """Decide the medication_safety decision.

    Grounded in the healthcare_emr_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"medication_safety": bool, "reason": str}``.
    """
    if ok:
        return {"medication_safety": True, "reason": "Block prescribing on critical interactions; require documented override"}
    return {"medication_safety": False, "reason": "the medication_safety idiom is not satisfied"}
def healthcare_emr_patterns_locked_encounters_decision(ok: bool) -> dict:
    """Decide the locked_encounters decision.

    Grounded in the healthcare_emr_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"locked_encounters": bool, "reason": str}``.
    """
    if ok:
        return {"locked_encounters": True, "reason": "Sign to lock; only addendum after signing, with audit trail"}
    return {"locked_encounters": False, "reason": "the locked_encounters idiom is not satisfied"}
def healthcare_emr_patterns_clinical_ui_decision(ok: bool) -> dict:
    """Decide the clinical_ui decision.

    Grounded in the healthcare_emr_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"clinical_ui": bool, "reason": str}``.
    """
    if ok:
        return {"clinical_ui": True, "reason": "Vitals/lab displays with range highlighting and WCAG AA accessibility"}
    return {"clinical_ui": False, "reason": "the clinical_ui idiom is not satisfied"}
def healthcare_emr_patterns_anti_silent_drug_interactions_decision(clean: bool) -> dict:
    """Decide the healthcare_emr_patterns anti-silent_drug_interactions decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: drug interactions that silently pass without alerting"}
    return {"clean": False, "reason": "anti-pattern present: drug interactions that silently pass without alerting"}
def healthcare_emr_patterns_anti_missing_audit_trail_decision(clean: bool) -> dict:
    """Decide the healthcare_emr_patterns anti-missing_audit_trail decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: clinical data modification without an audit trail"}
    return {"clean": False, "reason": "anti-pattern present: clinical data modification without an audit trail"}
def healthcare_emr_patterns_anti_dismissable_red_flags_decision(clean: bool) -> dict:
    """Decide the healthcare_emr_patterns anti-dismissable_red_flags decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: red-flag/critical alerts that are dismissable"}
    return {"clean": False, "reason": "anti-pattern present: red-flag/critical alerts that are dismissable"}
def healthcare_emr_patterns_anti_tab_switching_encounter_decision(clean: bool) -> dict:
    """Decide the healthcare_emr_patterns anti-tab_switching_encounter decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: encounter flow split across tabs instead of one page"}
    return {"clean": False, "reason": "anti-pattern present: encounter flow split across tabs instead of one page"}
def healthcare_emr_patterns_anti_unlocked_encounters_decision(clean: bool) -> dict:
    """Decide the healthcare_emr_patterns anti-unlocked_encounters decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: signed encounters that can still be edited"}
    return {"clean": False, "reason": "anti-pattern present: signed encounters that can still be edited"}
def healthcare_emr_patterns_anti_low_contrast_ui_decision(clean: bool) -> dict:
    """Decide the healthcare_emr_patterns anti-low_contrast_ui decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: clinical UI without WCAG AA contrast consideration"}
    return {"clean": False, "reason": "anti-pattern present: clinical UI without WCAG AA contrast consideration"}


@dataclass(frozen=True)
class HealthcareEmrReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_healthcare_emr_code(code: str) -> HealthcareEmrReview:
    area = classify_pattern_area(code)
    return HealthcareEmrReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: HealthcareEmrReview) -> str:
    lines = ["# Healthcare EMR Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
