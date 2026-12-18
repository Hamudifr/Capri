"""Rails framework patterns core (S424).

Deterministic, stdlib-only model of ECC's `rails-patterns` skill: Ruby
on Rails framework patterns for Rails 7.1+ and 8.x (directory contract,
skinny controllers with service objects, form objects, query objects,
idiomatic ActiveRecord, background jobs, ViewComponent, Hotwire, and the
Rails 8 Solid stack). The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and review**
machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the pattern
  area a concern belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for
  an area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (god controllers, fat models, callback chains, nested
  attributes for complex forms, default scopes on critical models,
  models named after database concepts, reaching for a JS framework
  before Hotwire);
* ``RailsReview`` / ``review_rails_code(code)`` -> a deterministic
  review combining area classification, detected anti-patterns, and
  idiom recommendations;
* ``format_review(review)`` -> render the review report.

The Rails runtime is external; classification and detection are fully
deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_DIRECTORY", "AREA_CONTROLLERS", "AREA_SERVICES", "AREA_FORMS",
    "AREA_QUERIES", "AREA_ACTIVE_RECORD", "AREA_JOBS", "AREA_VIEWS",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "RailsReview", "review_rails_code", "format_review",
"rails_patterns_directory_contract_decision", "rails_patterns_skinny_controllers_decision", "rails_patterns_service_objects_decision", "rails_patterns_form_objects_decision", "rails_patterns_query_objects_decision", "rails_patterns_active_record_idioms_decision", "rails_patterns_background_jobs_decision", "rails_patterns_views_hotwire_decision", "rails_patterns_anti_god_controller_decision", "rails_patterns_anti_fat_model_decision", "rails_patterns_anti_callback_chain_decision", "rails_patterns_anti_nested_attributes_complex_form_decision", "rails_patterns_anti_default_scope_critical_decision", "rails_patterns_anti_model_named_after_db_concept_decision", "rails_patterns_anti_js_before_hotwire_decision", ]

AREA_DIRECTORY = "directory_contract"
AREA_CONTROLLERS = "skinny_controllers"
AREA_SERVICES = "service_objects"
AREA_FORMS = "form_objects"
AREA_QUERIES = "query_objects"
AREA_ACTIVE_RECORD = "active_record_idioms"
AREA_JOBS = "background_jobs"
AREA_VIEWS = "views_hotwire"

PATTERN_AREAS: Dict[str, str] = {
    AREA_DIRECTORY: "the app/ directory contract (models, controllers, services, forms, queries, jobs)",
    AREA_CONTROLLERS: "skinny controllers delegating to other objects",
    AREA_SERVICES: "service objects with .call and Result objects",
    AREA_FORMS: "form objects for multi-model or complex forms",
    AREA_QUERIES: "query objects composing ActiveRecord scopes",
    AREA_ACTIVE_RECORD: "idiomatic ActiveRecord (eager loading, counter caches, scopes)",
    AREA_JOBS: "background jobs (IDs, idempotency, retry/discard)",
    AREA_VIEWS: "ViewComponent and Hotwire (Turbo, Stimulus)",
}

IDIOMS: Dict[str, str] = {
    AREA_DIRECTORY: "Follow the app/ directory contract; add directories deliberately, not casually",
    AREA_CONTROLLERS: "Keep controllers thin; delegate business logic to services",
    AREA_SERVICES: "Use service objects with .call returning a Result, namespaced by domain",
    AREA_FORMS: "Use form objects for forms spanning multiple models or non-column fields",
    AREA_QUERIES: "Extract reusable composable queries into query objects accepting a scope",
    AREA_ACTIVE_RECORD: "Eager-load associations; prefer explicit named scopes over default_scope",
    AREA_JOBS: "Pass IDs not records, keep perform idempotent, set retry_on/discard_on",
    AREA_VIEWS: "Prefer ViewComponent and Hotwire for server-rendered apps before a JS framework",
}


def _god_controller(code: str) -> bool:
    return bool(re.search(r"class\s+\w+Controller\s*<", code)) and bool(
        re.search(r"(?i)def\s+\w+", code)
    ) and _class_body_line_count(code) > 80


def _class_body_line_count(code: str) -> int:
    m = re.search(r"class\s+\w+[^\n]*\n(.*)", code, re.DOTALL)
    if not m:
        return 0
    return m.group(1).count("\n") + 1


def _fat_model(code: str) -> bool:
    return bool(re.search(r"class\s+\w+\s*<\s*ApplicationRecord", code)) and bool(
        re.search(r"(?i)def\s+\w+", code)
    ) and _class_body_line_count(code) > 200


def _callback_chain(code: str) -> bool:
    return bool(re.search(r"(?i)\b(after_save|after_create|before_save|after_commit)\b[^\n]*:[^\n]*,[^\n]*:", code))


def _nested_attributes_complex_form(code: str) -> bool:
    return bool(re.search(r"(?i)accepts_nested_attributes_for", code)) and bool(
        re.search(r"(?i)(conditional|cross-model|multiple|complex)", code)
    )


def _default_scope_critical(code: str) -> bool:
    return bool(re.search(r"(?i)\bdefault_scope\s*\{", code)) and bool(
        re.search(r"(?i)(deleted|critical|where)", code)
    )


def _model_named_after_db_concept(code: str) -> bool:
    return bool(re.search(r"class\s+(UserRole|OrderStatus|InvoiceState)\b", code))


def _js_before_hotwire(code: str) -> bool:
    return bool(re.search(r"(?i)(react|vue|svelte|spa)\b", code)) and bool(
        re.search(r"(?i)(server-rendered|server rendered|turbo|stimulus|hotwire)", code)
    ) and not bool(re.search(r"(?i)(genuinely|spa-shaped|justif)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "god_controller": "god controllers past ~80 lines doing too much",
    "fat_model": "fat models with 30+ methods or orchestration logic",
    "callback_chain": "callback chains hiding side effects",
    "nested_attributes_complex_form": "nested attributes for complex cross-model forms",
    "default_scope_critical": "default scopes silently excluding records on critical models",
    "model_named_after_db_concept": "models named after database concepts instead of enums",
    "js_before_hotwire": "reaching for a JS framework before Hotwire on server-rendered apps",
}
_ANTI_CHECKS = {
    "god_controller": _god_controller,
    "fat_model": _fat_model,
    "callback_chain": _callback_chain,
    "nested_attributes_complex_form": _nested_attributes_complex_form,
    "default_scope_critical": _default_scope_critical,
    "model_named_after_db_concept": _model_named_after_db_concept,
    "js_before_hotwire": _js_before_hotwire,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a Rails pattern area.

    Matches keyword signals; defaults to skinny_controllers for
    unrecognized input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_DIRECTORY: ("directory contract", "app/ directory", "directory structure", "app/lib", "app/utils"),
        AREA_CONTROLLERS: ("skinny controller", "controller", "controller action", "thin controller"),
        AREA_SERVICES: ("service object", "service", ".call", "result object"),
        AREA_FORMS: ("form object", "form", "nested attributes", "virtual attributes"),
        AREA_QUERIES: ("query object", "query", "scope", "composable query"),
        AREA_ACTIVE_RECORD: ("activerecord", "active record", "eager load", "n+1", "counter cache", "strict_loading"),
        AREA_JOBS: ("background job", "job", "retry_on", "discard_on", "sidekiq", "solid queue"),
        AREA_VIEWS: ("viewcomponent", "view component", "hotwire", "turbo", "stimulus", "partial"),
    }
    for area in (AREA_DIRECTORY, AREA_CONTROLLERS, AREA_SERVICES, AREA_FORMS,
                 AREA_QUERIES, AREA_ACTIVE_RECORD, AREA_JOBS, AREA_VIEWS):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_CONTROLLERS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_CONTROLLERS])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented Rails anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def rails_patterns_directory_contract_decision(ok: bool) -> dict:
    """Decide the directory_contract decision.

    Grounded in the rails_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"directory_contract": bool, "reason": str}``.
    """
    if ok:
        return {"directory_contract": True, "reason": "Follow the app/ directory contract; add directories deliberately, not casually"}
    return {"directory_contract": False, "reason": "the directory_contract idiom is not satisfied"}
def rails_patterns_skinny_controllers_decision(ok: bool) -> dict:
    """Decide the skinny_controllers decision.

    Grounded in the rails_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"skinny_controllers": bool, "reason": str}``.
    """
    if ok:
        return {"skinny_controllers": True, "reason": "Keep controllers thin; delegate business logic to services"}
    return {"skinny_controllers": False, "reason": "the skinny_controllers idiom is not satisfied"}
def rails_patterns_service_objects_decision(ok: bool) -> dict:
    """Decide the service_objects decision.

    Grounded in the rails_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"service_objects": bool, "reason": str}``.
    """
    if ok:
        return {"service_objects": True, "reason": "Use service objects with .call returning a Result, namespaced by domain"}
    return {"service_objects": False, "reason": "the service_objects idiom is not satisfied"}
def rails_patterns_form_objects_decision(ok: bool) -> dict:
    """Decide the form_objects decision.

    Grounded in the rails_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"form_objects": bool, "reason": str}``.
    """
    if ok:
        return {"form_objects": True, "reason": "Use form objects for forms spanning multiple models or non-column fields"}
    return {"form_objects": False, "reason": "the form_objects idiom is not satisfied"}
def rails_patterns_query_objects_decision(ok: bool) -> dict:
    """Decide the query_objects decision.

    Grounded in the rails_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"query_objects": bool, "reason": str}``.
    """
    if ok:
        return {"query_objects": True, "reason": "Extract reusable composable queries into query objects accepting a scope"}
    return {"query_objects": False, "reason": "the query_objects idiom is not satisfied"}
def rails_patterns_active_record_idioms_decision(ok: bool) -> dict:
    """Decide the active_record_idioms decision.

    Grounded in the rails_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"active_record_idioms": bool, "reason": str}``.
    """
    if ok:
        return {"active_record_idioms": True, "reason": "Eager-load associations; prefer explicit named scopes over default_scope"}
    return {"active_record_idioms": False, "reason": "the active_record_idioms idiom is not satisfied"}
def rails_patterns_background_jobs_decision(ok: bool) -> dict:
    """Decide the background_jobs decision.

    Grounded in the rails_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"background_jobs": bool, "reason": str}``.
    """
    if ok:
        return {"background_jobs": True, "reason": "Pass IDs not records, keep perform idempotent, set retry_on/discard_on"}
    return {"background_jobs": False, "reason": "the background_jobs idiom is not satisfied"}
def rails_patterns_views_hotwire_decision(ok: bool) -> dict:
    """Decide the views_hotwire decision.

    Grounded in the rails_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"views_hotwire": bool, "reason": str}``.
    """
    if ok:
        return {"views_hotwire": True, "reason": "Prefer ViewComponent and Hotwire for server-rendered apps before a JS framework"}
    return {"views_hotwire": False, "reason": "the views_hotwire idiom is not satisfied"}
def rails_patterns_anti_god_controller_decision(clean: bool) -> dict:
    """Decide the rails_patterns anti-god_controller decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: god controllers past ~80 lines doing too much"}
    return {"clean": False, "reason": "anti-pattern present: god controllers past ~80 lines doing too much"}
