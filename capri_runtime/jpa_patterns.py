"""JPA/Hibernate patterns core (S411).

Deterministic, stdlib-only model of ECC's `jpa-patterns` skill: JPA and
Hibernate patterns for entity design, relationships, query optimization,
transactions, auditing, indexing, pagination, and connection pooling in
Spring Boot. The skill ships Java examples; the adoptable deterministic
core is the **classification, idiom selection, anti-pattern detection,
and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the pattern
  area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (EAGER on collections, N+1 without fetch join,
  SELECT * instead of projection, missing @Transactional on writes,
  read paths without readOnly, Hibernate auto DDL in production,
  missing indexes on common filters);
* ``JpaReview`` / ``review_jpa_code(code)`` -> a deterministic review
  combining area classification, detected anti-patterns, and idiom
  recommendations;
* ``format_review(review)`` -> render the review report.

The JPA/Hibernate runtime is external; classification and detection are
fully deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_ENTITY", "AREA_RELATIONS", "AREA_REPOSITORY", "AREA_TRANSACTIONS",
    "AREA_PAGINATION", "AREA_INDEXING", "AREA_POOLING",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "JpaReview", "review_jpa_code", "format_review",
"jpa_patterns_entity_design_decision", "jpa_patterns_relationships_decision", "jpa_patterns_repository_decision", "jpa_patterns_transactions_decision", "jpa_patterns_pagination_decision", "jpa_patterns_indexing_performance_decision", "jpa_patterns_pooling_caching_decision", "jpa_patterns_anti_eager_collection_decision", "jpa_patterns_anti_n_plus_one_decision", "jpa_patterns_anti_select_star_decision", "jpa_patterns_anti_missing_transactional_decision", "jpa_patterns_anti_missing_readonly_read_decision", "jpa_patterns_anti_auto_ddl_production_decision", "jpa_patterns_anti_missing_index_decision", ]

AREA_ENTITY = "entity_design"
AREA_RELATIONS = "relationships"
AREA_REPOSITORY = "repository"
AREA_TRANSACTIONS = "transactions"
AREA_PAGINATION = "pagination"
AREA_INDEXING = "indexing_performance"
AREA_POOLING = "pooling_caching"

PATTERN_AREAS: Dict[str, str] = {
    AREA_ENTITY: "entity mapping, @Entity/@Table, columns, auditing, soft deletes",
    AREA_RELATIONS: "@OneToMany, @ManyToOne, @ManyToMany, fetch strategies, N+1",
    AREA_REPOSITORY: "Spring Data repositories, JPQL, projections, custom queries",
    AREA_TRANSACTIONS: "@Transactional, propagation, readOnly, transaction boundaries",
    AREA_PAGINATION: "Pageable, Sort, cursor-like id pagination",
    AREA_INDEXING: "indexes, composite indexes, select projections, batch writes",
    AREA_POOLING: "HikariCP pooling, second-level cache, migrations",
}

# Recommended technique per area.
IDIOMS: Dict[str, str] = {
    AREA_ENTITY: "Keep entities lean with explicit @Table indexes and @EntityListeners auditing",
    AREA_RELATIONS: "Default to lazy loading and use JOIN FETCH or DTO projections to prevent N+1",
    AREA_REPOSITORY: "Use Spring Data repositories with JPQL and lightweight projections for reads",
    AREA_TRANSACTIONS: "Annotate service writes with @Transactional and read paths with readOnly = true",
    AREA_PAGINATION: "Use PageRequest with a stable Sort and cursor-like id pagination for deep pages",
    AREA_INDEXING: "Add indexes for common filters and project only needed columns; batch writes",
    AREA_POOLING: "Size the HikariCP pool for the workload and configure second-level cache cautiously",
}

# Anti-pattern -> detection predicate over code text.
def _eager_collection(code: str) -> bool:
    return bool(re.search(r"@(OneToMany|ManyToMany)\s*\([^)]*fetch\s*=\s*FetchType\.EAGER", code, re.IGNORECASE))


def _n_plus_one(code: str) -> bool:
    # A collection relationship accessed without a join fetch or projection.
    return bool(re.search(r"@(OneToMany|ManyToMany)\b", code, re.IGNORECASE)) and bool(
        re.search(r"@(OneToMany|ManyToMany)\s*\([^)]*fetch\s*=\s*FetchType\.EAGER", code, re.IGNORECASE) is None
    ) and bool(re.search(r"getPositions|getItems|getChildren|getOrders|\.get\w+\(\)\s*\.", code, re.IGNORECASE))


def _select_star(code: str) -> bool:
    return bool(re.search(r"@Query\s*\(\s*\"[^\"]*select\s+\*", code, re.IGNORECASE))


def _missing_transactional(code: str) -> bool:
    return bool(re.search(r"\.save\s*\(|\.saveAndFlush\s*\(|\.delete\s*\(|\.update\s*\(", code, re.IGNORECASE)) and bool(
        re.search(r"class\s+\w*Service|@Service", code, re.IGNORECASE)
    ) and not bool(re.search(r"@Transactional", code, re.IGNORECASE))


def _missing_readonly_read(code: str) -> bool:
    return bool(re.search(r"@Transactional\b", code, re.IGNORECASE)) and bool(
        re.search(r"findBy|findAll|getBy|query\(", code, re.IGNORECASE)
    ) and not bool(re.search(r"readOnly\s*=\s*true", code, re.IGNORECASE))


def _auto_ddl_production(code: str) -> bool:
    return bool(re.search(r"hibernate\.hbm2ddl|hbm2ddl\.auto|ddl-auto", code, re.IGNORECASE)) and bool(
        re.search(r"prod|production", code, re.IGNORECASE)
    )


def _missing_index(code: str) -> bool:
    return bool(re.search(r"@Column\s*\([^)]*(nullable\s*=\s*false|unique\s*=\s*true)[^)]*\)", code, re.IGNORECASE)) and bool(
        re.search(r"@(OneToMany|ManyToOne|ManyToMany|Column)\b", code, re.IGNORECASE)
    ) and not bool(re.search(r"@Index\b|indexes\s*=", code, re.IGNORECASE))


ANTI_PATTERNS: Dict[str, str] = {
    "eager_collection": "EAGER fetch on a collection relationship",
    "n_plus_one": "collection relationship accessed without a fetch join or projection (N+1 risk)",
    "select_star": "SELECT * in a JPQL @Query instead of a projection",
    "missing_transactional": "write method in a service without @Transactional",
    "missing_readonly_read": "@Transactional read path without readOnly = true",
    "auto_ddl_production": "Hibernate auto DDL enabled in a production profile",
    "missing_index": "filtered/unique column without a matching @Index",
}
_ANTI_CHECKS = {
    "eager_collection": _eager_collection,
    "n_plus_one": _n_plus_one,
    "select_star": _select_star,
    "missing_transactional": _missing_transactional,
    "missing_readonly_read": _missing_readonly_read,
    "auto_ddl_production": _auto_ddl_production,
    "missing_index": _missing_index,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a JPA pattern area.

    Matches keyword signals; defaults to entity_design for unrecognized
    input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_ENTITY: ("entity design", "entity", "table mapping", "column", "auditing", "soft delete", "entitylisteners"),
        AREA_RELATIONS: ("relationship", "onetomany", "manytoone", "manytomany", "fetch strategy", "n+1", "lazy loading", "join fetch"),
        AREA_REPOSITORY: ("repository", "jpql", "projection query", "custom query", "spring data", "jparepository"),
        AREA_TRANSACTIONS: ("transaction", "transactional", "propagation", "readonly", "transaction boundary"),
        AREA_PAGINATION: ("pagination", "pageable", "sort", "cursor", "page request"),
        AREA_INDEXING: ("indexing", "index", "composite index", "select projection", "batch write", "saveall", "performance"),
        AREA_POOLING: ("connection pooling", "hikaricp", "pool", "second-level cache", "second level cache", "migration", "flyway", "liquibase"),
    }
    for area in (AREA_ENTITY, AREA_RELATIONS, AREA_REPOSITORY, AREA_TRANSACTIONS,
                 AREA_PAGINATION, AREA_INDEXING, AREA_POOLING):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_ENTITY


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_ENTITY])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented JPA anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def jpa_patterns_entity_design_decision(ok: bool) -> dict:
    """Decide the entity_design decision.

    Grounded in the jpa_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"entity_design": bool, "reason": str}``.
    """
    if ok:
        return {"entity_design": True, "reason": "Keep entities lean with explicit @Table indexes and @EntityListeners auditing"}
    return {"entity_design": False, "reason": "the entity_design idiom is not satisfied"}
def jpa_patterns_relationships_decision(ok: bool) -> dict:
    """Decide the relationships decision.

    Grounded in the jpa_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"relationships": bool, "reason": str}``.
    """
    if ok:
        return {"relationships": True, "reason": "Default to lazy loading and use JOIN FETCH or DTO projections to prevent N+1"}
    return {"relationships": False, "reason": "the relationships idiom is not satisfied"}
def jpa_patterns_repository_decision(ok: bool) -> dict:
    """Decide the repository decision.

    Grounded in the jpa_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"repository": bool, "reason": str}``.
    """
    if ok:
        return {"repository": True, "reason": "Use Spring Data repositories with JPQL and lightweight projections for reads"}
    return {"repository": False, "reason": "the repository idiom is not satisfied"}
def jpa_patterns_transactions_decision(ok: bool) -> dict:
    """Decide the transactions decision.

    Grounded in the jpa_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"transactions": bool, "reason": str}``.
    """
    if ok:
        return {"transactions": True, "reason": "Annotate service writes with @Transactional and read paths with readOnly = true"}
    return {"transactions": False, "reason": "the transactions idiom is not satisfied"}
def jpa_patterns_pagination_decision(ok: bool) -> dict:
    """Decide the pagination decision.

    Grounded in the jpa_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"pagination": bool, "reason": str}``.
    """
    if ok:
        return {"pagination": True, "reason": "Use PageRequest with a stable Sort and cursor-like id pagination for deep pages"}
    return {"pagination": False, "reason": "the pagination idiom is not satisfied"}
def jpa_patterns_indexing_performance_decision(ok: bool) -> dict:
    """Decide the indexing_performance decision.

    Grounded in the jpa_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"indexing_performance": bool, "reason": str}``.
    """
    if ok:
        return {"indexing_performance": True, "reason": "Add indexes for common filters and project only needed columns; batch writes"}
    return {"indexing_performance": False, "reason": "the indexing_performance idiom is not satisfied"}
def jpa_patterns_pooling_caching_decision(ok: bool) -> dict:
    """Decide the pooling_caching decision.

    Grounded in the jpa_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"pooling_caching": bool, "reason": str}``.
    """
    if ok:
        return {"pooling_caching": True, "reason": "Size the HikariCP pool for the workload and configure second-level cache cautiously"}
    return {"pooling_caching": False, "reason": "the pooling_caching idiom is not satisfied"}
def jpa_patterns_anti_eager_collection_decision(clean: bool) -> dict:
    """Decide the jpa_patterns anti-eager_collection decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: EAGER fetch on a collection relationship"}
    return {"clean": False, "reason": "anti-pattern present: EAGER fetch on a collection relationship"}
