"""JPA Patterns patterns core (S696).

Deterministic, stdlib-only model of ECC's `jpa-patterns` skill: JPA and Hibernate patterns for entity design, relationships, query optimization, transactions, auditing, and connection pooling in Spring Boot The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (n_plus_one, lazy_outside_session, missing_transaction, no_audit, unbounded_query, pool_misconfiguration);
* ``JPAPatternsReview`` / ``review_jpa_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_ENTITIES", "AREA_RELATIONS", "AREA_QUERIES", "AREA_TRANSACTIONS", "AREA_AUDITING", "AREA_POOLING",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "JPAPatternsReview", "review_jpa_patterns_code", "format_review",
"jpa_patterns_patterns_entity_design_decision", "jpa_patterns_patterns_relationships_decision", "jpa_patterns_patterns_query_optimization_decision", "jpa_patterns_patterns_transactions_decision", "jpa_patterns_patterns_auditing_decision", "jpa_patterns_patterns_connection_pooling_decision", "jpa_patterns_patterns_anti_n_plus_one_decision", "jpa_patterns_patterns_anti_lazy_outside_session_decision", "jpa_patterns_patterns_anti_missing_transaction_decision", "jpa_patterns_patterns_anti_no_audit_decision", "jpa_patterns_patterns_anti_unbounded_query_decision", "jpa_patterns_patterns_anti_pool_misconfiguration_decision", ]

AREA_ENTITIES = "entity_design"
AREA_RELATIONS = "relationships"
AREA_QUERIES = "query_optimization"
AREA_TRANSACTIONS = "transactions"
AREA_AUDITING = "auditing"
AREA_POOLING = "connection_pooling"

PATTERN_AREAS: Dict[str, str] = {
    AREA_ENTITIES: 'Entity design: proper entity classes, mappings, and inheritance strategies',
    AREA_RELATIONS: 'Relationships: lazy vs eager loading, mapping strategies, and cascade types',
    AREA_QUERIES: 'Query optimization: avoid N+1, use batch fetching, and optimize queries',
    AREA_TRANSACTIONS: 'Transactions: proper transaction boundaries, propagation, and isolation',
    AREA_AUDITING: 'Auditing: audit hooks, audit logging, and change tracking',
    AREA_POOLING: 'Connection pooling: pool configuration, sizing, and monitoring',
}

IDIOMS: Dict[str, str] = {
    AREA_ENTITIES: 'Design entities with proper mappings and inheritance',
    AREA_RELATIONS: 'Choose lazy or eager loading based on access patterns',
    AREA_QUERIES: 'Optimize queries and avoid the N+1 problem',
    AREA_TRANSACTIONS: 'Use proper transaction boundaries and propagation',
    AREA_AUDITING: 'Enable auditing hooks for change tracking',
    AREA_POOLING: 'Configure connection pools with proper sizing',
}

ANTI_PATTERNS: Dict[str, str] = {
    'n_plus_one': 'N+1 query problem',
    'lazy_outside_session': 'Access lazy loaded entities outside session',
    'missing_transaction': 'Missing transaction boundaries',
    'no_audit': 'Missing auditing',
    'unbounded_query': 'Unbounded queries without pagination',
    'pool_misconfiguration': 'Connection pool misconfiguration',
}

def _check_n_plus_one(code: str) -> bool:
    if not re.search(r"n\ plus\ one\ queries\ executed\ instead\ of\ batch\ fetching", code, re.IGNORECASE):
        return False
    return not re.search(r"\bqueries\ batched\ with\ fetch\ joins\ or\ batch\ fetching\b", code, re.IGNORECASE)

def _check_lazy_outside_session(code: str) -> bool:
    if not re.search(r"lazy\ loaded\ entities\ accessed\ outside\ the\ session\ context", code, re.IGNORECASE):
        return False
    return not re.search(r"\blazy\ loading\ managed\ within\ session\ bounds\ or\ eager\ loading\b", code, re.IGNORECASE)

def _check_missing_transaction(code: str) -> bool:
    if not re.search(r"database\ operations\ without\ transaction\ boundaries", code, re.IGNORECASE):
        return False
    return not re.search(r"\bdatabase\ operations\ wrapped\ in\ transaction\ boundaries\b", code, re.IGNORECASE)

def _check_no_audit(code: str) -> bool:
    if not re.search(r"entity\ changes\ not\ audited\ or\ tracked", code, re.IGNORECASE):
        return False
    return not re.search(r"\bauditing\ hooks\ enabled\ for\ entity\ change\ tracking\b", code, re.IGNORECASE)

def _check_unbounded_query(code: str) -> bool:
    if not re.search(r"unbounded\ queries\ executed\ without\ pagination\ limits", code, re.IGNORECASE):
        return False
    return not re.search(r"\bqueries\ paginated\ with\ explicit\ limits\b", code, re.IGNORECASE)

def _check_pool_misconfiguration(code: str) -> bool:
    if not re.search(r"connection\ pool\ misconfigured\ with\ incorrect\ sizing", code, re.IGNORECASE):
        return False
    return not re.search(r"\bconnection\ pool\ configured\ with\ proper\ sizing\ and\ monitoring\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'n_plus_one': _check_n_plus_one,
    'lazy_outside_session': _check_lazy_outside_session,
    'missing_transaction': _check_missing_transaction,
    'no_audit': _check_no_audit,
    'unbounded_query': _check_unbounded_query,
    'pool_misconfiguration': _check_pool_misconfiguration
}

_CLASSIFY_SIGNALS = {
    AREA_ENTITIES: ['entity design', 'entity classes', 'mappings', 'inheritance strategies'],
    AREA_RELATIONS: ['relationships', 'lazy vs eager', 'mapping strategies', 'cascade types'],
    AREA_QUERIES: ['query optimization', 'avoid n+1', 'batch fetching', 'optimize queries'],
    AREA_TRANSACTIONS: ['transactions', 'transaction boundaries', 'propagation', 'isolation'],
    AREA_AUDITING: ['auditing', 'audit hooks', 'audit logging', 'change tracking'],
    AREA_POOLING: ['connection pooling', 'pool configuration', 'pool sizing', 'pool monitoring'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_ENTITIES, AREA_RELATIONS, AREA_QUERIES, AREA_TRANSACTIONS, AREA_AUDITING, AREA_POOLING):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_ENTITIES


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_ENTITIES])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def jpa_patterns_patterns_entity_design_decision(ok: bool) -> dict:
    """Decide the entity_design decision.

    Grounded in the jpa_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"entity_design": bool, "reason": str}``.
    """
    if ok:
        return {"entity_design": True, "reason": "Design entities with proper mappings and inheritance"}
    return {"entity_design": False, "reason": "the entity_design idiom is not satisfied"}
def jpa_patterns_patterns_relationships_decision(ok: bool) -> dict:
    """Decide the relationships decision.

    Grounded in the jpa_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"relationships": bool, "reason": str}``.
    """
    if ok:
        return {"relationships": True, "reason": "Choose lazy or eager loading based on access patterns"}
    return {"relationships": False, "reason": "the relationships idiom is not satisfied"}
def jpa_patterns_patterns_query_optimization_decision(ok: bool) -> dict:
    """Decide the query_optimization decision.

    Grounded in the jpa_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"query_optimization": bool, "reason": str}``.
    """
    if ok:
        return {"query_optimization": True, "reason": "Optimize queries and avoid the N+1 problem"}
    return {"query_optimization": False, "reason": "the query_optimization idiom is not satisfied"}
def jpa_patterns_patterns_transactions_decision(ok: bool) -> dict:
    """Decide the transactions decision.

    Grounded in the jpa_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"transactions": bool, "reason": str}``.
    """
    if ok:
        return {"transactions": True, "reason": "Use proper transaction boundaries and propagation"}
    return {"transactions": False, "reason": "the transactions idiom is not satisfied"}
def jpa_patterns_patterns_auditing_decision(ok: bool) -> dict:
    """Decide the auditing decision.

    Grounded in the jpa_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"auditing": bool, "reason": str}``.
    """
    if ok:
        return {"auditing": True, "reason": "Enable auditing hooks for change tracking"}
    return {"auditing": False, "reason": "the auditing idiom is not satisfied"}
def jpa_patterns_patterns_connection_pooling_decision(ok: bool) -> dict:
    """Decide the connection_pooling decision.

    Grounded in the jpa_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"connection_pooling": bool, "reason": str}``.
    """
    if ok:
        return {"connection_pooling": True, "reason": "Configure connection pools with proper sizing"}
    return {"connection_pooling": False, "reason": "the connection_pooling idiom is not satisfied"}
def jpa_patterns_patterns_anti_n_plus_one_decision(clean: bool) -> dict:
    """Decide the jpa_patterns_patterns anti-n_plus_one decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: N+1 query problem"}
    return {"clean": False, "reason": "anti-pattern present: N+1 query problem"}
