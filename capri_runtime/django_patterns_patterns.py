"""Django Patterns patterns core (S677).

Deterministic, stdlib-only model of ECC's `django-patterns` skill: Django architecture patterns for project structure, ORM best practices, DRF serializers, service layer, caching, and production-grade apps The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (fat_views, n_plus_one_queries, missing_read_only, raw_sql_in_views, missing_transaction, cache_poisoning);
* ``DjangoPatternsReview`` / ``review_django_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_STRUCTURE", "AREA_MODELS", "AREA_QUERYSET", "AREA_SERIALIZERS", "AREA_SERVICES", "AREA_CACHING",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "DjangoPatternsReview", "review_django_patterns_code", "format_review",
"django_patterns_patterns_project_structure_decision", "django_patterns_patterns_model_design_decision", "django_patterns_patterns_queryset_optimization_decision", "django_patterns_patterns_drf_serializers_decision", "django_patterns_patterns_service_layer_decision", "django_patterns_patterns_caching_strategies_decision", "django_patterns_patterns_anti_fat_views_decision", "django_patterns_patterns_anti_n_plus_one_queries_decision", "django_patterns_patterns_anti_missing_read_only_decision", "django_patterns_patterns_anti_raw_sql_in_views_decision", "django_patterns_patterns_anti_missing_transaction_decision", "django_patterns_patterns_anti_cache_poisoning_decision", ]

AREA_STRUCTURE = "project_structure"
AREA_MODELS = "model_design"
AREA_QUERYSET = "queryset_optimization"
AREA_SERIALIZERS = "drf_serializers"
AREA_SERVICES = "service_layer"
AREA_CACHING = "caching_strategies"

PATTERN_AREAS: Dict[str, str] = {
    AREA_STRUCTURE: 'Project structure: split settings, apps layout, and modular configuration',
    AREA_MODELS: 'Model design: custom user model, field configuration, constraints, and indexes',
    AREA_QUERYSET: 'QuerySet optimization: custom QuerySet, select_related, prefetch_related, and manager methods',
    AREA_SERIALIZERS: 'DRF serializers: ModelSerializer, validation, read_only fields, and SerializerMethodField',
    AREA_SERVICES: 'Service layer: transactional business logic outside views and serializers',
    AREA_CACHING: 'Caching strategies: view caching, fragment caching, low-level cache, and QuerySet caching',
}

IDIOMS: Dict[str, str] = {
    AREA_STRUCTURE: 'Split settings into base, development, and production modules',
    AREA_MODELS: 'Configure models with proper fields, constraints, and indexes',
    AREA_QUERYSET: 'Use custom QuerySet with select_related and prefetch_related',
    AREA_SERIALIZERS: 'Use ModelSerializer with read_only_fields and validation',
    AREA_SERVICES: 'Wrap mutations in transaction.atomic service methods',
    AREA_CACHING: 'Cache at the right level with explicit timeout and cache keys',
}

ANTI_PATTERNS: Dict[str, str] = {
    'fat_views': 'Business logic in views instead of a service layer',
    'n_plus_one_queries': 'Run queries in loops instead of select_related or prefetch_related',
    'missing_read_only': 'Mutable fields in serializer without read_only',
    'raw_sql_in_views': 'Raw SQL in views instead of the ORM',
    'missing_transaction': 'Writes without transaction.atomic',
    'cache_poisoning': 'Cache unvalidated user-specific data',
}

def _check_fat_views(code: str) -> bool:
    if not re.search(r"business\ logic\ placed\ inside\ view\ functions\ instead\ of\ a\ service\ layer", code, re.IGNORECASE):
        return False
    return not re.search(r"\bbusiness\ logic\ placed\ in\ a\ service\ layer\ outside\ views\b", code, re.IGNORECASE)

def _check_n_plus_one_queries(code: str) -> bool:
    if not re.search(r"queries\ run\ in\ a\ loop\ instead\ of\ using\ select_related\ or\ prefetch_related", code, re.IGNORECASE):
        return False
    return not re.search(r"\bqueries\ batched\ with\ select_related\ and\ prefetch_related\b", code, re.IGNORECASE)

def _check_missing_read_only(code: str) -> bool:
    if not re.search(r"serializer\ fields\ mutable\ without\ read_only\ protection", code, re.IGNORECASE):
        return False
    return not re.search(r"\bserializer\ fields\ marked\ read_only\ where\ appropriate\b", code, re.IGNORECASE)

def _check_raw_sql_in_views(code: str) -> bool:
    if not re.search(r"raw\ sql\ queries\ in\ views\ instead\ of\ using\ the\ orm", code, re.IGNORECASE):
        return False
    return not re.search(r"\bqueries\ expressed\ through\ the\ orm\ queryset\b", code, re.IGNORECASE)

def _check_missing_transaction(code: str) -> bool:
    if not re.search(r"database\ writes\ performed\ without\ transaction\ atomic\ protection", code, re.IGNORECASE):
        return False
    return not re.search(r"\bdatabase\ writes\ wrapped\ in\ transaction\ atomic\ blocks\b", code, re.IGNORECASE)

def _check_cache_poisoning(code: str) -> bool:
    if not re.search(r"user-specific\ data\ cached\ without\ validation\ or\ key\ separation", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcache\ keys\ separated\ per\ user\ with\ validated\ data\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'fat_views': _check_fat_views,
    'n_plus_one_queries': _check_n_plus_one_queries,
    'missing_read_only': _check_missing_read_only,
    'raw_sql_in_views': _check_raw_sql_in_views,
    'missing_transaction': _check_missing_transaction,
    'cache_poisoning': _check_cache_poisoning
}

_CLASSIFY_SIGNALS = {
    AREA_STRUCTURE: ['project structure', 'split settings', 'apps layout', 'modular configuration'],
    AREA_MODELS: ['model design', 'custom user model', 'field configuration', 'constraints and indexes'],
    AREA_QUERYSET: ['queryset optimization', 'custom queryset', 'select_related', 'prefetch_related'],
    AREA_SERIALIZERS: ['drf serializers', 'modelserializer', 'serializer validation', 'serializermethodfield'],
    AREA_SERVICES: ['service layer', 'transactional', 'service methods', 'business logic in a service'],
    AREA_CACHING: ['caching strategies', 'view caching', 'fragment caching', 'cache keys', 'low-level cache'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_STRUCTURE, AREA_MODELS, AREA_QUERYSET, AREA_SERIALIZERS, AREA_SERVICES, AREA_CACHING):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_STRUCTURE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_STRUCTURE])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def django_patterns_patterns_project_structure_decision(ok: bool) -> dict:
    """Decide the project_structure decision.

    Grounded in the django_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"project_structure": bool, "reason": str}``.
    """
    if ok:
        return {"project_structure": True, "reason": "Split settings into base, development, and production modules"}
    return {"project_structure": False, "reason": "the project_structure idiom is not satisfied"}
def django_patterns_patterns_model_design_decision(ok: bool) -> dict:
    """Decide the model_design decision.

    Grounded in the django_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"model_design": bool, "reason": str}``.
    """
    if ok:
        return {"model_design": True, "reason": "Configure models with proper fields, constraints, and indexes"}
    return {"model_design": False, "reason": "the model_design idiom is not satisfied"}
def django_patterns_patterns_queryset_optimization_decision(ok: bool) -> dict:
    """Decide the queryset_optimization decision.

    Grounded in the django_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"queryset_optimization": bool, "reason": str}``.
    """
    if ok:
        return {"queryset_optimization": True, "reason": "Use custom QuerySet with select_related and prefetch_related"}
    return {"queryset_optimization": False, "reason": "the queryset_optimization idiom is not satisfied"}
def django_patterns_patterns_drf_serializers_decision(ok: bool) -> dict:
    """Decide the drf_serializers decision.

    Grounded in the django_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"drf_serializers": bool, "reason": str}``.
    """
    if ok:
        return {"drf_serializers": True, "reason": "Use ModelSerializer with read_only_fields and validation"}
    return {"drf_serializers": False, "reason": "the drf_serializers idiom is not satisfied"}
def django_patterns_patterns_service_layer_decision(ok: bool) -> dict:
    """Decide the service_layer decision.

    Grounded in the django_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"service_layer": bool, "reason": str}``.
    """
    if ok:
        return {"service_layer": True, "reason": "Wrap mutations in transaction.atomic service methods"}
    return {"service_layer": False, "reason": "the service_layer idiom is not satisfied"}
def django_patterns_patterns_caching_strategies_decision(ok: bool) -> dict:
    """Decide the caching_strategies decision.

    Grounded in the django_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"caching_strategies": bool, "reason": str}``.
    """
    if ok:
        return {"caching_strategies": True, "reason": "Cache at the right level with explicit timeout and cache keys"}
    return {"caching_strategies": False, "reason": "the caching_strategies idiom is not satisfied"}
def django_patterns_patterns_anti_fat_views_decision(clean: bool) -> dict:
    """Decide the django_patterns_patterns anti-fat_views decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Business logic in views instead of a service layer"}
    return {"clean": False, "reason": "anti-pattern present: Business logic in views instead of a service layer"}