def jpa_patterns_anti_n_plus_one_decision(clean: bool) -> dict:
    """Decide the jpa_patterns anti-n_plus_one decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: collection relationship accessed without a fetch join or projection (N+1 risk)"}
    return {"clean": False, "reason": "anti-pattern present: collection relationship accessed without a fetch join or projection (N+1 risk)"}
def jpa_patterns_anti_select_star_decision(clean: bool) -> dict:
    """Decide the jpa_patterns anti-select_star decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: SELECT * in a JPQL @Query instead of a projection"}
    return {"clean": False, "reason": "anti-pattern present: SELECT * in a JPQL @Query instead of a projection"}
def jpa_patterns_anti_missing_transactional_decision(clean: bool) -> dict:
    """Decide the jpa_patterns anti-missing_transactional decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: write method in a service without @Transactional"}
    return {"clean": False, "reason": "anti-pattern present: write method in a service without @Transactional"}
def jpa_patterns_anti_missing_readonly_read_decision(clean: bool) -> dict:
    """Decide the jpa_patterns anti-missing_readonly_read decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: @Transactional read path without readOnly = true"}
    return {"clean": False, "reason": "anti-pattern present: @Transactional read path without readOnly = true"}
def jpa_patterns_anti_auto_ddl_production_decision(clean: bool) -> dict:
    """Decide the jpa_patterns anti-auto_ddl_production decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Hibernate auto DDL enabled in a production profile"}
    return {"clean": False, "reason": "anti-pattern present: Hibernate auto DDL enabled in a production profile"}
def jpa_patterns_anti_missing_index_decision(clean: bool) -> dict:
    """Decide the jpa_patterns anti-missing_index decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: filtered/unique column without a matching @Index"}
    return {"clean": False, "reason": "anti-pattern present: filtered/unique column without a matching @Index"}


@dataclass(frozen=True)
class JpaReview:
    """A deterministic JPA code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_jpa_code(code: str) -> JpaReview:
    """Review JPA code: classify the area, detect anti-patterns,
    recommend a technique."""
    area = classify_pattern_area(code)
    return JpaReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: JpaReview) -> str:
    """Render the JPA code review report."""
    lines = ["# JPA Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