def jpa_patterns_patterns_anti_lazy_outside_session_decision(clean: bool) -> dict:
    """Decide the jpa_patterns_patterns anti-lazy_outside_session decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Access lazy loaded entities outside session"}
    return {"clean": False, "reason": "anti-pattern present: Access lazy loaded entities outside session"}
def jpa_patterns_patterns_anti_missing_transaction_decision(clean: bool) -> dict:
    """Decide the jpa_patterns_patterns anti-missing_transaction decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Missing transaction boundaries"}
    return {"clean": False, "reason": "anti-pattern present: Missing transaction boundaries"}
def jpa_patterns_patterns_anti_no_audit_decision(clean: bool) -> dict:
    """Decide the jpa_patterns_patterns anti-no_audit decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Missing auditing"}
    return {"clean": False, "reason": "anti-pattern present: Missing auditing"}
def jpa_patterns_patterns_anti_unbounded_query_decision(clean: bool) -> dict:
    """Decide the jpa_patterns_patterns anti-unbounded_query decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Unbounded queries without pagination"}
    return {"clean": False, "reason": "anti-pattern present: Unbounded queries without pagination"}
def jpa_patterns_patterns_anti_pool_misconfiguration_decision(clean: bool) -> dict:
    """Decide the jpa_patterns_patterns anti-pool_misconfiguration decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Connection pool misconfiguration"}
    return {"clean": False, "reason": "anti-pattern present: Connection pool misconfiguration"}


@dataclass(frozen=True)
class JPAPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_jpa_patterns_code(code: str) -> JPAPatternsReview:
    area = classify_pattern_area(code)
    return JPAPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: JPAPatternsReview) -> str:
    lines = ["# JPA Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
