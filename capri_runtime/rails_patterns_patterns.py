"""Rails Patterns patterns core (S725).

Deterministic, stdlib-only model of ECC's `rails-patterns` skill: Ruby on Rails framework patterns for Rails 7.1+ and 8.x covering the directory contract, skinny controllers, service objects, forms and queries, jobs, and Hotwire The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (fat_controller, suffix_services, boolean_results, inline_queries, record_passing_jobs, partial_debt);
* ``RailsPatternsReview`` / ``review_rails_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_DIRS", "AREA_CONTROLLERS", "AREA_SERVICES", "AREA_FORMS", "AREA_JOBS", "AREA_VIEWS",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "RailsPatternsReview", "review_rails_patterns_code", "format_review",
"rails_patterns_patterns_directory_contract_decision", "rails_patterns_patterns_skinny_controllers_decision", "rails_patterns_patterns_service_objects_decision", "rails_patterns_patterns_forms_queries_decision", "rails_patterns_patterns_background_jobs_decision", "rails_patterns_patterns_views_hotwire_decision", "rails_patterns_patterns_anti_fat_controller_decision", "rails_patterns_patterns_anti_suffix_services_decision", "rails_patterns_patterns_anti_boolean_results_decision", "rails_patterns_patterns_anti_inline_queries_decision", "rails_patterns_patterns_anti_record_passing_jobs_decision", "rails_patterns_patterns_anti_partial_debt_decision", ]

AREA_DIRS = "directory_contract"
AREA_CONTROLLERS = "skinny_controllers"
AREA_SERVICES = "service_objects"
AREA_FORMS = "forms_queries"
AREA_JOBS = "background_jobs"
AREA_VIEWS = "views_hotwire"

PATTERN_AREAS: Dict[str, str] = {
    AREA_DIRS: 'Directory contract: the predictable app layout and deliberate directory additions',
    AREA_CONTROLLERS: 'Skinny controllers: thin orchestration that delegates business logic elsewhere',
    AREA_SERVICES: 'Service objects: namespaced domain services with call and Result objects',
    AREA_FORMS: 'Forms and queries: form objects for multi-model forms and query objects for reusable scopes',
    AREA_JOBS: 'Background jobs: offload slow work, pass IDs, and make perform idempotent',
    AREA_VIEWS: 'Views and Hotwire: ViewComponent over partials, Turbo, and Stimulus',
}

IDIOMS: Dict[str, str] = {
    AREA_DIRS: 'Follow the directory contract and add directories deliberately',
    AREA_CONTROLLERS: 'Keep controllers skinny and delegate business logic to service objects',
    AREA_SERVICES: 'Namespace services by domain with a call class method and Result objects',
    AREA_FORMS: 'Use form objects for multi-model forms and query objects for reusable scopes',
    AREA_JOBS: 'Offload slow work to jobs pass IDs not records and set retry and discard policies',
    AREA_VIEWS: 'Prefer ViewComponent over partials and use Hotwire for server-rendered interactivity',
}

ANTI_PATTERNS: Dict[str, str] = {
    'fat_controller': 'Business logic in controllers',
    'suffix_services': 'Services named by suffix instead of domain',
    'boolean_results': 'Services returning booleans instead of results',
    'inline_queries': 'ActiveRecord queries in controllers and views',
    'record_passing_jobs': 'Jobs receiving records instead of IDs',
    'partial_debt': 'Deep conditional partials instead of components',
}

def _check_fat_controller(code: str) -> bool:
    if not re.search(r"business\ logic\ written\ inside\ controller\ actions", code, re.IGNORECASE):
        return False
    return not re.search(r"\bbusiness\ logic\ delegated\ to\ service\ objects\ from\ controllers\b", code, re.IGNORECASE)

def _check_suffix_services(code: str) -> bool:
    if not re.search(r"service\ classes\ named\ by\ suffix\ instead\ of\ domain\ namespace", code, re.IGNORECASE):
        return False
    return not re.search(r"\bservice\ classes\ namespaced\ by\ domain\b", code, re.IGNORECASE)

def _check_boolean_results(code: str) -> bool:
    if not re.search(r"service\ methods\ returning\ booleans\ instead\ of\ result\ objects", code, re.IGNORECASE):
        return False
    return not re.search(r"\bservice\ methods\ returning\ result\ objects\b", code, re.IGNORECASE)

def _check_inline_queries(code: str) -> bool:
    if not re.search(r"activerecord\ queries\ written\ inline\ in\ controllers\ and\ views", code, re.IGNORECASE):
        return False
    return not re.search(r"\bactiverecord\ queries\ extracted\ into\ query\ objects\b", code, re.IGNORECASE)

def _check_record_passing_jobs(code: str) -> bool:
    if not re.search(r"background\ jobs\ receiving\ records\ instead\ of\ ids", code, re.IGNORECASE):
        return False
    return not re.search(r"\bbackground\ jobs\ receiving\ ids\ instead\ of\ records\b", code, re.IGNORECASE)

def _check_partial_debt(code: str) -> bool:
    if not re.search(r"deep\ conditional\ logic\ left\ in\ partials\ instead\ of\ viewcomponents", code, re.IGNORECASE):
        return False
    return not re.search(r"\bconditional\ view\ logic\ moved\ into\ viewcomponents\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'fat_controller': _check_fat_controller,
    'suffix_services': _check_suffix_services,
    'boolean_results': _check_boolean_results,
    'inline_queries': _check_inline_queries,
    'record_passing_jobs': _check_record_passing_jobs,
    'partial_debt': _check_partial_debt
}

_CLASSIFY_SIGNALS = {
    AREA_DIRS: ['directory contract', 'app layout', 'directory additions'],
    AREA_CONTROLLERS: ['skinny controllers', 'thin controllers', 'controller orchestration'],
    AREA_SERVICES: ['service objects', 'result objects', 'domain services'],
    AREA_FORMS: ['forms and queries', 'form objects', 'query objects'],
    AREA_JOBS: ['background jobs', 'idempotent jobs', 'slow work'],
    AREA_VIEWS: ['views and hotwire', 'viewcomponent', 'hotwire stack'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_DIRS, AREA_CONTROLLERS, AREA_SERVICES, AREA_FORMS, AREA_JOBS, AREA_VIEWS):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_DIRS


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_DIRS])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def rails_patterns_patterns_directory_contract_decision(ok: bool) -> dict:
    """Decide the directory_contract decision.

    Grounded in the rails_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"directory_contract": bool, "reason": str}``.
    """
    if ok:
        return {"directory_contract": True, "reason": "Follow the directory contract and add directories deliberately"}
    return {"directory_contract": False, "reason": "the directory_contract idiom is not satisfied"}
def rails_patterns_patterns_skinny_controllers_decision(ok: bool) -> dict:
    """Decide the skinny_controllers decision.

    Grounded in the rails_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"skinny_controllers": bool, "reason": str}``.
    """
    if ok:
        return {"skinny_controllers": True, "reason": "Keep controllers skinny and delegate business logic to service objects"}
    return {"skinny_controllers": False, "reason": "the skinny_controllers idiom is not satisfied"}
def rails_patterns_patterns_service_objects_decision(ok: bool) -> dict:
    """Decide the service_objects decision.

    Grounded in the rails_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"service_objects": bool, "reason": str}``.
    """
    if ok:
        return {"service_objects": True, "reason": "Namespace services by domain with a call class method and Result objects"}
    return {"service_objects": False, "reason": "the service_objects idiom is not satisfied"}
def rails_patterns_patterns_forms_queries_decision(ok: bool) -> dict:
    """Decide the forms_queries decision.

    Grounded in the rails_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"forms_queries": bool, "reason": str}``.
    """
    if ok:
        return {"forms_queries": True, "reason": "Use form objects for multi-model forms and query objects for reusable scopes"}
    return {"forms_queries": False, "reason": "the forms_queries idiom is not satisfied"}
def rails_patterns_patterns_background_jobs_decision(ok: bool) -> dict:
    """Decide the background_jobs decision.

    Grounded in the rails_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"background_jobs": bool, "reason": str}``.
    """
    if ok:
        return {"background_jobs": True, "reason": "Offload slow work to jobs pass IDs not records and set retry and discard policies"}
    return {"background_jobs": False, "reason": "the background_jobs idiom is not satisfied"}
def rails_patterns_patterns_views_hotwire_decision(ok: bool) -> dict:
    """Decide the views_hotwire decision.

    Grounded in the rails_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"views_hotwire": bool, "reason": str}``.
    """
    if ok:
        return {"views_hotwire": True, "reason": "Prefer ViewComponent over partials and use Hotwire for server-rendered interactivity"}
    return {"views_hotwire": False, "reason": "the views_hotwire idiom is not satisfied"}
def rails_patterns_patterns_anti_fat_controller_decision(clean: bool) -> dict:
    """Decide the rails_patterns_patterns anti-fat_controller decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Business logic in controllers"}
    return {"clean": False, "reason": "anti-pattern present: Business logic in controllers"}
