"""HIPAA compliance patterns core (S461).

Deterministic, stdlib-only model of ECC's `hipaa-compliance` skill: the
HIPAA-specific entrypoint for US healthcare privacy and security. It
layers HIPAA decision gates (is it PHI? covered entity/BAA? minimum
necessary? auditable?) on top of the broader healthcare-phi-compliance
skill. The adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> HIPAA area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended guardrail;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (PHI in logs/analytics, PHI in URLs/storage, missing
  BAA, no minimum-necessary scope, no audit, third-party tool without
  BAA);
* ``HipaaComplianceReview`` / ``review_hipaa_compliance_code(code)`` ->
  a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_IDENTIFY", "AREA_ENTITY", "AREA_BAA", "AREA_MINIMUM", "AREA_AUDIT",
    "AREA_GUARDRAILS", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "HipaaComplianceReview", "review_hipaa_compliance_code",
    "format_review",
"hipaa_compliance_patterns_phi_identification_decision", "hipaa_compliance_patterns_covered_entity_decision", "hipaa_compliance_patterns_business_associate_decision", "hipaa_compliance_patterns_minimum_necessary_decision", "hipaa_compliance_patterns_auditability_decision", "hipaa_compliance_patterns_guardrails_decision", "hipaa_compliance_patterns_anti_phi_in_logs_analytics_decision", "hipaa_compliance_patterns_anti_phi_in_urls_storage_decision", "hipaa_compliance_patterns_anti_missing_baa_decision", "hipaa_compliance_patterns_anti_no_minimum_necessary_decision", "hipaa_compliance_patterns_anti_no_audit_decision", "hipaa_compliance_patterns_anti_third_party_without_baa_decision", ]

AREA_IDENTIFY = "phi_identification"
AREA_ENTITY = "covered_entity"
AREA_BAA = "business_associate"
AREA_MINIMUM = "minimum_necessary"
AREA_AUDIT = "auditability"
AREA_GUARDRAILS = "guardrails"

PATTERN_AREAS: Dict[str, str] = {
    AREA_IDENTIFY: "Is the data PHI? Identification of protected health information",
    AREA_ENTITY: "Covered entity / business associate determination",
    AREA_BAA: "Business Associate Agreement (BAA) status for vendors/providers",
    AREA_MINIMUM: "Minimum-necessary access scoping",
    AREA_AUDIT: "Read/write/export auditability of PHI events",
    AREA_GUARDRAILS: "HIPAA-specific guardrails for data movement",
}

IDIOMS: Dict[str, str] = {
    AREA_IDENTIFY: "Determine whether the data is PHI before any handling",
    AREA_ENTITY: "Classify the actor as a covered entity or business associate",
    AREA_BAA: "Require a BAA before any vendor/model provider touches PHI",
    AREA_MINIMUM: "Scope access to the smallest PHI slice needed for the task",
    AREA_AUDIT: "Make every PHI read, write, and export auditable",
    AREA_GUARDRAILS: "Apply HIPAA guardrails to logs, URLs, storage, and prompts",
}


def _phi_in_logs_analytics(code: str) -> bool:
    return bool(re.search(r"(?i)(log|analytics|crash|track|telemetry|monitor)", code)) and bool(
        re.search(r"(?i)\b(phi|patient|mrn|ssn|diagnosis|health)\b", code)
    )


def _phi_in_urls_storage(code: str) -> bool:
    return bool(re.search(r"(?i)(url|query|localStorage|sessionStorage|cookie|screenshot|payload)", code)) and bool(
        re.search(r"(?i)\b(phi|patient|mrn|ssn|name|dob)\b", code)
    )


def _missing_baa(code: str) -> bool:
    return bool(re.search(r"(?i)(vendor|saas|provider|llm|third.party|model|analytics|support|observability)", code)) and bool(
        re.search(r"(?i)(phi|patient|data|transmit|send|process)", code)
    ) and not bool(re.search(r"(?i)(baa|business.associate|signed.?baa)", code))


def _no_minimum_necessary(code: str) -> bool:
    return bool(re.search(r"(?i)(access|query|fetch|select|return)", code)) and bool(
        re.search(r"(?i)\b(phi|patient|record|all|everything|full)\b", code)
    ) and not bool(re.search(r"(?i)(minimum.?necessary|least.?privilege|smallest|scoped|slice)", code))


def _no_audit(code: str) -> bool:
    return bool(re.search(r"(?i)(read|write|export|update|delete|access)", code)) and bool(
        re.search(r"(?i)(phi|patient|record)", code)
    ) and not bool(re.search(r"(?i)(audit|logged|logged|traceable)", code))


def _third_party_without_baa(code: str) -> bool:
    return bool(re.search(r"(?i)(send|transmit|forward|push|share).*?(to|into|via)", code, re.DOTALL)) and bool(
        re.search(r"(?i)(analytics|support|llm|model|saas|vendor|observability)", code)
    ) and not bool(re.search(r"(?i)(baa|approved|redact|non.phi)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "phi_in_logs_analytics": "PHI placed in logs, analytics, or crash reports",
    "phi_in_urls_storage": "PHI exposed in URLs, storage, or copied payloads",
    "missing_baa": "vendor/model provider touching PHI without a BAA",
    "no_minimum_necessary": "PHI access not scoped to the minimum necessary",
    "no_audit": "PHI read/write/export events not auditable",
    "third_party_without_baa": "PHI sent to a third-party tool without BAA/redaction",
}
_ANTI_CHECKS = {
    "phi_in_logs_analytics": _phi_in_logs_analytics,
    "phi_in_urls_storage": _phi_in_urls_storage,
    "missing_baa": _missing_baa,
    "no_minimum_necessary": _no_minimum_necessary,
    "no_audit": _no_audit,
    "third_party_without_baa": _third_party_without_baa,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_IDENTIFY: ("is this ph", "phi identification", "identify phi", "is the data phi"),
        AREA_ENTITY: ("covered entity", "business associate", "covered entity or", "entity type"),
        AREA_BAA: ("baa", "business associate agreement", "vendor baa"),
        AREA_MINIMUM: ("minimum necessary", "minimum-necessary", "least privilege"),
        AREA_AUDIT: ("auditable", "audit", "read/write/export", "auditable?"),
        AREA_GUARDRAILS: ("guardrail", "hipaa guardrail", "data movement", "guardrails"),
    }
    for area in (AREA_IDENTIFY, AREA_BAA, AREA_ENTITY, AREA_MINIMUM, AREA_AUDIT, AREA_GUARDRAILS):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_IDENTIFY


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_IDENTIFY])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def hipaa_compliance_patterns_phi_identification_decision(ok: bool) -> dict:
    """Decide the phi_identification decision.

    Grounded in the hipaa_compliance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"phi_identification": bool, "reason": str}``.
    """
    if ok:
        return {"phi_identification": True, "reason": "Determine whether the data is PHI before any handling"}
    return {"phi_identification": False, "reason": "the phi_identification idiom is not satisfied"}
def hipaa_compliance_patterns_covered_entity_decision(ok: bool) -> dict:
    """Decide the covered_entity decision.

    Grounded in the hipaa_compliance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"covered_entity": bool, "reason": str}``.
    """
    if ok:
        return {"covered_entity": True, "reason": "Classify the actor as a covered entity or business associate"}
    return {"covered_entity": False, "reason": "the covered_entity idiom is not satisfied"}
def hipaa_compliance_patterns_business_associate_decision(ok: bool) -> dict:
    """Decide the business_associate decision.

    Grounded in the hipaa_compliance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"business_associate": bool, "reason": str}``.
    """
    if ok:
        return {"business_associate": True, "reason": "Require a BAA before any vendor/model provider touches PHI"}
    return {"business_associate": False, "reason": "the business_associate idiom is not satisfied"}
def hipaa_compliance_patterns_minimum_necessary_decision(ok: bool) -> dict:
    """Decide the minimum_necessary decision.

    Grounded in the hipaa_compliance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"minimum_necessary": bool, "reason": str}``.
    """
    if ok:
        return {"minimum_necessary": True, "reason": "Scope access to the smallest PHI slice needed for the task"}
    return {"minimum_necessary": False, "reason": "the minimum_necessary idiom is not satisfied"}
def hipaa_compliance_patterns_auditability_decision(ok: bool) -> dict:
    """Decide the auditability decision.

    Grounded in the hipaa_compliance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"auditability": bool, "reason": str}``.
    """
    if ok:
        return {"auditability": True, "reason": "Make every PHI read, write, and export auditable"}
    return {"auditability": False, "reason": "the auditability idiom is not satisfied"}
def hipaa_compliance_patterns_guardrails_decision(ok: bool) -> dict:
    """Decide the guardrails decision.

    Grounded in the hipaa_compliance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"guardrails": bool, "reason": str}``.
    """
    if ok:
        return {"guardrails": True, "reason": "Apply HIPAA guardrails to logs, URLs, storage, and prompts"}
    return {"guardrails": False, "reason": "the guardrails idiom is not satisfied"}
def hipaa_compliance_patterns_anti_phi_in_logs_analytics_decision(clean: bool) -> dict:
    """Decide the hipaa_compliance_patterns anti-phi_in_logs_analytics decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: PHI placed in logs, analytics, or crash reports"}
    return {"clean": False, "reason": "anti-pattern present: PHI placed in logs, analytics, or crash reports"}
