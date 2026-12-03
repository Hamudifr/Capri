"""Production Audit patterns core (S720).

Deterministic, stdlib-only model of ECC's `production-audit` skill: Local-evidence production readiness audit for shipped apps covering release surface, security, data integrity, payments, operations, and scoring The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (remote_scanner_default, data_upload, score_without_evidence, green_ci_assumed, generic_ending, unverified_webhook);
* ``ProductionAuditReview`` / ``review_production_audit_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_SURFACE", "AREA_SECURITY", "AREA_DATA", "AREA_PAYMENTS", "AREA_OPERATIONS", "AREA_SCORING",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ProductionAuditReview", "review_production_audit_code", "format_review",
]

AREA_SURFACE = "release_surface"
AREA_SECURITY = "security_auth"
AREA_DATA = "data_integrity"
AREA_PAYMENTS = "payments_webhooks"
AREA_OPERATIONS = "operations_readiness"
AREA_SCORING = "scoring_bands"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SURFACE: 'Release surface: establish what is shipping, recent changes, and the evidence base',
    AREA_SECURITY: 'Security and auth: server-side enforcement, secret handling, and AI surface defenses',
    AREA_DATA: 'Data integrity: migration safety, rollback plans, and idempotent writes',
    AREA_PAYMENTS: 'Payments and webhooks: signature verification, idempotency, and test-mode separation',
    AREA_OPERATIONS: 'Operations readiness: clean-checkout startup, env validation, health checks, and rollback paths',
    AREA_SCORING: 'Scoring bands: block, risky, caveats, and strong bands with cap rules',
}

IDIOMS: Dict[str, str] = {
    AREA_SURFACE: 'Establish the release surface and gather local evidence before scoring',
    AREA_SECURITY: 'Enforce auth server-side and keep secrets out of bundles and logs',
    AREA_DATA: 'Stage destructive migrations safely and make writes and webhooks idempotent',
    AREA_PAYMENTS: 'Verify webhook signatures before parsing and separate test and live credentials',
    AREA_OPERATIONS: 'Prove clean-checkout startup and document deploy rollback and incident paths',
    AREA_SCORING: 'Score to force prioritization and cap the score when blockers exist',
}

ANTI_PATTERNS: Dict[str, str] = {
    'remote_scanner_default': 'Unpinned remote scanner as default audit path',
    'data_upload': 'Uploading repo data without approval',
    'score_without_evidence': 'Score without naming evidence',
    'green_ci_assumed': 'Green CI treated as production readiness',
    'generic_ending': 'Generic closing without next action',
    'unverified_webhook': 'Webhooks parsed without signature verification',
}

def _check_remote_scanner_default(code: str) -> bool:
    if not re.search(r"unpinned\ remote\ scanner\ or\ package\ run\ as\ the\ default\ audit\ path", code, re.IGNORECASE):
        return False
    return not re.search(r"\blocal\ evidence\ checks\ used\ as\ the\ default\ audit\ path\b", code, re.IGNORECASE)

def _check_data_upload(code: str) -> bool:
    if not re.search(r"repository\ data\ uploaded\ to\ external\ services\ without\ explicit\ approval", code, re.IGNORECASE):
        return False
    return not re.search(r"\brepository\ data\ kept\ local\ with\ no\ external\ upload\b", code, re.IGNORECASE)

def _check_score_without_evidence(code: str) -> bool:
    if not re.search(r"score\ produced\ without\ naming\ the\ evidence\ checked", code, re.IGNORECASE):
        return False
    return not re.search(r"\bscore\ produced\ with\ the\ evidence\ checked\ named\b", code, re.IGNORECASE)

def _check_green_ci_assumed(code: str) -> bool:
    if not re.search(r"green\ ci\ treated\ as\ production\ readiness\ without\ risk\ review", code, re.IGNORECASE):
        return False
    return not re.search(r"\bci\ status\ reviewed\ alongside\ production\ risk\b", code, re.IGNORECASE)

def _check_generic_ending(code: str) -> bool:
    if not re.search(r"audit\ ending\ with\ a\ generic\ let\ me\ know\ closing", code, re.IGNORECASE):
        return False
    return not re.search(r"\baudit\ ending\ with\ a\ concrete\ next\ action\b", code, re.IGNORECASE)

def _check_unverified_webhook(code: str) -> bool:
    if not re.search(r"webhook\ payload\ parsed\ without\ signature\ verification", code, re.IGNORECASE):
        return False
    return not re.search(r"\bwebhook\ signature\ verified\ before\ parsing\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'remote_scanner_default': _check_remote_scanner_default,
    'data_upload': _check_data_upload,
    'score_without_evidence': _check_score_without_evidence,
    'green_ci_assumed': _check_green_ci_assumed,
    'generic_ending': _check_generic_ending,
    'unverified_webhook': _check_unverified_webhook
}

_CLASSIFY_SIGNALS = {
    AREA_SURFACE: ['release surface', 'shipping boundary', 'evidence base'],
    AREA_SECURITY: ['security and auth', 'auth enforcement', 'secret exposure'],
    AREA_DATA: ['data integrity', 'migration safety', 'idempotent writes'],
    AREA_PAYMENTS: ['payments webhooks', 'webhook signatures', 'webhook idempotency'],
    AREA_OPERATIONS: ['operations readiness', 'clean checkout', 'health checks'],
    AREA_SCORING: ['scoring bands', 'score capping', 'launch blockers'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_SURFACE, AREA_SECURITY, AREA_DATA, AREA_PAYMENTS, AREA_OPERATIONS, AREA_SCORING):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_SURFACE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SURFACE])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class ProductionAuditReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_production_audit_code(code: str) -> ProductionAuditReview:
    area = classify_pattern_area(code)
    return ProductionAuditReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: ProductionAuditReview) -> str:
    lines = ["# Production Audit Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
