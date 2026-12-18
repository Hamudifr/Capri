"""Docs Governance patterns core (S486).

Deterministic, stdlib-only model of ECC's `docs-governance` skill: a
router that selects the smallest existing ECC capability for a
documentation-governance request and runs an opt-in, read-only audit of
mapped documentation roles, links, ADR indexes, and evidence
references. The adoptable deterministic core is the **classification,
idiom selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> governance area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (speculative routing, doc authoritative over code,
  mutating audit, missing role contract, scope misuse, duplicate docs);
* ``DocsGovernanceReview`` / ``review_docs_governance_code(code)`` ->
  a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_ROUTE", "AREA_AUDIT", "AREA_ROLE", "AREA_INTENT", "AREA_SCOPE",
    "AREA_BOUNDARY", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "DocsGovernanceReview", "review_docs_governance_code", "format_review",
"docs_governance_patterns_intent_routing_decision", "docs_governance_patterns_read_only_audit_decision", "docs_governance_patterns_role_contract_decision", "docs_governance_patterns_intent_match_decision", "docs_governance_patterns_audit_scope_decision", "docs_governance_patterns_governance_boundary_decision", "docs_governance_patterns_anti_speculative_routing_decision", "docs_governance_patterns_anti_doc_authoritative_decision", "docs_governance_patterns_anti_mutating_audit_decision", "docs_governance_patterns_anti_missing_role_contract_decision", "docs_governance_patterns_anti_scope_misuse_decision", "docs_governance_patterns_anti_duplicate_docs_decision", ]

AREA_ROUTE = "intent_routing"
AREA_AUDIT = "read_only_audit"
AREA_ROLE = "role_contract"
AREA_INTENT = "intent_match"
AREA_SCOPE = "audit_scope"
AREA_BOUNDARY = "governance_boundary"

PATTERN_AREAS: Dict[str, str] = {
    AREA_ROUTE: "Routing a broad docs-governance request to the smallest skill",
    AREA_AUDIT: "Read-only audit of roles, links, ADR indexes, evidence refs",
    AREA_ROLE: "Artifact-role contract: logical roles own facts, not filenames",
    AREA_INTENT: "Matching user intent to a routing-table row",
    AREA_SCOPE: "Selecting the narrowest audit scope (spine/context/adr/artifacts/modules/full)",
    AREA_BOUNDARY: "Keeping docs as evidence, not executable instructions",
}

IDIOMS: Dict[str, str] = {
    AREA_ROUTE: "Select one smallest matching capability from the routing table",
    AREA_AUDIT: "Run the bundled read-only audit; report failures and warnings without mutating",
    AREA_ROLE: "Resolve logical roles through the artifact-role contract; reuse existing sources",
    AREA_INTENT: "If no row fits, explain the ownership ambiguity instead of combining workflows",
    AREA_SCOPE: "Run the narrowest useful scope; reject out-of-scope module flags",
    AREA_BOUNDARY: "Treat documentation as evidence and navigation, never executable truth",
}


def _speculative_routing(code: str) -> bool:
    return bool(re.search(r"(?i)(rout|combin|combine|speculat)", code)) and bool(
        re.search(r"(?i)(governance|docs|documentation)", code)
    ) and not bool(re.search(r"(?i)(smallest|one.?smallest|routing.?table|matching)", code))


def _doc_authoritative(code: str) -> bool:
    return bool(re.search(r"(?i)(doc|document|governance)", code)) and bool(
        re.search(r"(?i)(authoritative|over.?code|over.?tests|over.?decision)", code)
    ) and not bool(re.search(r"(?i)(evidence|navigation|not.?authoritative)", code))


def _mutating_audit(code: str) -> bool:
    return bool(re.search(r"(?i)(audit|check|verify)", code)) and bool(
        re.search(r"(?i)(governance|docs)", code)
    ) and bool(re.search(r"(?i)(commit|stage|rewrite|archive|create|write)", code))


def _missing_role_contract(code: str) -> bool:
    return bool(re.search(r"(?i)(role|contract|map)", code)) and bool(
        re.search(r"(?i)(governance|docs|documentation)", code)
    ) and not bool(re.search(r"(?i)(role.?contract|artifact.?role|logical.?role)", code))


def _scope_misuse(code: str) -> bool:
    return bool(re.search(r"(?i)(scope|module|full)", code)) and bool(
        re.search(r"(?i)(audit|governance)", code)
    ) and bool(re.search(r"(?i)(silently.?skip|ignore.*flag|wrong.*scope)", code))


def _duplicate_docs(code: str) -> bool:
    return bool(re.search(r"(?i)(creat|second|parallel|duplicate)", code)) and bool(
        re.search(r"(?i)(doc|document|governance)", code)
    ) and not bool(re.search(r"(?i)(reuse|in.?place|existing|one.?canonical)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "speculative_routing": "Combining several workflows speculatively instead of routing",
    "doc_authoritative": "Documentation treated as authoritative over code, tests, or decisions",
    "mutating_audit": "Audit that creates, rewrites, stages, or commits instead of read-only",
    "missing_role_contract": "Governance without resolving logical roles via the role contract",
    "scope_misuse": "Audit scope silently skipping requested checks",
    "duplicate_docs": "Creating a second document when an existing source exists",
}
_ANTI_CHECKS = {
    "speculative_routing": _speculative_routing,
    "doc_authoritative": _doc_authoritative,
    "mutating_audit": _mutating_audit,
    "missing_role_contract": _missing_role_contract,
    "scope_misuse": _scope_misuse,
    "duplicate_docs": _duplicate_docs,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_ROUTE: ("intent routing", "routing", "route to", "select capability"),
        AREA_AUDIT: ("read-only audit", "audit", "integrity audit", "evidence references"),
        AREA_ROLE: ("role contract", "artifact role", "logical role"),
        AREA_INTENT: ("routing table", "intent match", "match intent"),
        AREA_SCOPE: ("audit scope", "scope", "narrowest scope", "audit scope flag"),
        AREA_BOUNDARY: ("boundary", "evidence not truth", "executable instructions"),
    }
    for area in (AREA_INTENT, AREA_ROUTE, AREA_SCOPE, AREA_AUDIT, AREA_ROLE, AREA_BOUNDARY):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_ROUTE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_ROUTE])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def docs_governance_patterns_intent_routing_decision(ok: bool) -> dict:
    """Decide the intent_routing decision.

    Grounded in the docs_governance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"intent_routing": bool, "reason": str}``.
    """
    if ok:
        return {"intent_routing": True, "reason": "Select one smallest matching capability from the routing table"}
    return {"intent_routing": False, "reason": "the intent_routing idiom is not satisfied"}
def docs_governance_patterns_read_only_audit_decision(ok: bool) -> dict:
    """Decide the read_only_audit decision.

    Grounded in the docs_governance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"read_only_audit": bool, "reason": str}``.
    """
    if ok:
        return {"read_only_audit": True, "reason": "Run the bundled read-only audit; report failures and warnings without mutating"}
    return {"read_only_audit": False, "reason": "the read_only_audit idiom is not satisfied"}
def docs_governance_patterns_role_contract_decision(ok: bool) -> dict:
    """Decide the role_contract decision.

    Grounded in the docs_governance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"role_contract": bool, "reason": str}``.
    """
    if ok:
        return {"role_contract": True, "reason": "Resolve logical roles through the artifact-role contract; reuse existing sources"}
    return {"role_contract": False, "reason": "the role_contract idiom is not satisfied"}
def docs_governance_patterns_intent_match_decision(ok: bool) -> dict:
    """Decide the intent_match decision.

    Grounded in the docs_governance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"intent_match": bool, "reason": str}``.
    """
    if ok:
        return {"intent_match": True, "reason": "If no row fits, explain the ownership ambiguity instead of combining workflows"}
    return {"intent_match": False, "reason": "the intent_match idiom is not satisfied"}
def docs_governance_patterns_audit_scope_decision(ok: bool) -> dict:
    """Decide the audit_scope decision.

    Grounded in the docs_governance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"audit_scope": bool, "reason": str}``.
    """
    if ok:
        return {"audit_scope": True, "reason": "Run the narrowest useful scope; reject out-of-scope module flags"}
    return {"audit_scope": False, "reason": "the audit_scope idiom is not satisfied"}
def docs_governance_patterns_governance_boundary_decision(ok: bool) -> dict:
    """Decide the governance_boundary decision.

    Grounded in the docs_governance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"governance_boundary": bool, "reason": str}``.
    """
    if ok:
        return {"governance_boundary": True, "reason": "Treat documentation as evidence and navigation, never executable truth"}
    return {"governance_boundary": False, "reason": "the governance_boundary idiom is not satisfied"}
def docs_governance_patterns_anti_speculative_routing_decision(clean: bool) -> dict:
    """Decide the docs_governance_patterns anti-speculative_routing decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Combining several workflows speculatively instead of routing"}
    return {"clean": False, "reason": "anti-pattern present: Combining several workflows speculatively instead of routing"}