def hipaa_compliance_patterns_anti_phi_in_urls_storage_decision(clean: bool) -> dict:
    """Decide the hipaa_compliance_patterns anti-phi_in_urls_storage decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: PHI exposed in URLs, storage, or copied payloads"}
    return {"clean": False, "reason": "anti-pattern present: PHI exposed in URLs, storage, or copied payloads"}
def hipaa_compliance_patterns_anti_missing_baa_decision(clean: bool) -> dict:
    """Decide the hipaa_compliance_patterns anti-missing_baa decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: vendor/model provider touching PHI without a BAA"}
    return {"clean": False, "reason": "anti-pattern present: vendor/model provider touching PHI without a BAA"}
def hipaa_compliance_patterns_anti_no_minimum_necessary_decision(clean: bool) -> dict:
    """Decide the hipaa_compliance_patterns anti-no_minimum_necessary decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: PHI access not scoped to the minimum necessary"}
    return {"clean": False, "reason": "anti-pattern present: PHI access not scoped to the minimum necessary"}
def hipaa_compliance_patterns_anti_no_audit_decision(clean: bool) -> dict:
    """Decide the hipaa_compliance_patterns anti-no_audit decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: PHI read/write/export events not auditable"}
    return {"clean": False, "reason": "anti-pattern present: PHI read/write/export events not auditable"}
def hipaa_compliance_patterns_anti_third_party_without_baa_decision(clean: bool) -> dict:
    """Decide the hipaa_compliance_patterns anti-third_party_without_baa decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: PHI sent to a third-party tool without BAA/redaction"}
    return {"clean": False, "reason": "anti-pattern present: PHI sent to a third-party tool without BAA/redaction"}


@dataclass(frozen=True)
class HipaaComplianceReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_hipaa_compliance_code(code: str) -> HipaaComplianceReview:
    area = classify_pattern_area(code)
    return HipaaComplianceReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: HipaaComplianceReview) -> str:
    lines = ["# HIPAA Compliance Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
