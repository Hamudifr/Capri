"""NestJS architecture patterns core (S391).

Deterministic, stdlib-only model of ECC's `nestjs-patterns` skill: modules,
controllers, providers, DTO validation, guards, interceptors, config,
exception filters, persistence, testing, and production-grade TypeScript
backend patterns. The skill ships code examples and prose; the adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the NestJS
  pattern area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (missing global validation, returning ORM entities,
  business logic in controllers, public API without auth, entity leak,
  per-route validation, controller-coordinated transactions);
* ``NestReview`` / ``review_nest_code(code)`` -> a deterministic review
  combining area classification, detected anti-patterns, and idiom
  recommendations;
* ``format_review(review)`` -> render the review report.

The NestJS build is external; classification and detection are fully
deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_STRUCTURE", "AREA_BOOTSTRAP", "AREA_MODULES", "AREA_DTO",
    "AREA_AUTH", "AREA_EXCEPTIONS", "AREA_CONFIG", "AREA_PERSISTENCE",
    "AREA_TESTING", "AREA_PRODUCTION",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "NestReview", "review_nest_code", "format_review",
]

AREA_STRUCTURE = "project_structure"
AREA_BOOTSTRAP = "bootstrap_validation"
AREA_MODULES = "modules_controllers_providers"
AREA_DTO = "dto_validation"
AREA_AUTH = "auth_guards"
AREA_EXCEPTIONS = "exception_filters"
AREA_CONFIG = "config_environment"
AREA_PERSISTENCE = "persistence_transactions"
AREA_TESTING = "testing"
AREA_PRODUCTION = "production_defaults"

PATTERN_AREAS: Dict[str, str] = {
    AREA_STRUCTURE: "domain code in feature modules; cross-cutting code in common",
    AREA_BOOTSTRAP: "global validation pipe, interceptors, filters wired at boot",
    AREA_MODULES: "thin controllers, business logic in injectable services, exports only needed providers",
    AREA_DTO: "class-validator DTOs; dedicated response DTOs; no entity leakage",
    AREA_AUTH: "module-local guards, coarse access rules in guards, resource auth in services",
    AREA_EXCEPTIONS: "one consistent error envelope; framework exceptions for client errors",
    AREA_CONFIG: "env validated at boot; typed config helpers; dev/prod split",
    AREA_PERSISTENCE: "repository/ORM behind providers; transactional workflows in services",
    AREA_TESTING: "unit-test providers in isolation; reuse global pipes/filters in tests",
    AREA_PRODUCTION: "structured logging, health checks, explicit rate limiting/auth/audit",
}

# Recommended technique per area.
IDIOMS: Dict[str, str] = {
    AREA_STRUCTURE: "Keep domain code inside feature modules and cross-cutting code in common/",
    AREA_BOOTSTRAP: "Enable whitelist/forbidNonWhitelisted globally and wire pipes/interceptors/filters once at boot",
    AREA_MODULES: "Keep controllers thin; put business logic in injectable services; export only needed providers",
    AREA_DTO: "Validate every request DTO with class-validator and return dedicated response DTOs",
    AREA_AUTH: "Keep strategies/guards module-local; encode coarse rules in guards, resource auth in services",
    AREA_EXCEPTIONS: "Keep one consistent error envelope; throw framework exceptions for client errors",
    AREA_CONFIG: "Validate env at boot behind typed config helpers and split dev/prod concerns",
    AREA_PERSISTENCE: "Keep repository/ORM behind domain-speaking providers and isolate transactional workflows",
    AREA_TESTING: "Unit-test providers with mocked dependencies; reuse global pipes/filters in tests",
    AREA_PRODUCTION: "Enable structured logging, health checks, and explicit rate limiting/auth/audit",
}

# Anti-pattern -> detection predicate over code text.
def _missing_global_validation(code: str) -> bool:
    has_endpoint = any(marker in code for marker in ("@Controller", "@Post", "@Get", "@Put", "@Delete"))
    return has_endpoint and "ValidationPipe" not in code


def _entity_leak(code: str) -> bool:
    # Returning an ORM entity / repository object directly instead of a DTO.
    return bool(re.search(r"return\s+this\.\w*(Repo|repo)\b", code)) or bool(
        re.search(r"return\s+\w*(Entity|entity)\b", code)
    )


def _logic_in_controller(code: str) -> bool:
    # Business logic (branching/looping) inside a controller, not delegating to a service.
    return "@Controller" in code and bool(re.search(r"(?m)^\s*(if|for|while)\b", code))


def _public_api_no_auth(code: str) -> bool:
    return bool(re.search(r"@(Post|Get|Put|Delete)\(", code)) and "Guard" not in code and "UseGuards" not in code


def _per_route_validation(code: str) -> bool:
    return code.count("ValidationPipe") > 1 and "useGlobalPipes" not in code


def _controller_transactions(code: str) -> bool:
    return "@Controller" in code and bool(re.search(r"\btransaction\b", code, re.IGNORECASE))


ANTI_PATTERNS: Dict[str, str] = {
    "missing_global_validation": "public API without a global ValidationPipe",
    "entity_leak": "returning ORM entities instead of response DTOs",
    "logic_in_controller": "business logic (branching/looping/awaits) in controllers",
    "public_api_no_auth": "public endpoint without guards or auth",
    "per_route_validation": "repeating ValidationPipe per route instead of one global",
    "controller_transactions": "controllers coordinating multi-step transactional writes",
}
_ANTI_CHECKS = {
    "missing_global_validation": _missing_global_validation,
    "entity_leak": _entity_leak,
    "logic_in_controller": _logic_in_controller,
    "public_api_no_auth": _public_api_no_auth,
    "per_route_validation": _per_route_validation,
    "controller_transactions": _controller_transactions,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a NestJS pattern area.

    Matches keyword signals; defaults to project_structure for
    unrecognized input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_STRUCTURE: ("project structure", "module layout", "feature module", "common/", "directory layout"),
        AREA_BOOTSTRAP: ("bootstrap", "global validation", "validationpipe", "useglobalpipes", "useglobalinterceptors", "main.ts"),
        AREA_MODULES: ("module", "controller", "provider", "injectable", "thin controller", "exports"),
        AREA_DTO: ("dto validation", "class-validator", "isemail", "isstring", "isoptional", "response dto", "request dto"),
        AREA_AUTH: ("auth", "guard", "jwt", "roles", "useguards", "request context"),
        AREA_EXCEPTIONS: ("exception filter", "error envelope", "http exception", "catch(", "error shape"),
        AREA_CONFIG: ("config", "environment", "env validation", "configuration.ts", "config module"),
        AREA_PERSISTENCE: ("persistence", "transaction", "repository", "orm", "prisma", "typeorm", "unit of work"),
        AREA_TESTING: ("testing", "test", "beforeall", "testingmodule", "unit test", "mock"),
        AREA_PRODUCTION: ("production", "structured logging", "health check", "rate limiting", "request correlation"),
    }
    for area in (AREA_STRUCTURE, AREA_BOOTSTRAP, AREA_CONFIG, AREA_DTO,
                 AREA_AUTH, AREA_EXCEPTIONS, AREA_TESTING, AREA_MODULES,
                 AREA_PERSISTENCE, AREA_PRODUCTION):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_STRUCTURE


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_STRUCTURE])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented NestJS anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class NestReview:
    """A deterministic NestJS code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_nest_code(code: str) -> NestReview:
    """Review NestJS code: classify the area, detect anti-patterns,
    recommend a technique."""
    area = classify_pattern_area(code)
    return NestReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: NestReview) -> str:
    """Render the NestJS code review report."""
    lines = ["# NestJS Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
