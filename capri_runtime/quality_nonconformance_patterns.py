"""Quality Nonconformance patterns core (S723).

Deterministic, stdlib-only model of ECC's `quality-nonconformance` skill: Quality control and non-conformance management for regulated manufacturing covering NCR lifecycle, root cause analysis, CAPA, SPC, inspection, and supplier quality The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (symptom_rca, retrain_only, capa_verification_only, common_cause_adjustment, coc_reliance, skip_lot_unqualified);
* ``QualityNonconformanceReview`` / ``review_quality_nonconformance_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_NCR", "AREA_RCA", "AREA_CAPA", "AREA_SPC", "AREA_INSPECTION", "AREA_SUPPLIER",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "QualityNonconformanceReview", "review_quality_nonconformance_code", "format_review",
]

AREA_NCR = "ncr_lifecycle"
AREA_RCA = "root_cause_analysis"
AREA_CAPA = "capa_system"
AREA_SPC = "spc_interpretation"
AREA_INSPECTION = "inspection_plans"
AREA_SUPPLIER = "supplier_quality"

PATTERN_AREAS: Dict[str, str] = {
    AREA_NCR: 'NCR lifecycle: identification, documentation, quarantine, investigation, and disposition',
    AREA_RCA: 'Root cause analysis: 5-Whys, Ishikawa, fault tree, and 8D methods',
    AREA_CAPA: 'CAPA system: initiation triggers, corrective vs preventive, verification, and closure',
    AREA_SPC: 'SPC interpretation: chart selection, capability indices, and Western Electric rules',
    AREA_INSPECTION: 'Inspection plans: AQL sampling, LTPD, skip-lot, and CoC reliance',
    AREA_SUPPLIER: 'Supplier quality: audits, scorecards, SCARs, and the approved supplier list',
}

IDIOMS: Dict[str, str] = {
    AREA_NCR: 'Quarantine nonconforming material immediately and document the full NCR lifecycle',
    AREA_RCA: 'Match the RCA method to complexity and verify each why with data',
    AREA_CAPA: 'Write specific measurable CAPAs and verify effectiveness before closure',
    AREA_SPC: 'Select the right control chart and act only on special cause signals',
    AREA_INSPECTION: 'Apply AQL sampling levels and adjust inspection frequency by performance',
    AREA_SUPPLIER: 'Issue SCARs for significant nonconformances and maintain the approved supplier list',
}

ANTI_PATTERNS: Dict[str, str] = {
    'symptom_rca': 'Root cause stopping at symptoms',
    'retrain_only': 'Corrective action limited to retraining',
    'capa_verification_only': 'CAPA closed at verification without validation',
    'common_cause_adjustment': 'Tampering with common cause variation',
    'coc_reliance': 'CoC reliance without audit verification',
    'skip_lot_unqualified': 'Skip-lot without qualification',
}

def _check_symptom_rca(code: str) -> bool:
    if not re.search(r"root\ cause\ analysis\ stopping\ at\ symptoms\ like\ operator\ error", code, re.IGNORECASE):
        return False
    return not re.search(r"\broot\ cause\ analysis\ digging\ past\ symptoms\ to\ system\ causes\b", code, re.IGNORECASE)

def _check_retrain_only(code: str) -> bool:
    if not re.search(r"corrective\ action\ limited\ to\ retraining\ the\ operator\ alone", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcorrective\ action\ addressing\ the\ system\ cause\ with\ evidence\b", code, re.IGNORECASE)

def _check_capa_verification_only(code: str) -> bool:
    if not re.search(r"capa\ closed\ at\ verification\ without\ validation\ of\ effectiveness", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcapa\ closed\ only\ after\ verification\ and\ validation\ of\ effectiveness\b", code, re.IGNORECASE)

def _check_common_cause_adjustment(code: str) -> bool:
    if not re.search(r"process\ adjusted\ for\ common\ cause\ variation\ causing\ tampering", code, re.IGNORECASE):
        return False
    return not re.search(r"\bprocess\ adjusted\ only\ for\ confirmed\ special\ cause\ signals\b", code, re.IGNORECASE)

def _check_coc_reliance(code: str) -> bool:
    if not re.search(r"certificates\ of\ conformance\ relied\ on\ without\ audit\ verification", code, re.IGNORECASE):
        return False
    return not re.search(r"\bsupplier\ inspections\ and\ audits\ performed\ before\ relying\ on\ certificates\b", code, re.IGNORECASE)

def _check_skip_lot_unqualified(code: str) -> bool:
    if not re.search(r"skip\ lot\ inspection\ applied\ without\ formal\ qualification\ criteria", code, re.IGNORECASE):
        return False
    return not re.search(r"\bskip\ lot\ inspection\ applied\ only\ after\ qualification\ criteria\ are\ met\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'symptom_rca': _check_symptom_rca,
    'retrain_only': _check_retrain_only,
    'capa_verification_only': _check_capa_verification_only,
    'common_cause_adjustment': _check_common_cause_adjustment,
    'coc_reliance': _check_coc_reliance,
    'skip_lot_unqualified': _check_skip_lot_unqualified
}

_CLASSIFY_SIGNALS = {
    AREA_NCR: ['ncr lifecycle', 'nonconformance lifecycle', 'material quarantine'],
    AREA_RCA: ['root cause analysis', 'five whys', 'fishbone diagram'],
    AREA_CAPA: ['capa system', 'corrective actions', 'capa effectiveness'],
    AREA_SPC: ['spc interpretation', 'control charts', 'capability indices'],
    AREA_INSPECTION: ['inspection plans', 'aql sampling', 'skip lot'],
    AREA_SUPPLIER: ['supplier quality', 'supplier audits', 'supplier scorecards'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_NCR, AREA_RCA, AREA_CAPA, AREA_SPC, AREA_INSPECTION, AREA_SUPPLIER):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_NCR


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_NCR])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class QualityNonconformanceReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_quality_nonconformance_code(code: str) -> QualityNonconformanceReview:
    area = classify_pattern_area(code)
    return QualityNonconformanceReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: QualityNonconformanceReview) -> str:
    lines = ["# Quality Nonconformance Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
