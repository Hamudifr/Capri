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
"django_patterns_project_structure_decision", "django_patterns_settings_decision", "django_patterns_models_decision", "django_patterns_drf_api_decision", "django_patterns_service_layer_decision", "django_patterns_caching_decision", "django_patterns_signals_decision", "django_patterns_performance_decision", "django_patterns_anti_n_plus_one_decision", "django_patterns_anti_missing_select_related_decision", "django_patterns_anti_logic_in_view_decision", "django_patterns_anti_missing_indexes_decision", "django_patterns_anti_uncached_expensive_decision", "django_patterns_anti_broad_exception_decision", "django_patterns_anti_secret_in_settings_decision", ]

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


def django_patterns_project_structure_decision(ok: bool) -> dict:
    """Decide the project_structure decision.

    Grounded in the django_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"project_structure": bool, "reason": str}``.
    """
    if ok:
        return {"project_structure": True, "reason": "Split the project into config and apps, with separate apps for each domain"}
    return {"project_structure": False, "reason": "the project_structure idiom is not satisfied"}
def django_patterns_settings_decision(ok: bool) -> dict:
    """Decide the settings decision.

    Grounded in the django_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"settings": bool, "reason": str}``.
    """
    if ok:
        return {"settings": True, "reason": "Use split settings (base/dev/prod/test) and production security defaults"}
    return {"settings": False, "reason": "the settings idiom is not satisfied"}
def django_patterns_models_decision(ok: bool) -> dict:
    """Decide the models decision.

    Grounded in the django_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"models": bool, "reason": str}``.
    """
    if ok:
        return {"models": True, "reason": "Use custom QuerySets/managers, Meta indexes, constraints, and proper field types"}
    return {"models": False, "reason": "the models idiom is not satisfied"}
def django_patterns_drf_api_decision(ok: bool) -> dict:
    """Decide the drf_api decision.

    Grounded in the django_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"drf_api": bool, "reason": str}``.
    """
    if ok:
        return {"drf_api": True, "reason": "Use ModelSerializer with validation, ViewSets with permission/filter backends, and a service layer"}
    return {"drf_api": False, "reason": "the drf_api idiom is not satisfied"}
def django_patterns_service_layer_decision(ok: bool) -> dict:
    """Decide the service_layer decision.

    Grounded in the django_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"service_layer": bool, "reason": str}``.
    """
    if ok:
        return {"service_layer": True, "reason": "Put transactional business logic in a service layer with @transaction.atomic"}
    return {"service_layer": False, "reason": "the service_layer idiom is not satisfied"}
def django_patterns_caching_decision(ok: bool) -> dict:
    """Decide the caching decision.

    Grounded in the django_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"caching": bool, "reason": str}``.
    """
    if ok:
        return {"caching": True, "reason": "Cache expensive operations at the view, template-fragment, or QuerySet level"}
    return {"caching": False, "reason": "the caching idiom is not satisfied"}
def django_patterns_signals_decision(ok: bool) -> dict:
    """Decide the signals decision.

    Grounded in the django_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"signals": bool, "reason": str}``.
    """
    if ok:
        return {"signals": True, "reason": "Wire signal receivers in AppConfig.ready and keep them thin"}
    return {"signals": False, "reason": "the signals idiom is not satisfied"}
def django_patterns_performance_decision(ok: bool) -> dict:
    """Decide the performance decision.

    Grounded in the django_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"performance": bool, "reason": str}``.
    """
    if ok:
        return {"performance": True, "reason": "Prevent N+1 with select_related/prefetch_related, add indexes, and use bulk operations"}
    return {"performance": False, "reason": "the performance idiom is not satisfied"}
def django_patterns_anti_n_plus_one_decision(clean: bool) -> dict:
    """Decide the django_patterns anti-n_plus_one decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: N+1 queries (looping over objects and accessing related data)"}
    return {"clean": False, "reason": "anti-pattern present: N+1 queries (looping over objects and accessing related data)"}
def django_patterns_anti_missing_select_related_decision(clean: bool) -> dict:
    """Decide the django_patterns anti-missing_select_related decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: accessing related objects without select_related/prefetch_related"}
    return {"clean": False, "reason": "anti-pattern present: accessing related objects without select_related/prefetch_related"}
def django_patterns_anti_logic_in_view_decision(clean: bool) -> dict:
    """Decide the django_patterns anti-logic_in_view decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: business logic inside view functions"}
    return {"clean": False, "reason": "anti-pattern present: business logic inside view functions"}
def django_patterns_anti_missing_indexes_decision(clean: bool) -> dict:
    """Decide the django_patterns anti-missing_indexes decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: models with relations but no indexes"}
    return {"clean": False, "reason": "anti-pattern present: models with relations but no indexes"}
def django_patterns_anti_uncached_expensive_decision(clean: bool) -> dict:
    """Decide the django_patterns anti-uncached_expensive decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: expensive queries without caching"}
    return {"clean": False, "reason": "anti-pattern present: expensive queries without caching"}
def django_patterns_anti_broad_exception_decision(clean: bool) -> dict:
    """Decide the django_patterns anti-broad_exception decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: broad except Exception handling"}
    return {"clean": False, "reason": "anti-pattern present: broad except Exception handling"}
def django_patterns_anti_secret_in_settings_decision(clean: bool) -> dict:
    """Decide the django_patterns anti-secret_in_settings decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: hardcoded SECRET_KEY in settings instead of env"}
    return {"clean": False, "reason": "anti-pattern present: hardcoded SECRET_KEY in settings instead of env"}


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
