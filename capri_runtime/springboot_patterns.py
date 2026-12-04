"""Spring Boot patterns core (S406).

Deterministic, stdlib-only model of ECC's `springboot-patterns` skill:
REST API structure, repository pattern, service layer with transactions,
DTOs/validation, exception handling, caching, async processing, logging,
middleware/filters, pagination, retry, rate limiting, and production
defaults for scalable Java Spring Boot services. The skill ships Java
examples; the adoptable deterministic core is the **classification,
idiom selection, anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the pattern
  area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (logic in controllers, field injection, missing
  @Transactional on writes, trusting X-Forwarded-For, broad exception
  handling without logging, missing validation, missing cache eviction);
* ``SpringBootReview`` / ``review_springboot_code(code)`` -> a
  deterministic review combining area classification, detected
  anti-patterns, and idiom recommendations;
* ``format_review(review)`` -> render the review report.

The Spring Boot runtime is external; classification and detection are
fully deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_REST", "AREA_REPOSITORY", "AREA_SERVICES", "AREA_DTOS",
    "AREA_CACHING", "AREA_ASYNC", "AREA_LOGGING", "AREA_PRODUCTION",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "SpringBootReview", "review_springboot_code", "format_review",
"springboot_patterns_rest_api_decision", "springboot_patterns_repository_decision", "springboot_patterns_service_layer_decision", "springboot_patterns_dtos_validation_decision", "springboot_patterns_caching_decision", "springboot_patterns_async_processing_decision", "springboot_patterns_logging_decision", "springboot_patterns_production_defaults_decision", "springboot_patterns_anti_logic_in_controller_decision", "springboot_patterns_anti_field_injection_decision", "springboot_patterns_anti_missing_transactional_decision", "springboot_patterns_anti_trust_forwarded_for_decision", "springboot_patterns_anti_broad_exception_no_log_decision", "springboot_patterns_anti_missing_validation_decision", "springboot_patterns_anti_missing_cache_evict_decision", ]

AREA_REST = "rest_api"
AREA_REPOSITORY = "repository"
AREA_SERVICES = "service_layer"
AREA_DTOS = "dtos_validation"
AREA_CACHING = "caching"
AREA_ASYNC = "async_processing"
AREA_LOGGING = "logging"
AREA_PRODUCTION = "production_defaults"

PATTERN_AREAS: Dict[str, str] = {
    AREA_REST: "REST controllers, request mapping, pagination, sorting",
    AREA_REPOSITORY: "Spring Data JPA repositories, custom queries",
    AREA_SERVICES: "service layer, @Transactional, transactional boundaries",
    AREA_DTOS: "DTOs, records, bean validation annotations",
    AREA_CACHING: "@Cacheable, @CacheEvict, cache configuration",
    AREA_ASYNC: "@Async, CompletableFuture, background jobs",
    AREA_LOGGING: "SLF4J structured logging, request logging filters",
    AREA_PRODUCTION: "constructor injection, problem details, pool sizing, null-safety",
}

# Recommended technique per area.
IDIOMS: Dict[str, str] = {
    AREA_REST: "Keep controllers thin, use @Validated, and map DTOs with ResponseEntity",
    AREA_REPOSITORY: "Extend JpaRepository, write explicit @Query methods, and use Pageable for pagination",
    AREA_SERVICES: "Put business logic in @Service classes and mark write methods @Transactional",
    AREA_DTOS: "Use records with bean validation annotations for request/response DTOs",
    AREA_CACHING: "Use @Cacheable for reads and @CacheEvict on writes, with @EnableCaching",
    AREA_ASYNC: "Use @Async with CompletableFuture and keep handlers idempotent and observable",
    AREA_LOGGING: "Use SLF4J parameterized logging and a request-logging filter for observability",
    AREA_PRODUCTION: "Prefer constructor injection, enable problem details, size pools, and use readOnly transactions",
}

# Anti-pattern -> detection predicate over code text.
def _logic_in_controller(code: str) -> bool:
    # Scope the check to the controller class body: from a @Controller/@RestController
    # annotation through its class declaration, stopping at the next top-level class.
    lines = code.splitlines()
    in_controller = False
    seen_controller_class = False
    repo_call = re.compile(r"repo\.|\.save\(|\.saveAndFlush\(|\.delete\(", re.IGNORECASE)
    class_decl = re.compile(r"^\s*(public\s+)?(final\s+)?(class|interface|enum)\s+\w+")
    for line in lines:
        if re.search(r"@(RestController|Controller)\b", line, re.IGNORECASE):
            in_controller = True
            seen_controller_class = False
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


def _field_injection(code: str) -> bool:
    return bool(re.search(r"@(Autowired|Inject)\s*\n\s*(private|protected)\s+\w+\s+\w+\s*;", code, re.IGNORECASE))


def _missing_transactional(code: str) -> bool:
    return bool(re.search(r"@Service\b", code, re.IGNORECASE)) and bool(
        re.search(r"\.save\(|\.saveAndFlush\(|\.delete\(|\.update\(", code, re.IGNORECASE)
    ) and not bool(re.search(r"@Transactional", code, re.IGNORECASE))


def _trust_forwarded_for(code: str) -> bool:
    return bool(re.search(r"X-Forwarded-For", code, re.IGNORECASE)) and not bool(
        re.search(r"forward-headers-strategy|ForwardedHeaderFilter|getRemoteAddr", code, re.IGNORECASE)
    )


def _broad_exception_no_log(code: str) -> bool:
    return bool(re.search(r"catch\s*\(\s*Exception\s+ex\s*\)", code, re.IGNORECASE)) and not bool(
        re.search(r"log\.(error|warn)|logger\.(error|warn)", code, re.IGNORECASE)
    )


def _missing_validation(code: str) -> bool:
    return bool(re.search(r"@RequestBody", code, re.IGNORECASE)) and not bool(
        re.search(r"@Valid|@Validated|@NotNull|@NotBlank", code, re.IGNORECASE)
    )


def _missing_cache_evict(code: str) -> bool:
    return bool(re.search(r"@Cacheable", code, re.IGNORECASE)) and bool(
        re.search(r"\.save\(|\.delete\(", code, re.IGNORECASE)
    ) and not bool(re.search(r"@CacheEvict", code, re.IGNORECASE))


ANTI_PATTERNS: Dict[str, str] = {
    "logic_in_controller": "business logic inside controllers (should be in the service layer)",
    "field_injection": "field injection instead of constructor injection",
    "missing_transactional": "write method in a service without @Transactional",
    "trust_forwarded_for": "trusting X-Forwarded-For without trusted proxy configuration",
    "broad_exception_no_log": "broad exception catch without logging",
    "missing_validation": "@RequestBody without validation annotations",
    "missing_cache_evict": "cacheable reads without cache eviction on writes",
}
_ANTI_CHECKS = {
    "logic_in_controller": _logic_in_controller,
    "field_injection": _field_injection,
    "missing_transactional": _missing_transactional,
    "trust_forwarded_for": _trust_forwarded_for,
    "broad_exception_no_log": _broad_exception_no_log,
    "missing_validation": _missing_validation,
    "missing_cache_evict": _missing_cache_evict,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a Spring Boot pattern area.

    Matches keyword signals; defaults to rest_api for unrecognized input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_REST: ("rest api", "controller", "request mapping", "pagination", "sorting", "restcontroller", "getmapping"),
        AREA_REPOSITORY: ("repository", "spring data", "jpa", "jparepository", "custom query", "pageable"),
        AREA_SERVICES: ("service layer", "service", "transactional", "transaction", "business logic", "@service"),
        AREA_DTOS: ("dto", "dtos", "validation", "record", "bean validation", "notblank", "notnull"),
        AREA_CACHING: ("caching", "cache", "cacheable", "cacheevict", "enablecaching"),
        AREA_ASYNC: ("async", "completablefuture", "background job", "scheduled", "async processing"),
        AREA_LOGGING: ("logging", "slf4j", "logger", "logback", "request logging", "structured logging"),
        AREA_PRODUCTION: ("production defaults", "constructor injection", "problem details", "pool sizing", "null-safety", "readonly"),
    }
    for area in (AREA_REST, AREA_REPOSITORY, AREA_SERVICES, AREA_DTOS,
                 AREA_CACHING, AREA_ASYNC, AREA_LOGGING, AREA_PRODUCTION):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_REST


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_REST])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented Spring Boot anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def springboot_patterns_rest_api_decision(ok: bool) -> dict:
    """Decide the rest_api decision.

    Grounded in the springboot_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"rest_api": bool, "reason": str}``.
    """
    if ok:
        return {"rest_api": True, "reason": "Keep controllers thin, use @Validated, and map DTOs with ResponseEntity"}
    return {"rest_api": False, "reason": "the rest_api idiom is not satisfied"}
def springboot_patterns_repository_decision(ok: bool) -> dict:
    """Decide the repository decision.

    Grounded in the springboot_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"repository": bool, "reason": str}``.
    """
    if ok:
        return {"repository": True, "reason": "Extend JpaRepository, write explicit @Query methods, and use Pageable for pagination"}
    return {"repository": False, "reason": "the repository idiom is not satisfied"}
def springboot_patterns_service_layer_decision(ok: bool) -> dict:
    """Decide the service_layer decision.

    Grounded in the springboot_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"service_layer": bool, "reason": str}``.
    """
    if ok:
        return {"service_layer": True, "reason": "Put business logic in @Service classes and mark write methods @Transactional"}
    return {"service_layer": False, "reason": "the service_layer idiom is not satisfied"}
def springboot_patterns_dtos_validation_decision(ok: bool) -> dict:
    """Decide the dtos_validation decision.

    Grounded in the springboot_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dtos_validation": bool, "reason": str}``.
    """
    if ok:
        return {"dtos_validation": True, "reason": "Use records with bean validation annotations for request/response DTOs"}
    return {"dtos_validation": False, "reason": "the dtos_validation idiom is not satisfied"}
def springboot_patterns_caching_decision(ok: bool) -> dict:
    """Decide the caching decision.

    Grounded in the springboot_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"caching": bool, "reason": str}``.
    """
    if ok:
        return {"caching": True, "reason": "Use @Cacheable for reads and @CacheEvict on writes, with @EnableCaching"}
    return {"caching": False, "reason": "the caching idiom is not satisfied"}
def springboot_patterns_async_processing_decision(ok: bool) -> dict:
    """Decide the async_processing decision.

    Grounded in the springboot_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"async_processing": bool, "reason": str}``.
    """
    if ok:
        return {"async_processing": True, "reason": "Use @Async with CompletableFuture and keep handlers idempotent and observable"}
    return {"async_processing": False, "reason": "the async_processing idiom is not satisfied"}
def springboot_patterns_logging_decision(ok: bool) -> dict:
    """Decide the logging decision.

    Grounded in the springboot_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"logging": bool, "reason": str}``.
    """
    if ok:
        return {"logging": True, "reason": "Use SLF4J parameterized logging and a request-logging filter for observability"}
    return {"logging": False, "reason": "the logging idiom is not satisfied"}
def springboot_patterns_production_defaults_decision(ok: bool) -> dict:
    """Decide the production_defaults decision.

    Grounded in the springboot_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"production_defaults": bool, "reason": str}``.
    """
    if ok:
        return {"production_defaults": True, "reason": "Prefer constructor injection, enable problem details, size pools, and use readOnly transactions"}
    return {"production_defaults": False, "reason": "the production_defaults idiom is not satisfied"}
def springboot_patterns_anti_logic_in_controller_decision(clean: bool) -> dict:
    """Decide the springboot_patterns anti-logic_in_controller decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: business logic inside controllers (should be in the service layer)"}
    return {"clean": False, "reason": "anti-pattern present: business logic inside controllers (should be in the service layer)"}
