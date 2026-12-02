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
]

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
