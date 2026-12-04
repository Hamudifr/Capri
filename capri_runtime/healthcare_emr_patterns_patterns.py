"""Healthcare EMR Patterns patterns core (S689).

Deterministic, stdlib-only model of ECC's `healthcare-emr-patterns` skill: EMR/EHR development patterns for clinical safety, encounter workflows, prescription generation, CDSS integration, and accessible data entry The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (localstorage_clinical, silent_failures, dismissable_critical, tab_fragmentation, edit_signed, no_audit);
* ``HealthcareEMRPatternsReview`` / ``review_healthcare_emr_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_SAFETY", "AREA_ENCOUNTERS", "AREA_PRESCRIPTIONS", "AREA_CDSS", "AREA_UI", "AREA_AUDIT",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "HealthcareEMRPatternsReview", "review_healthcare_emr_patterns_code", "format_review",
"healthcare_emr_patterns_patterns_clinical_safety_decision", "healthcare_emr_patterns_patterns_encounter_workflows_decision", "healthcare_emr_patterns_patterns_prescription_generation_decision", "healthcare_emr_patterns_patterns_cdss_integration_decision", "healthcare_emr_patterns_patterns_data_entry_ui_decision", "healthcare_emr_patterns_patterns_audit_trail_decision", "healthcare_emr_patterns_patterns_anti_localstorage_clinical_decision", "healthcare_emr_patterns_patterns_anti_silent_failures_decision", "healthcare_emr_patterns_patterns_anti_dismissable_critical_decision", "healthcare_emr_patterns_patterns_anti_tab_fragmentation_decision", "healthcare_emr_patterns_patterns_anti_edit_signed_decision", "healthcare_emr_patterns_patterns_anti_no_audit_decision", ]

AREA_SAFETY = "clinical_safety"
AREA_ENCOUNTERS = "encounter_workflows"
AREA_PRESCRIPTIONS = "prescription_generation"
AREA_CDSS = "cdss_integration"
AREA_UI = "data_entry_ui"
AREA_AUDIT = "audit_trail"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SAFETY: 'Clinical safety: safety-first design, error prevention, and clinical guardrails',
    AREA_ENCOUNTERS: 'Encounter workflows: structured encounter flows, single-page encounters, and workflow integrity',
    AREA_PRESCRIPTIONS: 'Prescription generation: e-prescribing, dose validation, and prescription safety',
    AREA_CDSS: 'CDSS integration: embed decision support, show alerts in context',
    AREA_UI: 'Data entry UI: accessible, keyboard-first, and error-tolerant clinical data entry',
    AREA_AUDIT: 'Audit trail: log every clinical data access, edit, and view',
}

IDIOMS: Dict[str, str] = {
    AREA_SAFETY: 'Design for clinical safety with guardrails and error prevention',
    AREA_ENCOUNTERS: 'Use structured single-page encounter workflows',
    AREA_PRESCRIPTIONS: 'Generate prescriptions with dose validation',
    AREA_CDSS: 'Embed CDSS alerts in the clinical workflow',
    AREA_UI: 'Build accessible keyboard-first clinical data entry',
    AREA_AUDIT: 'Log every clinical data access and edit in the audit trail',
}

ANTI_PATTERNS: Dict[str, str] = {
    'localstorage_clinical': 'Store clinical data in browser localStorage',
    'silent_failures': 'Silent failures in drug interaction checking',
    'dismissable_critical': 'Dismissable toasts for critical clinical alerts',
    'tab_fragmentation': 'Tab-based encounter UIs that fragment workflow',
    'edit_signed': 'Allow edits to signed or locked encounters',
    'no_audit': 'Display clinical data without audit trail',
}

def _check_localstorage_clinical(code: str) -> bool:
    if not re.search(r"clinical\ data\ stored\ in\ browser\ localstorage", code, re.IGNORECASE):
        return False
    return not re.search(r"\bclinical\ data\ stored\ in\ secure\ server-side\ systems\b", code, re.IGNORECASE)

def _check_silent_failures(code: str) -> bool:
    if not re.search(r"drug\ interaction\ checking\ failures\ silently\ ignored", code, re.IGNORECASE):
        return False
    return not re.search(r"\bdrug\ interaction\ failures\ surfaced\ loudly\b", code, re.IGNORECASE)

def _check_dismissable_critical(code: str) -> bool:
    if not re.search(r"critical\ clinical\ alerts\ shown\ as\ dismissable\ toasts", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcritical\ clinical\ alerts\ blocking\ until\ acknowledged\b", code, re.IGNORECASE)

def _check_tab_fragmentation(code: str) -> bool:
    if not re.search(r"tab-based\ encounter\ uis\ fragmenting\ the\ clinical\ workflow", code, re.IGNORECASE):
        return False
    return not re.search(r"\bsingle-page\ encounter\ workflows\ preserving\ context\b", code, re.IGNORECASE)

def _check_edit_signed(code: str) -> bool:
    if not re.search(r"edits\ allowed\ on\ signed\ or\ locked\ encounters", code, re.IGNORECASE):
        return False
    return not re.search(r"\bsigned\ encounters\ locked\ against\ further\ edits\b", code, re.IGNORECASE)

def _check_no_audit(code: str) -> bool:
    if not re.search(r"clinical\ data\ displayed\ without\ an\ audit\ trail", code, re.IGNORECASE):
        return False
    return not re.search(r"\bevery\ clinical\ data\ access\ logged\ in\ the\ audit\ trail\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'localstorage_clinical': _check_localstorage_clinical,
    'silent_failures': _check_silent_failures,
    'dismissable_critical': _check_dismissable_critical,
    'tab_fragmentation': _check_tab_fragmentation,
    'edit_signed': _check_edit_signed,
    'no_audit': _check_no_audit
}

_CLASSIFY_SIGNALS = {
    AREA_SAFETY: ['clinical safety', 'safety-first', 'error prevention', 'clinical guardrails'],
    AREA_ENCOUNTERS: ['encounter workflows', 'structured encounters', 'single-page', 'workflow integrity'],
    AREA_PRESCRIPTIONS: ['prescription generation', 'e-prescribing', 'dose validation', 'prescription safety'],
    AREA_CDSS: ['cdss integration', 'embed decision', 'alerts in context', 'clinical workflow'],
    AREA_UI: ['data entry ui', 'accessible', 'keyboard-first', 'error-tolerant'],
    AREA_AUDIT: ['audit trail', 'log every', 'clinical data access', 'audit log'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_SAFETY, AREA_ENCOUNTERS, AREA_PRESCRIPTIONS, AREA_CDSS, AREA_UI, AREA_AUDIT):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_SAFETY


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SAFETY])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def healthcare_emr_patterns_patterns_clinical_safety_decision(ok: bool) -> dict:
    """Decide the clinical_safety decision.

    Grounded in the healthcare_emr_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"clinical_safety": bool, "reason": str}``.
    """
    if ok:
        return {"clinical_safety": True, "reason": "Design for clinical safety with guardrails and error prevention"}
    return {"clinical_safety": False, "reason": "the clinical_safety idiom is not satisfied"}
def healthcare_emr_patterns_patterns_encounter_workflows_decision(ok: bool) -> dict:
    """Decide the encounter_workflows decision.

    Grounded in the healthcare_emr_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"encounter_workflows": bool, "reason": str}``.
    """
    if ok:
        return {"encounter_workflows": True, "reason": "Use structured single-page encounter workflows"}
    return {"encounter_workflows": False, "reason": "the encounter_workflows idiom is not satisfied"}
def healthcare_emr_patterns_patterns_prescription_generation_decision(ok: bool) -> dict:
    """Decide the prescription_generation decision.

    Grounded in the healthcare_emr_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"prescription_generation": bool, "reason": str}``.
    """
    if ok:
        return {"prescription_generation": True, "reason": "Generate prescriptions with dose validation"}
    return {"prescription_generation": False, "reason": "the prescription_generation idiom is not satisfied"}
def healthcare_emr_patterns_patterns_cdss_integration_decision(ok: bool) -> dict:
    """Decide the cdss_integration decision.

    Grounded in the healthcare_emr_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"cdss_integration": bool, "reason": str}``.
    """
    if ok:
        return {"cdss_integration": True, "reason": "Embed CDSS alerts in the clinical workflow"}
    return {"cdss_integration": False, "reason": "the cdss_integration idiom is not satisfied"}
def healthcare_emr_patterns_patterns_data_entry_ui_decision(ok: bool) -> dict:
    """Decide the data_entry_ui decision.

    Grounded in the healthcare_emr_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"data_entry_ui": bool, "reason": str}``.
    """
    if ok:
        return {"data_entry_ui": True, "reason": "Build accessible keyboard-first clinical data entry"}
    return {"data_entry_ui": False, "reason": "the data_entry_ui idiom is not satisfied"}
def healthcare_emr_patterns_patterns_audit_trail_decision(ok: bool) -> dict:
    """Decide the audit_trail decision.

    Grounded in the healthcare_emr_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"audit_trail": bool, "reason": str}``.
    """
    if ok:
        return {"audit_trail": True, "reason": "Log every clinical data access and edit in the audit trail"}
    return {"audit_trail": False, "reason": "the audit_trail idiom is not satisfied"}
def healthcare_emr_patterns_patterns_anti_localstorage_clinical_decision(clean: bool) -> dict:
    """Decide the healthcare_emr_patterns_patterns anti-localstorage_clinical decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Store clinical data in browser localStorage"}
    return {"clean": False, "reason": "anti-pattern present: Store clinical data in browser localStorage"}