def springboot_patterns_anti_field_injection_decision(clean: bool) -> dict:
    """Decide the springboot_patterns anti-field_injection decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: field injection instead of constructor injection"}
    return {"clean": False, "reason": "anti-pattern present: field injection instead of constructor injection"}
def springboot_patterns_anti_missing_transactional_decision(clean: bool) -> dict:
    """Decide the springboot_patterns anti-missing_transactional decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: write method in a service without @Transactional"}
    return {"clean": False, "reason": "anti-pattern present: write method in a service without @Transactional"}
def springboot_patterns_anti_trust_forwarded_for_decision(clean: bool) -> dict:
    """Decide the springboot_patterns anti-trust_forwarded_for decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: trusting X-Forwarded-For without trusted proxy configuration"}
    return {"clean": False, "reason": "anti-pattern present: trusting X-Forwarded-For without trusted proxy configuration"}
def springboot_patterns_anti_broad_exception_no_log_decision(clean: bool) -> dict:
    """Decide the springboot_patterns anti-broad_exception_no_log decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: broad exception catch without logging"}
    return {"clean": False, "reason": "anti-pattern present: broad exception catch without logging"}
def springboot_patterns_anti_missing_validation_decision(clean: bool) -> dict:
    """Decide the springboot_patterns anti-missing_validation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: @RequestBody without validation annotations"}
    return {"clean": False, "reason": "anti-pattern present: @RequestBody without validation annotations"}
def springboot_patterns_anti_missing_cache_evict_decision(clean: bool) -> dict:
    """Decide the springboot_patterns anti-missing_cache_evict decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: cacheable reads without cache eviction on writes"}
    return {"clean": False, "reason": "anti-pattern present: cacheable reads without cache eviction on writes"}


@dataclass(frozen=True)
class SpringBootReview:
    """A deterministic Spring Boot code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_springboot_code(code: str) -> SpringBootReview:
    """Review Spring Boot code: classify the area, detect anti-patterns,
    recommend a technique."""
    area = classify_pattern_area(code)
    return SpringBootReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: SpringBootReview) -> str:
    """Render the Spring Boot code review report."""
    lines = ["# Spring Boot Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