def django_patterns_patterns_anti_n_plus_one_queries_decision(clean: bool) -> dict:
    """Decide the django_patterns_patterns anti-n_plus_one_queries decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Run queries in loops instead of select_related or prefetch_related"}
    return {"clean": False, "reason": "anti-pattern present: Run queries in loops instead of select_related or prefetch_related"}
def django_patterns_patterns_anti_missing_read_only_decision(clean: bool) -> dict:
    """Decide the django_patterns_patterns anti-missing_read_only decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Mutable fields in serializer without read_only"}
    return {"clean": False, "reason": "anti-pattern present: Mutable fields in serializer without read_only"}
def django_patterns_patterns_anti_raw_sql_in_views_decision(clean: bool) -> dict:
    """Decide the django_patterns_patterns anti-raw_sql_in_views decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Raw SQL in views instead of the ORM"}
    return {"clean": False, "reason": "anti-pattern present: Raw SQL in views instead of the ORM"}
def django_patterns_patterns_anti_missing_transaction_decision(clean: bool) -> dict:
    """Decide the django_patterns_patterns anti-missing_transaction decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Writes without transaction.atomic"}
    return {"clean": False, "reason": "anti-pattern present: Writes without transaction.atomic"}
def django_patterns_patterns_anti_cache_poisoning_decision(clean: bool) -> dict:
    """Decide the django_patterns_patterns anti-cache_poisoning decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Cache unvalidated user-specific data"}
    return {"clean": False, "reason": "anti-pattern present: Cache unvalidated user-specific data"}


@dataclass(frozen=True)
class DjangoPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_django_patterns_code(code: str) -> DjangoPatternsReview:
    area = classify_pattern_area(code)
    return DjangoPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: DjangoPatternsReview) -> str:
    lines = ["# Django Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
