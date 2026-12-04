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
"production_audit_patterns_release_surface_decision", "production_audit_patterns_security_auth_decision", "production_audit_patterns_data_integrity_decision", "production_audit_patterns_payments_webhooks_decision", "production_audit_patterns_operations_readiness_decision", "production_audit_patterns_scoring_bands_decision", "production_audit_patterns_anti_remote_scanner_default_decision", "production_audit_patterns_anti_data_upload_decision", "production_audit_patterns_anti_score_without_evidence_decision", "production_audit_patterns_anti_green_ci_assumed_decision", "production_audit_patterns_anti_generic_ending_decision", "production_audit_patterns_anti_unverified_webhook_decision", ]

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


def production_audit_patterns_release_surface_decision(ok: bool) -> dict:
    """Decide the release_surface decision.

    Grounded in the production_audit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"release_surface": bool, "reason": str}``.
    """
    if ok:
        return {"release_surface": True, "reason": "Establish the release surface and gather local evidence before scoring"}
    return {"release_surface": False, "reason": "the release_surface idiom is not satisfied"}
def production_audit_patterns_security_auth_decision(ok: bool) -> dict:
    """Decide the security_auth decision.

    Grounded in the production_audit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"security_auth": bool, "reason": str}``.
    """
    if ok:
        return {"security_auth": True, "reason": "Enforce auth server-side and keep secrets out of bundles and logs"}
    return {"security_auth": False, "reason": "the security_auth idiom is not satisfied"}
def production_audit_patterns_data_integrity_decision(ok: bool) -> dict:
    """Decide the data_integrity decision.

    Grounded in the production_audit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"data_integrity": bool, "reason": str}``.
    """
    if ok:
        return {"data_integrity": True, "reason": "Stage destructive migrations safely and make writes and webhooks idempotent"}
    return {"data_integrity": False, "reason": "the data_integrity idiom is not satisfied"}
def production_audit_patterns_payments_webhooks_decision(ok: bool) -> dict:
    """Decide the payments_webhooks decision.

    Grounded in the production_audit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"payments_webhooks": bool, "reason": str}``.
    """
    if ok:
        return {"payments_webhooks": True, "reason": "Verify webhook signatures before parsing and separate test and live credentials"}
    return {"payments_webhooks": False, "reason": "the payments_webhooks idiom is not satisfied"}
def production_audit_patterns_operations_readiness_decision(ok: bool) -> dict:
    """Decide the operations_readiness decision.

    Grounded in the production_audit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"operations_readiness": bool, "reason": str}``.
    """
    if ok:
        return {"operations_readiness": True, "reason": "Prove clean-checkout startup and document deploy rollback and incident paths"}
    return {"operations_readiness": False, "reason": "the operations_readiness idiom is not satisfied"}
def production_audit_patterns_scoring_bands_decision(ok: bool) -> dict:
    """Decide the scoring_bands decision.

    Grounded in the production_audit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"scoring_bands": bool, "reason": str}``.
    """
    if ok:
        return {"scoring_bands": True, "reason": "Score to force prioritization and cap the score when blockers exist"}
    return {"scoring_bands": False, "reason": "the scoring_bands idiom is not satisfied"}
def production_audit_patterns_anti_remote_scanner_default_decision(clean: bool) -> dict:
    """Decide the production_audit_patterns anti-remote_scanner_default decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Unpinned remote scanner as default audit path"}
    return {"clean": False, "reason": "anti-pattern present: Unpinned remote scanner as default audit path"}
def production_audit_patterns_anti_data_upload_decision(clean: bool) -> dict:
    """Decide the production_audit_patterns anti-data_upload decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Uploading repo data without approval"}
    return {"clean": False, "reason": "anti-pattern present: Uploading repo data without approval"}
def production_audit_patterns_anti_score_without_evidence_decision(clean: bool) -> dict:
    """Decide the production_audit_patterns anti-score_without_evidence decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Score without naming evidence"}
    return {"clean": False, "reason": "anti-pattern present: Score without naming evidence"}
def production_audit_patterns_anti_green_ci_assumed_decision(clean: bool) -> dict:
    """Decide the production_audit_patterns anti-green_ci_assumed decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Green CI treated as production readiness"}
    return {"clean": False, "reason": "anti-pattern present: Green CI treated as production readiness"}
def production_audit_patterns_anti_generic_ending_decision(clean: bool) -> dict:
    """Decide the production_audit_patterns anti-generic_ending decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Generic closing without next action"}
    return {"clean": False, "reason": "anti-pattern present: Generic closing without next action"}
def production_audit_patterns_anti_unverified_webhook_decision(clean: bool) -> dict:
    """Decide the production_audit_patterns anti-unverified_webhook decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Webhooks parsed without signature verification"}
    return {"clean": False, "reason": "anti-pattern present: Webhooks parsed without signature verification"}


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
