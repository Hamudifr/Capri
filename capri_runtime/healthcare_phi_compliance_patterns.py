"""Healthcare PHI/PII compliance patterns core (S460).

Deterministic, stdlib-only model of ECC's `healthcare-phi-compliance`
skill: PHI/PII protection for healthcare applications — data
classification, row-level access control, tamper-proof audit trails,
schema tagging, and common leak vectors (logs, URLs, browser storage,
service keys). The adoptable deterministic core is the **classification,
idiom selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> compliance
  layer;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (PHI in logs, PHI in URLs, PHI in browser storage,
  service role key in client, missing RLS, missing audit trail,
  unsanitized error messages);
* ``HealthcarePhiReview`` / ``review_healthcare_phi_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_CLASSIFICATION", "AREA_ACCESS", "AREA_AUDIT", "AREA_LEAKS",
    "AREA_SCHEMA", "AREA_DEPLOY", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "HealthcarePhiReview", "review_healthcare_phi_code", "format_review",
"healthcare_phi_compliance_patterns_data_classification_decision", "healthcare_phi_compliance_patterns_access_control_decision", "healthcare_phi_compliance_patterns_audit_trail_decision", "healthcare_phi_compliance_patterns_leak_vectors_decision", "healthcare_phi_compliance_patterns_schema_tagging_decision", "healthcare_phi_compliance_patterns_deployment_checklist_decision", "healthcare_phi_compliance_patterns_anti_phi_in_logs_decision", "healthcare_phi_compliance_patterns_anti_phi_in_urls_decision", "healthcare_phi_compliance_patterns_anti_phi_in_browser_storage_decision", "healthcare_phi_compliance_patterns_anti_service_role_in_client_decision", "healthcare_phi_compliance_patterns_anti_missing_rls_decision", "healthcare_phi_compliance_patterns_anti_missing_audit_decision", "healthcare_phi_compliance_patterns_anti_unsanitized_errors_decision", ]

AREA_CLASSIFICATION = "data_classification"
AREA_ACCESS = "access_control"
AREA_AUDIT = "audit_trail"
AREA_LEAKS = "leak_vectors"
AREA_SCHEMA = "schema_tagging"
AREA_DEPLOY = "deployment_checklist"

PATTERN_AREAS: Dict[str, str] = {
    AREA_CLASSIFICATION: "PHI vs PII data classification",
    AREA_ACCESS: "Row-level security and scoped access control",
    AREA_AUDIT: "Tamper-proof, insert-only audit trails",
    AREA_LEAKS: "Common PHI leak vectors (logs, URLs, storage, keys)",
    AREA_SCHEMA: "Database schema column tagging for PHI/PII",
    AREA_DEPLOY: "Pre-deployment PHI compliance checklist",
}

IDIOMS: Dict[str, str] = {
    AREA_CLASSIFICATION: "Classify every field as PHI or PII before use",
    AREA_ACCESS: "Scope access by facility via Row-Level Security policies",
    AREA_AUDIT: "Log every PHI read/write/export as an insert-only audit entry",
    AREA_LEAKS: "Keep PHI out of logs, URLs, browser storage, and client keys",
    AREA_SCHEMA: "Tag PHI/PII columns at the schema level with comments",
    AREA_DEPLOY: "Run the deployment checklist before every release",
}


def _phi_in_logs(code: str) -> bool:
    return bool(re.search(r"(?i)(console\.log|console\.error|logger\.|log\.|logging)", code)) and bool(
        re.search(r"(?i)(patient|phi|mrn|ssn|aadhaar|diagnosis|medical)", code)
    )


def _phi_in_urls(code: str) -> bool:
    return bool(re.search(r"(?i)(req\.query|url|path|querystring|searchParams)", code)) and bool(
        re.search(r"(?i)(patient|phi|mrn|ssn|name|dob)", code)
    )


def _phi_in_browser_storage(code: str) -> bool:
    return bool(re.search(r"(?i)(localStorage|sessionStorage|document\.cookie)", code)) and bool(
        re.search(r"(?i)(patient|phi|mrn|ssn|token|auth)", code)
    )


def _service_role_in_client(code: str) -> bool:
    return bool(re.search(r"(?i)(service_role|serviceRole|role\s*=\s*['\"]?service)", code)) and bool(
        re.search(r"(?i)(client|browser|frontend|anon|publishable)", code)
    )


def _missing_rls(code: str) -> bool:
    return bool(re.search(r"(?i)(patient|phi|patients|clinic)", code)) and bool(
        re.search(r"(?i)(create\s+table|schema|table|select|query)", code)
    ) and not bool(re.search(r"(?i)(row.level|rowlevel|rls|policy)", code))


def _missing_audit(code: str) -> bool:
    return bool(re.search(r"(?i)(patient|phi|clinical|read|write|update|delete)", code)) and bool(
        re.search(r"(?i)(access|read|write|update|delete|modify)", code)
    ) and not bool(re.search(r"(?i)(audit|audit_log|audit_entry)", code))


def _unsanitized_errors(code: str) -> bool:
    return bool(re.search(r"(?i)(throw|error\s*\(|catch)", code)) and bool(
        re.search(r"(?i)(patient|phi|mrn|ssn|diagnosis)", code)
    ) and not bool(re.search(r"(?i)(redact|sanitize|opaque)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "phi_in_logs": "PHI/patient data written to logs",
    "phi_in_urls": "PHI/patient identifiers in URL parameters",
    "phi_in_browser_storage": "PHI stored in browser storage",
    "service_role_in_client": "service-role key used in client-side code",
    "missing_rls": "PHI tables without Row-Level Security",
    "missing_audit": "PHI access/modification without an audit trail",
    "unsanitized_errors": "unsanitized patient data in error messages",
}
_ANTI_CHECKS = {
    "phi_in_logs": _phi_in_logs,
    "phi_in_urls": _phi_in_urls,
    "phi_in_browser_storage": _phi_in_browser_storage,
    "service_role_in_client": _service_role_in_client,
    "missing_rls": _missing_rls,
    "missing_audit": _missing_audit,
    "unsanitized_errors": _unsanitized_errors,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_CLASSIFICATION: ("classification", "phi vs pii", "data classification", "phi/pii"),
        AREA_ACCESS: ("access control", "row-level security", "row level", "rls", "scoped access"),
        AREA_AUDIT: ("audit trail", "audit log", "tamper-proof", "insert-only"),
        AREA_LEAKS: ("leak vector", "leak", "logs, urls", "browser storage", "leak prevention"),
        AREA_SCHEMA: ("schema tagging", "schema", "column tagging", "comment on column"),
        AREA_DEPLOY: ("deployment checklist", "deployment", "pre-deployment", "checklist"),
    }
    for area in (AREA_CLASSIFICATION, AREA_ACCESS, AREA_AUDIT, AREA_LEAKS, AREA_SCHEMA, AREA_DEPLOY):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_CLASSIFICATION


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_CLASSIFICATION])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def healthcare_phi_compliance_patterns_data_classification_decision(ok: bool) -> dict:
    """Decide the data_classification decision.

    Grounded in the healthcare_phi_compliance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"data_classification": bool, "reason": str}``.
    """
    if ok:
        return {"data_classification": True, "reason": "Classify every field as PHI or PII before use"}
    return {"data_classification": False, "reason": "the data_classification idiom is not satisfied"}
def healthcare_phi_compliance_patterns_access_control_decision(ok: bool) -> dict:
    """Decide the access_control decision.

    Grounded in the healthcare_phi_compliance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"access_control": bool, "reason": str}``.
    """
    if ok:
        return {"access_control": True, "reason": "Scope access by facility via Row-Level Security policies"}
    return {"access_control": False, "reason": "the access_control idiom is not satisfied"}
def healthcare_phi_compliance_patterns_audit_trail_decision(ok: bool) -> dict:
    """Decide the audit_trail decision.

    Grounded in the healthcare_phi_compliance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"audit_trail": bool, "reason": str}``.
    """
    if ok:
        return {"audit_trail": True, "reason": "Log every PHI read/write/export as an insert-only audit entry"}
    return {"audit_trail": False, "reason": "the audit_trail idiom is not satisfied"}
def healthcare_phi_compliance_patterns_leak_vectors_decision(ok: bool) -> dict:
    """Decide the leak_vectors decision.

    Grounded in the healthcare_phi_compliance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"leak_vectors": bool, "reason": str}``.
    """
    if ok:
        return {"leak_vectors": True, "reason": "Keep PHI out of logs, URLs, browser storage, and client keys"}
    return {"leak_vectors": False, "reason": "the leak_vectors idiom is not satisfied"}
def healthcare_phi_compliance_patterns_schema_tagging_decision(ok: bool) -> dict:
    """Decide the schema_tagging decision.

    Grounded in the healthcare_phi_compliance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"schema_tagging": bool, "reason": str}``.
    """
    if ok:
        return {"schema_tagging": True, "reason": "Tag PHI/PII columns at the schema level with comments"}
    return {"schema_tagging": False, "reason": "the schema_tagging idiom is not satisfied"}
def healthcare_phi_compliance_patterns_deployment_checklist_decision(ok: bool) -> dict:
    """Decide the deployment_checklist decision.

    Grounded in the healthcare_phi_compliance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"deployment_checklist": bool, "reason": str}``.
    """
    if ok:
        return {"deployment_checklist": True, "reason": "Run the deployment checklist before every release"}
    return {"deployment_checklist": False, "reason": "the deployment_checklist idiom is not satisfied"}
def healthcare_phi_compliance_patterns_anti_phi_in_logs_decision(clean: bool) -> dict:
    """Decide the healthcare_phi_compliance_patterns anti-phi_in_logs decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: PHI/patient data written to logs"}
    return {"clean": False, "reason": "anti-pattern present: PHI/patient data written to logs"}