def healthcare_emr_patterns_patterns_anti_silent_failures_decision(clean: bool) -> dict:
    """Decide the healthcare_emr_patterns_patterns anti-silent_failures decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Silent failures in drug interaction checking"}
    return {"clean": False, "reason": "anti-pattern present: Silent failures in drug interaction checking"}
def healthcare_emr_patterns_patterns_anti_dismissable_critical_decision(clean: bool) -> dict:
    """Decide the healthcare_emr_patterns_patterns anti-dismissable_critical decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Dismissable toasts for critical clinical alerts"}
    return {"clean": False, "reason": "anti-pattern present: Dismissable toasts for critical clinical alerts"}
def healthcare_emr_patterns_patterns_anti_tab_fragmentation_decision(clean: bool) -> dict:
    """Decide the healthcare_emr_patterns_patterns anti-tab_fragmentation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Tab-based encounter UIs that fragment workflow"}
    return {"clean": False, "reason": "anti-pattern present: Tab-based encounter UIs that fragment workflow"}
def healthcare_emr_patterns_patterns_anti_edit_signed_decision(clean: bool) -> dict:
    """Decide the healthcare_emr_patterns_patterns anti-edit_signed decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Allow edits to signed or locked encounters"}
    return {"clean": False, "reason": "anti-pattern present: Allow edits to signed or locked encounters"}
def healthcare_emr_patterns_patterns_anti_no_audit_decision(clean: bool) -> dict:
    """Decide the healthcare_emr_patterns_patterns anti-no_audit decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Display clinical data without audit trail"}
    return {"clean": False, "reason": "anti-pattern present: Display clinical data without audit trail"}


@dataclass(frozen=True)
class HealthcareEMRPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_healthcare_emr_patterns_code(code: str) -> HealthcareEMRPatternsReview:
    area = classify_pattern_area(code)
    return HealthcareEMRPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: HealthcareEMRPatternsReview) -> str:
    lines = ["# Healthcare EMR Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
