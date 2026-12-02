"""Spring Boot security patterns core (S444).

Deterministic, stdlib-only model of ECC's `springboot-security` skill:
Spring Security best practices for authentication, authorization, input
validation, CSRF, secrets, headers, rate limiting, and dependency
security in Java Spring Boot services. The adoptable deterministic core
is the **classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> security area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (missing validation, string-concatenated SQL, hardcoded
  secrets, disabled CSRF for browser apps, wildcard CORS, plaintext
  passwords, missing method security, logging PII);
* ``SpringBootSecurityReview`` / ``review_springboot_security_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_AUTH", "AREA_AUTHZ", "AREA_VALIDATION", "AREA_SQL",
    "AREA_SECRETS_CSRF", "AREA_HEADERS_CORS", "PATTERN_AREAS", "IDIOMS",
    "ANTI_PATTERNS", "classify_pattern_area", "select_idiom",
    "detect_anti_pattern", "SpringBootSecurityReview",
    "review_springboot_security_code", "format_review",
]

AREA_AUTH = "authentication"
AREA_AUTHZ = "authorization"
AREA_VALIDATION = "input_validation"
AREA_SQL = "sql_injection"
AREA_SECRETS_CSRF = "secrets_csrf"
AREA_HEADERS_CORS = "headers_cors"

PATTERN_AREAS: Dict[str, str] = {
    AREA_AUTH: "JWT/OAuth2/session authentication and token validation",
    AREA_AUTHZ: "method security, @PreAuthorize, and role-based access",
    AREA_VALIDATION: "Bean Validation and DTO constraints",
    AREA_SQL: "Spring Data and parameterized native queries",
    AREA_SECRETS_CSRF: "secrets management and CSRF posture",
    AREA_HEADERS_CORS: "security headers, CORS, rate limiting, dependency scan",
}

IDIOMS: Dict[str, str] = {
    AREA_AUTH: "Use stateless JWT/opaque tokens with revocation and httpOnly Secure cookies",
    AREA_AUTHZ: "Enable @EnableMethodSecurity and deny by default with @PreAuthorize",
    AREA_VALIDATION: "Apply @Valid and DTO constraints on every controller input",
    AREA_SQL: "Use Spring Data repositories or :param bindings; never concatenate SQL",
    AREA_SECRETS_CSRF: "Externalize secrets to env/Vault and match CSRF to the app type",
    AREA_HEADERS_CORS: "Configure CORS at the filter level, set headers, and rate-limit APIs",
}


def _missing_validation(code: str) -> bool:
    return bool(re.search(r"(?i)@RequestBody", code)) and not bool(re.search(r"(?i)@Valid|@Validated", code))


def _string_concatenated_sql(code: str) -> bool:
    return bool(re.search(r"(?i)(nativeQuery\s*=\s*true|createNativeQuery\s*\()", code)) and bool(
        re.search(r"(?i)[\"'].*\+.*[\"']", code)
    )


def _hardcoded_secrets(code: str) -> bool:
    return bool(re.search(r"(?i)(password\s*:\s*['\"]?[^\s'\"$\{\}]{4,}|secret\s*:\s*['\"]?[^\s'\"$\{\}]{4,}|token\s*:\s*['\"]?[^\s'\"$\{\}]{4,})", code))


def _disabled_csrf_browser(code: str) -> bool:
    return bool(re.search(r"(?i)csrf\s*\(\s*csrf\s*->\s*csrf\.disable\s*\(\s*\)", code)) and bool(
        re.search(r"(?i)(session|cookie|browser|form)", code)
    )


def _cors_wildcard(code: str) -> bool:
    return bool(re.search(r"(?i)(setAllowedOrigins\s*\(\s*(List\.of\s*\(\s*[\"']\*|[\"']\*)|allowed-origins\s*=\s*[\"']\*)", code))


def _plaintext_password(code: str) -> bool:
    return bool(re.search(r"(?i)(password\s*=\s*['\"]|new\s+\w*User\w*\s*\([^)]*['\"][^'\"]{6,}['\"]|setPassword\s*\(\s*['\"])", code))


def _missing_method_security(code: str) -> bool:
    return bool(re.search(r"(?i)@PreAuthorize|@Secured|@RolesAllowed", code)) and not bool(
        re.search(r"(?i)@EnableMethodSecurity|@EnableGlobalMethodSecurity", code)
    )


def _logging_pii(code: str) -> bool:
    return bool(re.search(r"(?i)(log\.(info|debug|error|warn)|System\.out|printStackTrace)", code)) and bool(
        re.search(r"(?i)(password|token|secret|pan|credit|card|ssn)", code)
    ) and not bool(re.search(r"(?i)(redact|mask|sanitize)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "missing_validation": "@RequestBody without @Valid validation",
    "string_concatenated_sql": "string-concatenated native SQL query",
    "hardcoded_secrets": "hardcoded password/secret/token literals",
    "disabled_csrf_browser": "CSRF disabled for a browser/session app",
    "cors_wildcard": "wildcard CORS origins",
    "plaintext_password": "plaintext password assignment",
    "missing_method_security": "method security annotations without @EnableMethodSecurity",
    "logging_pii": "logging sensitive PII without redaction",
}
_ANTI_CHECKS = {
    "missing_validation": _missing_validation,
    "string_concatenated_sql": _string_concatenated_sql,
    "hardcoded_secrets": _hardcoded_secrets,
    "disabled_csrf_browser": _disabled_csrf_browser,
    "cors_wildcard": _cors_wildcard,
    "plaintext_password": _plaintext_password,
    "missing_method_security": _missing_method_security,
    "logging_pii": _logging_pii,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_AUTH: ("authentication", "jwt", "oauth", "token", "session auth"),
        AREA_AUTHZ: ("authorization", "preauthorize", "role", "method security"),
        AREA_VALIDATION: ("validation", "bean validation", "dto", "@valid"),
        AREA_SQL: ("sql injection", "native query", "spring data", "parameterized"),
        AREA_SECRETS_CSRF: ("secrets", "csrf", "vault", "credentials"),
        AREA_HEADERS_CORS: ("security header", "cors", "rate limit", "dependency scan", "csp"),
    }
    for area in (AREA_AUTH, AREA_AUTHZ, AREA_VALIDATION, AREA_SQL, AREA_SECRETS_CSRF, AREA_HEADERS_CORS):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_AUTH


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_AUTH])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class SpringBootSecurityReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_springboot_security_code(code: str) -> SpringBootSecurityReview:
    area = classify_pattern_area(code)
    return SpringBootSecurityReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: SpringBootSecurityReview) -> str:
    lines = ["# Spring Boot Security Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