def healthcare_phi_compliance_patterns_anti_phi_in_urls_decision(clean: bool) -> dict:
    """Decide the healthcare_phi_compliance_patterns anti-phi_in_urls decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: PHI/patient identifiers in URL parameters"}
    return {"clean": False, "reason": "anti-pattern present: PHI/patient identifiers in URL parameters"}
def healthcare_phi_compliance_patterns_anti_phi_in_browser_storage_decision(clean: bool) -> dict:
    """Decide the healthcare_phi_compliance_patterns anti-phi_in_browser_storage decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: PHI stored in browser storage"}
    return {"clean": False, "reason": "anti-pattern present: PHI stored in browser storage"}
def healthcare_phi_compliance_patterns_anti_service_role_in_client_decision(clean: bool) -> dict:
    """Decide the healthcare_phi_compliance_patterns anti-service_role_in_client decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: service-role key used in client-side code"}
    return {"clean": False, "reason": "anti-pattern present: service-role key used in client-side code"}
def healthcare_phi_compliance_patterns_anti_missing_rls_decision(clean: bool) -> dict:
    """Decide the healthcare_phi_compliance_patterns anti-missing_rls decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: PHI tables without Row-Level Security"}
    return {"clean": False, "reason": "anti-pattern present: PHI tables without Row-Level Security"}
def healthcare_phi_compliance_patterns_anti_missing_audit_decision(clean: bool) -> dict:
    """Decide the healthcare_phi_compliance_patterns anti-missing_audit decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: PHI access/modification without an audit trail"}
    return {"clean": False, "reason": "anti-pattern present: PHI access/modification without an audit trail"}
def healthcare_phi_compliance_patterns_anti_unsanitized_errors_decision(clean: bool) -> dict:
    """Decide the healthcare_phi_compliance_patterns anti-unsanitized_errors decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: unsanitized patient data in error messages"}
    return {"clean": False, "reason": "anti-pattern present: unsanitized patient data in error messages"}


@dataclass(frozen=True)
class HealthcarePhiReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_healthcare_phi_code(code: str) -> HealthcarePhiReview:
    area = classify_pattern_area(code)
    return HealthcarePhiReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: HealthcarePhiReview) -> str:
    lines = ["# Healthcare PHI Compliance Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
