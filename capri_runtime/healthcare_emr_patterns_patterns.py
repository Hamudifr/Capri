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
]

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
