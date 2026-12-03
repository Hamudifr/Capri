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
]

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
