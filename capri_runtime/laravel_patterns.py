"""Laravel patterns core (S407).

Deterministic, stdlib-only model of ECC's `laravel-patterns` skill:
project structure, routing/controllers, Eloquent models, service/actions
layer, form requests/validation, API resources, events/jobs/queues,
caching, transactions, migrations, and configuration for production
Laravel applications. The skill ships PHP examples; the adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the pattern
  area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (logic in controllers, missing eager loading / N+1,
  multi-step writes without a transaction, missing validation, missing
  cache invalidation, hardcoded secrets, missing authorization);
* ``LaravelReview`` / ``review_laravel_code(code)`` -> a deterministic
  review combining area classification, detected anti-patterns, and
  idiom recommendations;
* ``format_review(review)`` -> render the review report.

The Laravel runtime is external; classification and detection are fully
deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_STRUCTURE", "AREA_ROUTING", "AREA_MODELS", "AREA_SERVICES",
    "AREA_VALIDATION", "AREA_RESOURCES", "AREA_QUEUES", "AREA_CACHING",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "LaravelReview", "review_laravel_code", "format_review",
"laravel_patterns_project_structure_decision", "laravel_patterns_routing_controllers_decision", "laravel_patterns_eloquent_models_decision", "laravel_patterns_service_actions_decision", "laravel_patterns_validation_decision", "laravel_patterns_api_resources_decision", "laravel_patterns_queues_events_jobs_decision", "laravel_patterns_caching_decision", "laravel_patterns_anti_logic_in_controller_decision", "laravel_patterns_anti_missing_eager_loading_decision", "laravel_patterns_anti_missing_transactional_decision", "laravel_patterns_anti_missing_validation_decision", "laravel_patterns_anti_missing_cache_invalidation_decision", "laravel_patterns_anti_hardcoded_secret_decision", "laravel_patterns_anti_missing_authorization_decision", ]

AREA_STRUCTURE = "project_structure"
AREA_ROUTING = "routing_controllers"
AREA_MODELS = "eloquent_models"
AREA_SERVICES = "service_actions"
AREA_VALIDATION = "validation"
AREA_RESOURCES = "api_resources"
AREA_QUEUES = "queues_events_jobs"
AREA_CACHING = "caching"

PATTERN_AREAS: Dict[str, str] = {
    AREA_STRUCTURE: "conventional Laravel layout and layer boundaries",
    AREA_ROUTING: "routing, route-model binding, resource controllers, middleware",
    AREA_MODELS: "Eloquent models, casts, scopes, relationships, eager loading",
    AREA_SERVICES: "service layer, single-purpose actions, transaction boundaries",
    AREA_VALIDATION: "form requests, validation rules, input-to-DTO transformation",
    AREA_RESOURCES: "API resources, response shape, pagination",
    AREA_QUEUES: "events, jobs, queues, idempotent handlers",
    AREA_CACHING: "cache read-heavy endpoints, tag-based invalidation",
}

# Recommended technique per area.
IDIOMS: Dict[str, str] = {
    AREA_STRUCTURE: "Use the conventional app/ layout with clear layer boundaries (Http, Services/Actions, Models)",
    AREA_ROUTING: "Prefer route-model binding and resource controllers with scoped bindings for nesting",
    AREA_MODELS: "Use typed casts, scopes, and with() eager loading to keep Eloquent domain logic consistent",
    AREA_SERVICES: "Keep controllers thin and orchestrate via services/actions with DB::transaction for multi-step writes",
    AREA_VALIDATION: "Keep validation in FormRequest rules and transform validated input to DTOs",
    AREA_RESOURCES: "Wrap API responses in resources with consistent shape and pagination meta",
    AREA_QUEUES: "Emit domain events for side effects and dispatch idempotent queued jobs with retries",
    AREA_CACHING: "Cache read-heavy endpoints and invalidate on model events, using tags for related data",
}

# Anti-pattern -> detection predicate over code text.
def _logic_in_controller(code: str) -> bool:
    # Controller class body doing direct DB/Eloquent writes instead of an action/service.
    lines = code.splitlines()
    in_controller = False
    seen_controller_class = False
    repo_call = re.compile(
        r"::(query|create|update|delete|first|find|where|with|get)\s*\(|->(save|update|delete)\s*\(",
        re.IGNORECASE,
    )
    class_decl = re.compile(r"^\s*(final\s+)?class\s+\w+")
    for line in lines:
        if re.search(r"class\s+\w*Controller\s", line, re.IGNORECASE):
            in_controller = True
            seen_controller_class = True
            continue
        if in_controller:
            if class_decl.match(line):
                if not seen_controller_class:
                    seen_controller_class = True
                else:
                    in_controller = False
                continue
            if repo_call.search(line):
                return True
    return False


def _missing_eager_loading(code: str) -> bool:
    return bool(re.search(r"->get\(\)|->paginate\(", code, re.IGNORECASE)) and bool(
        re.search(r"->with\s*\(|->with\(\s*\[", code, re.IGNORECASE)
    ) is False


def _missing_transactional(code: str) -> bool:
    return bool(re.search(r"->update\s*\(|->delete\s*\(|->save\s*\(", code, re.IGNORECASE)) and bool(
        re.search(r"->update\s*\(|->delete\s*\(|->save\s*\(", code, re.IGNORECASE)
    ) and not bool(re.search(r"DB::transaction|->transaction\s*\(", code, re.IGNORECASE))


def _missing_validation(code: str) -> bool:
    return bool(re.search(r"function\s+store\s*\(|function\s+update\s*\(", code, re.IGNORECASE)) and not bool(
        re.search(r"FormRequest|->rules\s*\(|Validated|validated\s*\(|\$request->validate|\w+Request\b", code, re.IGNORECASE)
    )


def _missing_cache_invalidation(code: str) -> bool:
    return bool(re.search(r"Cache::|->remember|->cache|@cache|cache\.", code, re.IGNORECASE)) and bool(
        re.search(r"->save\s*\(|->update\s*\(|->create\s*\(|->delete\s*\(", code, re.IGNORECASE)
    ) and not bool(re.search(r"Cache::forget|->flush|cache\.flush|Cache::tag", code, re.IGNORECASE))


def _hardcoded_secret(code: str) -> bool:
    return bool(re.search(
        r"(api_key|api_secret|password|secret|token)\s*=\s*['\"][A-Za-z0-9_\-]{12,}['\"]",
        code, re.IGNORECASE,
    ))


def _missing_authorization(code: str) -> bool:
    return bool(re.search(r"function\s+(show|update|destroy|edit)\s*\(", code, re.IGNORECASE)) and not bool(
        re.search(r"->authorize\s*\(|\$this->authorize|authorize\s*\(|Gate::|->can\s*\(|->canUse|policies", code, re.IGNORECASE)
    )


ANTI_PATTERNS: Dict[str, str] = {
    "logic_in_controller": "business/DB logic inside controllers (should be in services/actions)",
    "missing_eager_loading": "Eloquent get/paginate without with() eager loading (N+1 risk)",
    "missing_transactional": "multi-step writes without DB::transaction",
    "missing_validation": "controller write method without form request validation",
    "missing_cache_invalidation": "cached reads without cache invalidation on writes",
    "hardcoded_secret": "hardcoded secret/token value in source",
    "missing_authorization": "read/update/destroy controller method without authorization",
}
_ANTI_CHECKS = {
    "logic_in_controller": _logic_in_controller,
    "missing_eager_loading": _missing_eager_loading,
    "missing_transactional": _missing_transactional,
    "missing_validation": _missing_validation,
    "missing_cache_invalidation": _missing_cache_invalidation,
    "hardcoded_secret": _hardcoded_secret,
    "missing_authorization": _missing_authorization,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a Laravel pattern area.

    Matches keyword signals; defaults to project_structure for unrecognized
    input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_STRUCTURE: ("project structure", "layout", "directory", "app/", "layer boundaries", "folder structure"),
        AREA_ROUTING: ("routing", "route", "route-model", "controller", "middleware", "resource controller", "scoped bindings", "apiresource"),
        AREA_MODELS: ("eloquent", "model", "casts", "scope", "relationship", "eager loading", "with()", "soft deletes", "global scope"),
        AREA_SERVICES: ("service layer", "service", "action", "transaction", "db::transaction", "orchestration", "use case"),
        AREA_VALIDATION: ("form request", "validation rules", "request validation", "rules", "dto", "validated", "formrequest"),
        AREA_RESOURCES: ("api resource", "response", "pagination", "resource", "response shape", "meta"),
        AREA_QUEUES: ("queue", "event", "job", "background job", "idempotent", "retry", "backoff"),
        AREA_CACHING: ("caching", "cache", "invalidation", "cache tags", "remember"),
    }
    for area in (AREA_STRUCTURE, AREA_ROUTING, AREA_MODELS, AREA_SERVICES,
                 AREA_VALIDATION, AREA_RESOURCES, AREA_QUEUES, AREA_CACHING):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_STRUCTURE


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_STRUCTURE])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented Laravel anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def laravel_patterns_project_structure_decision(ok: bool) -> dict:
    """Decide the project_structure decision.

    Grounded in the laravel_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"project_structure": bool, "reason": str}``.
    """
    if ok:
        return {"project_structure": True, "reason": "Use the conventional app/ layout with clear layer boundaries (Http, Services/Actions, Models)"}
    return {"project_structure": False, "reason": "the project_structure idiom is not satisfied"}
def laravel_patterns_routing_controllers_decision(ok: bool) -> dict:
    """Decide the routing_controllers decision.

    Grounded in the laravel_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"routing_controllers": bool, "reason": str}``.
    """
    if ok:
        return {"routing_controllers": True, "reason": "Prefer route-model binding and resource controllers with scoped bindings for nesting"}
    return {"routing_controllers": False, "reason": "the routing_controllers idiom is not satisfied"}
def laravel_patterns_eloquent_models_decision(ok: bool) -> dict:
    """Decide the eloquent_models decision.

    Grounded in the laravel_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"eloquent_models": bool, "reason": str}``.
    """
    if ok:
        return {"eloquent_models": True, "reason": "Use typed casts, scopes, and with() eager loading to keep Eloquent domain logic consistent"}
    return {"eloquent_models": False, "reason": "the eloquent_models idiom is not satisfied"}
def laravel_patterns_service_actions_decision(ok: bool) -> dict:
    """Decide the service_actions decision.

    Grounded in the laravel_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"service_actions": bool, "reason": str}``.
    """
    if ok:
        return {"service_actions": True, "reason": "Keep controllers thin and orchestrate via services/actions with DB::transaction for multi-step writes"}
    return {"service_actions": False, "reason": "the service_actions idiom is not satisfied"}
def laravel_patterns_validation_decision(ok: bool) -> dict:
    """Decide the validation decision.

    Grounded in the laravel_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"validation": bool, "reason": str}``.
    """
    if ok:
        return {"validation": True, "reason": "Keep validation in FormRequest rules and transform validated input to DTOs"}
    return {"validation": False, "reason": "the validation idiom is not satisfied"}
def laravel_patterns_api_resources_decision(ok: bool) -> dict:
    """Decide the api_resources decision.

    Grounded in the laravel_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"api_resources": bool, "reason": str}``.
    """
    if ok:
        return {"api_resources": True, "reason": "Wrap API responses in resources with consistent shape and pagination meta"}
    return {"api_resources": False, "reason": "the api_resources idiom is not satisfied"}
def laravel_patterns_queues_events_jobs_decision(ok: bool) -> dict:
    """Decide the queues_events_jobs decision.

    Grounded in the laravel_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"queues_events_jobs": bool, "reason": str}``.
    """
    if ok:
        return {"queues_events_jobs": True, "reason": "Emit domain events for side effects and dispatch idempotent queued jobs with retries"}
    return {"queues_events_jobs": False, "reason": "the queues_events_jobs idiom is not satisfied"}
def laravel_patterns_caching_decision(ok: bool) -> dict:
    """Decide the caching decision.

    Grounded in the laravel_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"caching": bool, "reason": str}``.
    """
    if ok:
        return {"caching": True, "reason": "Cache read-heavy endpoints and invalidate on model events, using tags for related data"}
    return {"caching": False, "reason": "the caching idiom is not satisfied"}
def laravel_patterns_anti_logic_in_controller_decision(clean: bool) -> dict:
    """Decide the laravel_patterns anti-logic_in_controller decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: business/DB logic inside controllers (should be in services/actions)"}
    return {"clean": False, "reason": "anti-pattern present: business/DB logic inside controllers (should be in services/actions)"}