def rails_patterns_anti_fat_model_decision(clean: bool) -> dict:
    """Decide the rails_patterns anti-fat_model decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: fat models with 30+ methods or orchestration logic"}
    return {"clean": False, "reason": "anti-pattern present: fat models with 30+ methods or orchestration logic"}
def rails_patterns_anti_callback_chain_decision(clean: bool) -> dict:
    """Decide the rails_patterns anti-callback_chain decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: callback chains hiding side effects"}
    return {"clean": False, "reason": "anti-pattern present: callback chains hiding side effects"}
def rails_patterns_anti_nested_attributes_complex_form_decision(clean: bool) -> dict:
    """Decide the rails_patterns anti-nested_attributes_complex_form decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: nested attributes for complex cross-model forms"}
    return {"clean": False, "reason": "anti-pattern present: nested attributes for complex cross-model forms"}
def rails_patterns_anti_default_scope_critical_decision(clean: bool) -> dict:
    """Decide the rails_patterns anti-default_scope_critical decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: default scopes silently excluding records on critical models"}
    return {"clean": False, "reason": "anti-pattern present: default scopes silently excluding records on critical models"}
def rails_patterns_anti_model_named_after_db_concept_decision(clean: bool) -> dict:
    """Decide the rails_patterns anti-model_named_after_db_concept decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: models named after database concepts instead of enums"}
    return {"clean": False, "reason": "anti-pattern present: models named after database concepts instead of enums"}
def rails_patterns_anti_js_before_hotwire_decision(clean: bool) -> dict:
    """Decide the rails_patterns anti-js_before_hotwire decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: reaching for a JS framework before Hotwire on server-rendered apps"}
    return {"clean": False, "reason": "anti-pattern present: reaching for a JS framework before Hotwire on server-rendered apps"}


@dataclass(frozen=True)
class RailsReview:
    """A deterministic Rails code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_rails_code(code: str) -> RailsReview:
    """Review Rails code: classify the area, detect anti-patterns,
    recommend a technique."""
    area = classify_pattern_area(code)
    return RailsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: RailsReview) -> str:
    """Render the Rails code review report."""
    lines = ["# Rails Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