def rails_patterns_patterns_anti_suffix_services_decision(clean: bool) -> dict:
    """Decide the rails_patterns_patterns anti-suffix_services decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Services named by suffix instead of domain"}
    return {"clean": False, "reason": "anti-pattern present: Services named by suffix instead of domain"}
def rails_patterns_patterns_anti_boolean_results_decision(clean: bool) -> dict:
    """Decide the rails_patterns_patterns anti-boolean_results decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Services returning booleans instead of results"}
    return {"clean": False, "reason": "anti-pattern present: Services returning booleans instead of results"}
def rails_patterns_patterns_anti_inline_queries_decision(clean: bool) -> dict:
    """Decide the rails_patterns_patterns anti-inline_queries decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: ActiveRecord queries in controllers and views"}
    return {"clean": False, "reason": "anti-pattern present: ActiveRecord queries in controllers and views"}
def rails_patterns_patterns_anti_record_passing_jobs_decision(clean: bool) -> dict:
    """Decide the rails_patterns_patterns anti-record_passing_jobs decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Jobs receiving records instead of IDs"}
    return {"clean": False, "reason": "anti-pattern present: Jobs receiving records instead of IDs"}
def rails_patterns_patterns_anti_partial_debt_decision(clean: bool) -> dict:
    """Decide the rails_patterns_patterns anti-partial_debt decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Deep conditional partials instead of components"}
    return {"clean": False, "reason": "anti-pattern present: Deep conditional partials instead of components"}


@dataclass(frozen=True)
class RailsPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_rails_patterns_code(code: str) -> RailsPatternsReview:
    area = classify_pattern_area(code)
    return RailsPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: RailsPatternsReview) -> str:
    lines = ["# Rails Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