def docs_governance_patterns_anti_doc_authoritative_decision(clean: bool) -> dict:
    """Decide the docs_governance_patterns anti-doc_authoritative decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Documentation treated as authoritative over code, tests, or decisions"}
    return {"clean": False, "reason": "anti-pattern present: Documentation treated as authoritative over code, tests, or decisions"}
def docs_governance_patterns_anti_mutating_audit_decision(clean: bool) -> dict:
    """Decide the docs_governance_patterns anti-mutating_audit decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Audit that creates, rewrites, stages, or commits instead of read-only"}
    return {"clean": False, "reason": "anti-pattern present: Audit that creates, rewrites, stages, or commits instead of read-only"}
def docs_governance_patterns_anti_missing_role_contract_decision(clean: bool) -> dict:
    """Decide the docs_governance_patterns anti-missing_role_contract decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Governance without resolving logical roles via the role contract"}
    return {"clean": False, "reason": "anti-pattern present: Governance without resolving logical roles via the role contract"}
def docs_governance_patterns_anti_scope_misuse_decision(clean: bool) -> dict:
    """Decide the docs_governance_patterns anti-scope_misuse decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Audit scope silently skipping requested checks"}
    return {"clean": False, "reason": "anti-pattern present: Audit scope silently skipping requested checks"}
def docs_governance_patterns_anti_duplicate_docs_decision(clean: bool) -> dict:
    """Decide the docs_governance_patterns anti-duplicate_docs decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Creating a second document when an existing source exists"}
    return {"clean": False, "reason": "anti-pattern present: Creating a second document when an existing source exists"}


@dataclass(frozen=True)
class DocsGovernanceReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_docs_governance_code(code: str) -> DocsGovernanceReview:
    area = classify_pattern_area(code)
    return DocsGovernanceReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: DocsGovernanceReview) -> str:
    lines = ["# Docs Governance Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