def laravel_patterns_anti_missing_eager_loading_decision(clean: bool) -> dict:
    """Decide the laravel_patterns anti-missing_eager_loading decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Eloquent get/paginate without with() eager loading (N+1 risk)"}
    return {"clean": False, "reason": "anti-pattern present: Eloquent get/paginate without with() eager loading (N+1 risk)"}
def laravel_patterns_anti_missing_transactional_decision(clean: bool) -> dict:
    """Decide the laravel_patterns anti-missing_transactional decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: multi-step writes without DB::transaction"}
    return {"clean": False, "reason": "anti-pattern present: multi-step writes without DB::transaction"}
def laravel_patterns_anti_missing_validation_decision(clean: bool) -> dict:
    """Decide the laravel_patterns anti-missing_validation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: controller write method without form request validation"}
    return {"clean": False, "reason": "anti-pattern present: controller write method without form request validation"}
def laravel_patterns_anti_missing_cache_invalidation_decision(clean: bool) -> dict:
    """Decide the laravel_patterns anti-missing_cache_invalidation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: cached reads without cache invalidation on writes"}
    return {"clean": False, "reason": "anti-pattern present: cached reads without cache invalidation on writes"}
def laravel_patterns_anti_hardcoded_secret_decision(clean: bool) -> dict:
    """Decide the laravel_patterns anti-hardcoded_secret decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: hardcoded secret/token value in source"}
    return {"clean": False, "reason": "anti-pattern present: hardcoded secret/token value in source"}
def laravel_patterns_anti_missing_authorization_decision(clean: bool) -> dict:
    """Decide the laravel_patterns anti-missing_authorization decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: read/update/destroy controller method without authorization"}
    return {"clean": False, "reason": "anti-pattern present: read/update/destroy controller method without authorization"}


@dataclass(frozen=True)
class LaravelReview:
    """A deterministic Laravel code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_laravel_code(code: str) -> LaravelReview:
    """Review Laravel code: classify the area, detect anti-patterns,
    recommend a technique."""
    area = classify_pattern_area(code)
    return LaravelReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: LaravelReview) -> str:
    """Render the Laravel code review report."""
    lines = ["# Laravel Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
