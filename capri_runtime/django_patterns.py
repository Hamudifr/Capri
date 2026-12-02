"""Django patterns core (S405).

Deterministic, stdlib-only model of ECC's `django-patterns` skill:
project structure, settings, model design, DRF serializers/viewsets,
service layer, caching, signals, middleware, and performance optimization
for production-grade Django apps. The skill ships Python/HCL examples;
the adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the pattern
  area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (N+1 queries, missing select_related, business logic in
  views, missing indexes, un-cached expensive queries, broad exception
  handling, secret in settings);
* ``DjangoReview`` / ``review_django_code(code)`` -> a deterministic
  review combining area classification, detected anti-patterns, and
  idiom recommendations;
* ``format_review(review)`` -> render the review report.

The Django runtime is external; classification and detection are fully
deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_STRUCTURE", "AREA_SETTINGS", "AREA_MODELS", "AREA_DRF",
    "AREA_SERVICES", "AREA_CACHING", "AREA_SIGNALS", "AREA_PERF",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "DjangoReview", "review_django_code", "format_review",
]

AREA_STRUCTURE = "project_structure"
AREA_SETTINGS = "settings"
AREA_MODELS = "models"
AREA_DRF = "drf_api"
AREA_SERVICES = "service_layer"
AREA_CACHING = "caching"
AREA_SIGNALS = "signals"
AREA_PERF = "performance"

PATTERN_AREAS: Dict[str, str] = {
    AREA_STRUCTURE: "project layout, apps, split settings, manage.py",
    AREA_SETTINGS: "base/development/production/test settings, middleware, logging",
    AREA_MODELS: "model fields, Meta, QuerySet, managers, constraints",
    AREA_DRF: "serializers, viewsets, views, permissions, filters, custom actions",
    AREA_SERVICES: "service layer, transactional business logic",
    AREA_CACHING: "view-level, template fragment, low-level, QuerySet caching",
    AREA_SIGNALS: "signal receivers, app ready wiring",
    AREA_PERF: "N+1 prevention, indexing, bulk operations",
}

# Recommended technique per area.
IDIOMS: Dict[str, str] = {
    AREA_STRUCTURE: "Split the project into config and apps, with separate apps for each domain",
    AREA_SETTINGS: "Use split settings (base/dev/prod/test) and production security defaults",
    AREA_MODELS: "Use custom QuerySets/managers, Meta indexes, constraints, and proper field types",
    AREA_DRF: "Use ModelSerializer with validation, ViewSets with permission/filter backends, and a service layer",
    AREA_SERVICES: "Put transactional business logic in a service layer with @transaction.atomic",
    AREA_CACHING: "Cache expensive operations at the view, template-fragment, or QuerySet level",
    AREA_SIGNALS: "Wire signal receivers in AppConfig.ready and keep them thin",
    AREA_PERF: "Prevent N+1 with select_related/prefetch_related, add indexes, and use bulk operations",
}

# Anti-pattern -> detection predicate over code text.
def _n_plus_one(code: str) -> bool:
    return bool(re.search(r"\.objects\.all\(\)", code, re.IGNORECASE)) and bool(
        re.search(r"for\s+\w+\s+in\s+\w+", code)
    ) and not bool(re.search(r"select_related|prefetch_related", code, re.IGNORECASE))


def _missing_select_related(code: str) -> bool:
    return bool(re.search(r"\.objects\.(all|filter|get)\(", code, re.IGNORECASE)) and bool(
        re.search(r"\.\w+\.\w+", code)  # attribute access chain (potential FK access)
    ) and not bool(re.search(r"select_related|prefetch_related", code, re.IGNORECASE))


def _logic_in_view(code: str) -> bool:
    return bool(re.search(r"def\s+\w+\s*\(\s*request", code, re.IGNORECASE)) and bool(
        re.search(r"\.save\(\)|\.create\(|send_mail|charge", code, re.IGNORECASE)
    )


def _missing_indexes(code: str) -> bool:
    return bool(re.search(r"class\s+\w+\(models\.Model\)", code, re.IGNORECASE)) and bool(
        re.search(r"ForeignKey|ManyToManyField", code, re.IGNORECASE)
    ) and not bool(re.search(r"db_index|indexes\s*=|unique\s*=", code, re.IGNORECASE))


def _uncached_expensive(code: str) -> bool:
    return bool(re.search(r"\.annotate\(|\.count\(\)|aggregate", code, re.IGNORECASE)) and not bool(
        re.search(r"cache\.(get|set)|cache_page", code, re.IGNORECASE)
    )


def _broad_exception(code: str) -> bool:
    return bool(re.search(r"except\s+Exception\s*:", code, re.IGNORECASE))


def _secret_in_settings(code: str) -> bool:
    return bool(re.search(r"SECRET_KEY\s*=\s*['\"][^'\"]+['\"]", code, re.IGNORECASE)) and not bool(
        re.search(r"env\(|os\.environ|getenv", code, re.IGNORECASE)
    )


ANTI_PATTERNS: Dict[str, str] = {
    "n_plus_one": "N+1 queries (looping over objects and accessing related data)",
    "missing_select_related": "accessing related objects without select_related/prefetch_related",
    "logic_in_view": "business logic inside view functions",
    "missing_indexes": "models with relations but no indexes",
    "uncached_expensive": "expensive queries without caching",
    "broad_exception": "broad except Exception handling",
    "secret_in_settings": "hardcoded SECRET_KEY in settings instead of env",
}
_ANTI_CHECKS = {
    "n_plus_one": _n_plus_one,
    "missing_select_related": _missing_select_related,
    "logic_in_view": _logic_in_view,
    "missing_indexes": _missing_indexes,
    "uncached_expensive": _uncached_expensive,
    "broad_exception": _broad_exception,
    "secret_in_settings": _secret_in_settings,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a Django pattern area.

    Matches keyword signals; defaults to project_structure for
    unrecognized input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_STRUCTURE: ("project structure", "project layout", "apps", "manage.py", "directory layout"),
        AREA_SETTINGS: ("settings", "middleware", "logging", "base settings", "split settings", "environment"),
        AREA_MODELS: ("model", "queryset", "manager", "meta", "constraint", "field"),
        AREA_DRF: ("serializer", "viewset", "view", "permission", "filter", "rest framework", "drf", "api view"),
        AREA_SERVICES: ("service layer", "service", "business logic", "transaction", "atomic"),
        AREA_CACHING: ("caching", "cache", "cache_page", "template fragment", "cache_key"),
        AREA_SIGNALS: ("signal", "receiver", "post_save", "app ready", "dispatcher"),
        AREA_PERF: ("performance", "n+1", "select_related", "prefetch_related", "indexing", "bulk", "optimization"),
    }
    for area in (AREA_STRUCTURE, AREA_SETTINGS, AREA_MODELS, AREA_DRF,
                 AREA_SERVICES, AREA_CACHING, AREA_SIGNALS, AREA_PERF):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_STRUCTURE


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_STRUCTURE])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented Django anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class DjangoReview:
    """A deterministic Django code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_django_code(code: str) -> DjangoReview:
    """Review Django code: classify the area, detect anti-patterns,
    recommend a technique."""
    area = classify_pattern_area(code)
    return DjangoReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: DjangoReview) -> str:
    """Render the Django code review report."""
    lines = ["# Django Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
