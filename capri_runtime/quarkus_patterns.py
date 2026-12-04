"""Quarkus patterns core (S409).

Deterministic, stdlib-only model of ECC's `quarkus-patterns` skill:
Quarkus 3.x architecture and API patterns for cloud-native,
event-driven services with Apache Camel — service layer with
multiple dependencies, RESTful API design, Panache data access, CDI
services, DTOs and validation, exception mapping, caching, async
processing (CompletableFuture), Camel messaging, configuration, and
health checks. The skill ships Java/YAML examples; the adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the pattern
  area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (logic in resources, missing @Transactional on writes,
  missing @Valid validation, broad exceptions without logging, field
  injection, hardcoded config secrets, missing cache invalidation);
* ``QuarkusReview`` / ``review_quarkus_code(code)`` -> a deterministic
  review combining area classification, detected anti-patterns, and
  idiom recommendations;
* ``format_review(review)`` -> render the review report.

The Quarkus runtime is external; classification and detection are fully
deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_SERVICES", "AREA_REST", "AREA_REPOSITORY", "AREA_VALIDATION",
    "AREA_EXCEPTIONS", "AREA_CACHING", "AREA_ASYNC", "AREA_CONFIG",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "QuarkusReview", "review_quarkus_code", "format_review",
"quarkus_patterns_service_layer_decision", "quarkus_patterns_rest_api_decision", "quarkus_patterns_repository_decision", "quarkus_patterns_dtos_validation_decision", "quarkus_patterns_exception_mapping_decision", "quarkus_patterns_caching_decision", "quarkus_patterns_async_camel_decision", "quarkus_patterns_configuration_decision", "quarkus_patterns_anti_logic_in_resource_decision", "quarkus_patterns_anti_missing_transactional_decision", "quarkus_patterns_anti_missing_validation_decision", "quarkus_patterns_anti_broad_exception_no_log_decision", "quarkus_patterns_anti_field_injection_decision", "quarkus_patterns_anti_hardcoded_config_decision", "quarkus_patterns_anti_missing_cache_invalidation_decision", ]

AREA_SERVICES = "service_layer"
AREA_REST = "rest_api"
AREA_REPOSITORY = "repository"
AREA_VALIDATION = "dtos_validation"
AREA_EXCEPTIONS = "exception_mapping"
AREA_CACHING = "caching"
AREA_ASYNC = "async_camel"
AREA_CONFIG = "configuration"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SERVICES: "service layer, constructor injection, @Transactional, event tracking",
    AREA_REST: "REST resources, JAX-RS, request mapping, pagination",
    AREA_REPOSITORY: "Panache repository, data access, find/persist",
    AREA_VALIDATION: "DTOs, bean validation, @Valid, exception mappers",
    AREA_EXCEPTIONS: "ExceptionMapper, exception-to-response mapping",
    AREA_CACHING: "@CacheResult, @CacheInvalidate, cache configuration",
    AREA_ASYNC: "CompletableFuture, Camel routes, message publishing",
    AREA_CONFIG: "YAML config, profiles, @ConfigProperty, health checks",
}

# Recommended technique per area.
IDIOMS: Dict[str, str] = {
    AREA_SERVICES: "Use @ApplicationScoped services with constructor injection and @Transactional on writes",
    AREA_REST: "Keep resources thin, validate with @Valid, and map responses with proper status codes",
    AREA_REPOSITORY: "Use the Panache Repository pattern with typed find/persist queries",
    AREA_VALIDATION: "Use records with bean validation annotations and @Valid at the resource layer",
    AREA_EXCEPTIONS: "Map exceptions to HTTP responses with @Provider ExceptionMappers and log unexpected ones",
    AREA_CACHING: "Use @CacheResult for reads and @CacheInvalidate/@CacheInvalidateAll on writes",
    AREA_ASYNC: "Use CompletableFuture for non-blocking I/O and Camel routes for message routing",
    AREA_CONFIG: "Externalize config to YAML with profile-aware @ConfigProperty and environment variables",
}

# Anti-pattern -> detection predicate over code text.
def _logic_in_resource(code: str) -> bool:
    # A JAX-RS @Path resource class doing direct persistence/repo work.
    lines = code.splitlines()
    in_resource = False
    seen_resource_class = False
    repo_call = re.compile(r"\.persist\s*\(|\.find\s*\(|\.update\s*\(|\.delete\s*\(|repo\.|repository\.", re.IGNORECASE)
    class_decl = re.compile(r"^\s*(public\s+)?(final\s+)?class\s+\w+")
    for line in lines:
        if re.search(r"class\s+\w*Resource\s", line, re.IGNORECASE) and re.search(r"@Path|@GET|@POST", code, re.IGNORECASE):
            in_resource = True
            seen_resource_class = True
            continue
        if in_resource:
            if class_decl.match(line):
                if not seen_resource_class:
                    seen_resource_class = True
                else:
                    in_resource = False
                continue
            if repo_call.search(line):
                return True
    return False


def _missing_transactional(code: str) -> bool:
    return bool(re.search(r"\.persist\s*\(|\.update\s*\(|\.delete\s*\(", code, re.IGNORECASE)) and bool(
        re.search(r"@ApplicationScoped|@Service|class\s+\w*Service", code, re.IGNORECASE)
    ) and not bool(re.search(r"@Transactional", code, re.IGNORECASE))


def _missing_validation(code: str) -> bool:
    return bool(re.search(r"@POST|public\s+Response\s+create\s*\(", code, re.IGNORECASE)) and bool(
        re.search(r"@RequestBody|@BeanParam|request\s*\)", code, re.IGNORECASE)
    ) and not bool(re.search(r"@Valid|@Validated|@NotNull|@NotBlank", code, re.IGNORECASE))


def _broad_exception_no_log(code: str) -> bool:
    return bool(re.search(r"catch\s*\(\s*Exception\s+\w+\s*\)", code, re.IGNORECASE)) and not bool(
        re.search(r"log\.(error|warn)|logger\.(error|warn)", code, re.IGNORECASE)
    )


def _field_injection(code: str) -> bool:
    return bool(re.search(r"@Inject\s*\n\s*(private|protected)\s+\w+\s+\w+\s*;", code, re.IGNORECASE))


def _hardcoded_config(code: str) -> bool:
    return bool(re.search(
        r"(password|secret|api[_-]?key|token)\s*:\s*['\"]?[A-Za-z0-9_\-]{12,}['\"]?",
        code, re.IGNORECASE,
    ))


def _missing_cache_invalidation(code: str) -> bool:
    return bool(re.search(r"@CacheResult", code, re.IGNORECASE)) and bool(
        re.search(r"\.persist\s*\(|\.update\s*\(|\.delete\s*\(|@CacheInvalidate", code, re.IGNORECASE)
    ) and not bool(re.search(r"@CacheInvalidate|@CacheInvalidateAll", code, re.IGNORECASE))


ANTI_PATTERNS: Dict[str, str] = {
    "logic_in_resource": "business/persistence logic inside a REST resource (should be in a service)",
    "missing_transactional": "write method in a service without @Transactional",
    "missing_validation": "@POST create without @Valid validation",
    "broad_exception_no_log": "broad exception catch without logging",
    "field_injection": "field injection via @Inject instead of constructor injection",
    "hardcoded_config": "hardcoded secret/token value in configuration",
    "missing_cache_invalidation": "@CacheResult reads without @CacheInvalidate on writes",
}
_ANTI_CHECKS = {
    "logic_in_resource": _logic_in_resource,
    "missing_transactional": _missing_transactional,
    "missing_validation": _missing_validation,
    "broad_exception_no_log": _broad_exception_no_log,
    "field_injection": _field_injection,
    "hardcoded_config": _hardcoded_config,
    "missing_cache_invalidation": _missing_cache_invalidation,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a Quarkus pattern area.

    Matches keyword signals; defaults to service_layer for unrecognized
    input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_SERVICES: ("service layer", "service", "applicationscoped", "transactional", "constructor injection", "event service", "event tracking"),
        AREA_REST: ("rest api", "rest", "jax-rs", "resource", "request mapping", "pagination", "resteasy", "@path"),
        AREA_REPOSITORY: ("repository", "panache", "data access", "persist", "find query", "hibernate"),
        AREA_VALIDATION: ("dto", "dtos", "validation", "bean validation", "@valid", "notblank", "notnull", "record"),
        AREA_EXCEPTIONS: ("exception mapping", "exceptionmapper", "exception", "error response", "provider"),
        AREA_CACHING: ("caching", "cache", "cacheresult", "cacheinvalidate", "cacheinvalidateall"),
        AREA_ASYNC: ("async", "completablefuture", "camel", "route", "message", "rabbitmq", "producertemplate"),
        AREA_CONFIG: ("configuration", "config", "yaml", "profile", "configproperty", "health check", "environment variable"),
    }
    for area in (AREA_SERVICES, AREA_REST, AREA_REPOSITORY, AREA_VALIDATION,
                 AREA_EXCEPTIONS, AREA_CACHING, AREA_ASYNC, AREA_CONFIG):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SERVICES


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_SERVICES])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented Quarkus anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def quarkus_patterns_service_layer_decision(ok: bool) -> dict:
    """Decide the service_layer decision.

    Grounded in the quarkus_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"service_layer": bool, "reason": str}``.
    """
    if ok:
        return {"service_layer": True, "reason": "Use @ApplicationScoped services with constructor injection and @Transactional on writes"}
    return {"service_layer": False, "reason": "the service_layer idiom is not satisfied"}
def quarkus_patterns_rest_api_decision(ok: bool) -> dict:
    """Decide the rest_api decision.

    Grounded in the quarkus_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"rest_api": bool, "reason": str}``.
    """
    if ok:
        return {"rest_api": True, "reason": "Keep resources thin, validate with @Valid, and map responses with proper status codes"}
    return {"rest_api": False, "reason": "the rest_api idiom is not satisfied"}
def quarkus_patterns_repository_decision(ok: bool) -> dict:
    """Decide the repository decision.

    Grounded in the quarkus_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"repository": bool, "reason": str}``.
    """
    if ok:
        return {"repository": True, "reason": "Use the Panache Repository pattern with typed find/persist queries"}
    return {"repository": False, "reason": "the repository idiom is not satisfied"}
def quarkus_patterns_dtos_validation_decision(ok: bool) -> dict:
    """Decide the dtos_validation decision.

    Grounded in the quarkus_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dtos_validation": bool, "reason": str}``.
    """
    if ok:
        return {"dtos_validation": True, "reason": "Use records with bean validation annotations and @Valid at the resource layer"}
    return {"dtos_validation": False, "reason": "the dtos_validation idiom is not satisfied"}
def quarkus_patterns_exception_mapping_decision(ok: bool) -> dict:
    """Decide the exception_mapping decision.

    Grounded in the quarkus_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"exception_mapping": bool, "reason": str}``.
    """
    if ok:
        return {"exception_mapping": True, "reason": "Map exceptions to HTTP responses with @Provider ExceptionMappers and log unexpected ones"}
    return {"exception_mapping": False, "reason": "the exception_mapping idiom is not satisfied"}
def quarkus_patterns_caching_decision(ok: bool) -> dict:
    """Decide the caching decision.

    Grounded in the quarkus_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"caching": bool, "reason": str}``.
    """
    if ok:
        return {"caching": True, "reason": "Use @CacheResult for reads and @CacheInvalidate/@CacheInvalidateAll on writes"}
    return {"caching": False, "reason": "the caching idiom is not satisfied"}
def quarkus_patterns_async_camel_decision(ok: bool) -> dict:
    """Decide the async_camel decision.

    Grounded in the quarkus_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"async_camel": bool, "reason": str}``.
    """
    if ok:
        return {"async_camel": True, "reason": "Use CompletableFuture for non-blocking I/O and Camel routes for message routing"}
    return {"async_camel": False, "reason": "the async_camel idiom is not satisfied"}
def quarkus_patterns_configuration_decision(ok: bool) -> dict:
    """Decide the configuration decision.

    Grounded in the quarkus_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"configuration": bool, "reason": str}``.
    """
    if ok:
        return {"configuration": True, "reason": "Externalize config to YAML with profile-aware @ConfigProperty and environment variables"}
    return {"configuration": False, "reason": "the configuration idiom is not satisfied"}
def quarkus_patterns_anti_logic_in_resource_decision(clean: bool) -> dict:
    """Decide the quarkus_patterns anti-logic_in_resource decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: business/persistence logic inside a REST resource (should be in a service)"}
    return {"clean": False, "reason": "anti-pattern present: business/persistence logic inside a REST resource (should be in a service)"}
def quarkus_patterns_anti_missing_transactional_decision(clean: bool) -> dict:
    """Decide the quarkus_patterns anti-missing_transactional decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: write method in a service without @Transactional"}
    return {"clean": False, "reason": "anti-pattern present: write method in a service without @Transactional"}
def quarkus_patterns_anti_missing_validation_decision(clean: bool) -> dict:
    """Decide the quarkus_patterns anti-missing_validation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: @POST create without @Valid validation"}
    return {"clean": False, "reason": "anti-pattern present: @POST create without @Valid validation"}
def quarkus_patterns_anti_broad_exception_no_log_decision(clean: bool) -> dict:
    """Decide the quarkus_patterns anti-broad_exception_no_log decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: broad exception catch without logging"}
    return {"clean": False, "reason": "anti-pattern present: broad exception catch without logging"}
def quarkus_patterns_anti_field_injection_decision(clean: bool) -> dict:
    """Decide the quarkus_patterns anti-field_injection decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: field injection via @Inject instead of constructor injection"}
    return {"clean": False, "reason": "anti-pattern present: field injection via @Inject instead of constructor injection"}
def quarkus_patterns_anti_hardcoded_config_decision(clean: bool) -> dict:
    """Decide the quarkus_patterns anti-hardcoded_config decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: hardcoded secret/token value in configuration"}
    return {"clean": False, "reason": "anti-pattern present: hardcoded secret/token value in configuration"}
def quarkus_patterns_anti_missing_cache_invalidation_decision(clean: bool) -> dict:
    """Decide the quarkus_patterns anti-missing_cache_invalidation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: @CacheResult reads without @CacheInvalidate on writes"}
    return {"clean": False, "reason": "anti-pattern present: @CacheResult reads without @CacheInvalidate on writes"}


@dataclass(frozen=True)
class QuarkusReview:
    """A deterministic Quarkus code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_quarkus_code(code: str) -> QuarkusReview:
    """Review Quarkus code: classify the area, detect anti-patterns,
    recommend a technique."""
    area = classify_pattern_area(code)
    return QuarkusReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: QuarkusReview) -> str:
    """Render the Quarkus code review report."""
    lines = ["# Quarkus Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
