"""Quarkus security patterns core (S445).

Deterministic, stdlib-only model of ECC's `quarkus-security` skill:
Quarkus security implementation patterns for JWT/OIDC authentication,
@RolesAllowed RBAC and SecurityIdentity checks, Bean Validation,
parameterized Panache queries, BCrypt password hashing, CORS and
security headers, rate limiting, audit logging, and Vault/env secrets.
The adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> security area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (missing validation, string-concatenated SQL, hardcoded
  secrets, wildcard CORS, plaintext passwords, missing role checks,
  insecure JWT config, logging PII);
* ``QuarkusSecurityReview`` / ``review_quarkus_security_code(code)`` ->
  a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_AUTH", "AREA_AUTHZ", "AREA_VALIDATION", "AREA_SQL",
    "AREA_SECRETS_CORS", "AREA_RATE_LIMIT", "PATTERN_AREAS", "IDIOMS",
    "ANTI_PATTERNS", "classify_pattern_area", "select_idiom",
    "detect_anti_pattern", "QuarkusSecurityReview",
    "review_quarkus_security_code", "format_review",
"quarkus_security_patterns_authentication_decision", "quarkus_security_patterns_authorization_decision", "quarkus_security_patterns_input_validation_decision", "quarkus_security_patterns_sql_injection_decision", "quarkus_security_patterns_secrets_cors_decision", "quarkus_security_patterns_rate_limiting_decision", "quarkus_security_patterns_anti_missing_validation_decision", "quarkus_security_patterns_anti_string_concatenated_sql_decision", "quarkus_security_patterns_anti_hardcoded_secrets_decision", "quarkus_security_patterns_anti_cors_wildcard_decision", "quarkus_security_patterns_anti_plaintext_password_decision", "quarkus_security_patterns_anti_missing_role_check_decision", "quarkus_security_patterns_anti_insecure_jwt_config_decision", "quarkus_security_patterns_anti_logging_pii_decision", ]

AREA_AUTH = "authentication"
AREA_AUTHZ = "authorization"
AREA_VALIDATION = "input_validation"
AREA_SQL = "sql_injection"
AREA_SECRETS_CORS = "secrets_cors"
AREA_RATE_LIMIT = "rate_limiting"

PATTERN_AREAS: Dict[str, str] = {
    AREA_AUTH: "JWT/OIDC authentication and SecurityIdentity",
    AREA_AUTHZ: "@RolesAllowed RBAC and programmatic security checks",
    AREA_VALIDATION: "Bean Validation and custom validators",
    AREA_SQL: "parameterized Panache and native queries",
    AREA_SECRETS_CORS: "secrets management, CORS, and security headers",
    AREA_RATE_LIMIT: "rate limiting, audit logging, and dependency scanning",
}

IDIOMS: Dict[str, str] = {
    AREA_AUTH: "Use @Authenticated JWT/OIDC with a validating filter and SecurityIdentity",
    AREA_AUTHZ: "Apply @RolesAllowed and check ownership with SecurityIdentity.hasRole",
    AREA_VALIDATION: "Apply @Valid and constraint annotations on DTOs",
    AREA_SQL: "Use parameterized Panache queries; bind native query parameters",
    AREA_SECRETS_CORS: "Externalize secrets to Vault/env and restrict CORS origins",
    AREA_RATE_LIMIT: "Rate-limit expensive endpoints and scan dependencies for CVEs",
}


def _missing_validation(code: str) -> bool:
    return bool(re.search(r"(?i)(@POST|@PUT|@PATCH)\s*\n", code)) and bool(
        re.search(r"(?i)public\s+Response\s+\w+\s*\(\s*\w+Dto\s+\w+\s*\)", code)
    ) and not bool(re.search(r"(?i)@Valid", code))


def _string_concatenated_sql(code: str) -> bool:
    return bool(re.search(r"(?i)(createNativeQuery|@Query\s*\(\s*value\s*=\s*[\"'].*nativeQuery)", code)) and bool(
        re.search(r"(?i)[\"'].*\+.*[\"']", code)
    )


def _hardcoded_secrets(code: str) -> bool:
    return bool(re.search(r"(?i)(secret\s*=\s*['\"]?[^\s'\"$\{\}]{4,}|password\s*=\s*['\"]?[^\s'\"$\{\}]{4,}|token\s*=\s*['\"]?[^\s'\"$\{\}]{4,})", code))


def _cors_wildcard(code: str) -> bool:
    return bool(re.search(r"(?i)(cors\.origins\s*=\s*['\"]?\*|cors\.allow_origins\s*=\s*['\"]?\*|origins\s*=\s*['\"]?\*)", code))


def _plaintext_password(code: str) -> bool:
    return bool(re.search(r"(?i)(password\s*=\s*[\"']|new\s+\w+\s*\([^)]*password\s*=\s*[\"'])", code))


def _missing_role_check(code: str) -> bool:
    return bool(re.search(r"(?i)@Path\s*\(", code)) and bool(
        re.search(r"(?i)(public\s+Response|public\s+List)", code)
    ) and not bool(re.search(r"(?i)(@RolesAllowed|@Authenticated|SecurityIdentity|hasRole)", code))


def _insecure_jwt_config(code: str) -> bool:
    if not re.search(r"(?i)(mp\.jwt|quarkus\.oidc)", code):
        return False
    if not re.search(r"(?i)(verify\.publickey|auth-server-url)", code):
        return True
    return bool(re.search(r"(?i)(verify\.publickey\.location|auth-server-url)\s*=\s*$", code))


def _logging_pii(code: str) -> bool:
    return bool(re.search(r"(?i)(System\.out|Logger\.|log\.(info|debug|error))", code)) and bool(
        re.search(r"(?i)(password|token|secret|pan|ssn)", code)
    ) and not bool(re.search(r"(?i)(redact|mask|sanitize)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "missing_validation": "write endpoint without @Valid validation",
    "string_concatenated_sql": "string-concatenated native SQL query",
    "hardcoded_secrets": "hardcoded secret/password/token literals",
    "cors_wildcard": "wildcard CORS origins",
    "plaintext_password": "plaintext password assignment",
    "missing_role_check": "resource endpoint without a role/auth check",
    "insecure_jwt_config": "JWT/OIDC config without key/issuer verification",
    "logging_pii": "logging sensitive PII without redaction",
}
_ANTI_CHECKS = {
    "missing_validation": _missing_validation,
    "string_concatenated_sql": _string_concatenated_sql,
    "hardcoded_secrets": _hardcoded_secrets,
    "cors_wildcard": _cors_wildcard,
    "plaintext_password": _plaintext_password,
    "missing_role_check": _missing_role_check,
    "insecure_jwt_config": _insecure_jwt_config,
    "logging_pii": _logging_pii,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_AUTH: ("authentication", "jwt", "oidc", "securityidentity", "bearer"),
        AREA_AUTHZ: ("authorization", "rolesallowed", "rbac", "hasrole", "role"),
        AREA_VALIDATION: ("validation", "bean validation", "dto", "@valid", "constraint"),
        AREA_SQL: ("sql injection", "panache", "native query", "parameterized"),
        AREA_SECRETS_CORS: ("secrets", "cors", "vault", "security header", "credentials"),
        AREA_RATE_LIMIT: ("rate limit", "audit log", "dependency scan", "cve", "brute force"),
    }
    for area in (AREA_AUTH, AREA_AUTHZ, AREA_VALIDATION, AREA_SQL, AREA_SECRETS_CORS, AREA_RATE_LIMIT):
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


def quarkus_security_patterns_authentication_decision(ok: bool) -> dict:
    """Decide the authentication decision.

    Grounded in the quarkus_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"authentication": bool, "reason": str}``.
    """
    if ok:
        return {"authentication": True, "reason": "Use @Authenticated JWT/OIDC with a validating filter and SecurityIdentity"}
    return {"authentication": False, "reason": "the authentication idiom is not satisfied"}
def quarkus_security_patterns_authorization_decision(ok: bool) -> dict:
    """Decide the authorization decision.

    Grounded in the quarkus_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"authorization": bool, "reason": str}``.
    """
    if ok:
        return {"authorization": True, "reason": "Apply @RolesAllowed and check ownership with SecurityIdentity.hasRole"}
    return {"authorization": False, "reason": "the authorization idiom is not satisfied"}
def quarkus_security_patterns_input_validation_decision(ok: bool) -> dict:
    """Decide the input_validation decision.

    Grounded in the quarkus_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"input_validation": bool, "reason": str}``.
    """
    if ok:
        return {"input_validation": True, "reason": "Apply @Valid and constraint annotations on DTOs"}
    return {"input_validation": False, "reason": "the input_validation idiom is not satisfied"}
def quarkus_security_patterns_sql_injection_decision(ok: bool) -> dict:
    """Decide the sql_injection decision.

    Grounded in the quarkus_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"sql_injection": bool, "reason": str}``.
    """
    if ok:
        return {"sql_injection": True, "reason": "Use parameterized Panache queries; bind native query parameters"}
    return {"sql_injection": False, "reason": "the sql_injection idiom is not satisfied"}
def quarkus_security_patterns_secrets_cors_decision(ok: bool) -> dict:
    """Decide the secrets_cors decision.

    Grounded in the quarkus_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"secrets_cors": bool, "reason": str}``.
    """
    if ok:
        return {"secrets_cors": True, "reason": "Externalize secrets to Vault/env and restrict CORS origins"}
    return {"secrets_cors": False, "reason": "the secrets_cors idiom is not satisfied"}
def quarkus_security_patterns_rate_limiting_decision(ok: bool) -> dict:
    """Decide the rate_limiting decision.

    Grounded in the quarkus_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"rate_limiting": bool, "reason": str}``.
    """
    if ok:
        return {"rate_limiting": True, "reason": "Rate-limit expensive endpoints and scan dependencies for CVEs"}
    return {"rate_limiting": False, "reason": "the rate_limiting idiom is not satisfied"}
def quarkus_security_patterns_anti_missing_validation_decision(clean: bool) -> dict:
    """Decide the quarkus_security_patterns anti-missing_validation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: write endpoint without @Valid validation"}
    return {"clean": False, "reason": "anti-pattern present: write endpoint without @Valid validation"}
def quarkus_security_patterns_anti_string_concatenated_sql_decision(clean: bool) -> dict:
    """Decide the quarkus_security_patterns anti-string_concatenated_sql decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: string-concatenated native SQL query"}
    return {"clean": False, "reason": "anti-pattern present: string-concatenated native SQL query"}
def quarkus_security_patterns_anti_hardcoded_secrets_decision(clean: bool) -> dict:
    """Decide the quarkus_security_patterns anti-hardcoded_secrets decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: hardcoded secret/password/token literals"}
    return {"clean": False, "reason": "anti-pattern present: hardcoded secret/password/token literals"}
def quarkus_security_patterns_anti_cors_wildcard_decision(clean: bool) -> dict:
    """Decide the quarkus_security_patterns anti-cors_wildcard decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: wildcard CORS origins"}
    return {"clean": False, "reason": "anti-pattern present: wildcard CORS origins"}
def quarkus_security_patterns_anti_plaintext_password_decision(clean: bool) -> dict:
    """Decide the quarkus_security_patterns anti-plaintext_password decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: plaintext password assignment"}
    return {"clean": False, "reason": "anti-pattern present: plaintext password assignment"}
def quarkus_security_patterns_anti_missing_role_check_decision(clean: bool) -> dict:
    """Decide the quarkus_security_patterns anti-missing_role_check decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: resource endpoint without a role/auth check"}
    return {"clean": False, "reason": "anti-pattern present: resource endpoint without a role/auth check"}
def quarkus_security_patterns_anti_insecure_jwt_config_decision(clean: bool) -> dict:
    """Decide the quarkus_security_patterns anti-insecure_jwt_config decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: JWT/OIDC config without key/issuer verification"}
    return {"clean": False, "reason": "anti-pattern present: JWT/OIDC config without key/issuer verification"}
def quarkus_security_patterns_anti_logging_pii_decision(clean: bool) -> dict:
    """Decide the quarkus_security_patterns anti-logging_pii decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: logging sensitive PII without redaction"}
    return {"clean": False, "reason": "anti-pattern present: logging sensitive PII without redaction"}


@dataclass(frozen=True)
class QuarkusSecurityReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_quarkus_security_code(code: str) -> QuarkusSecurityReview:
    area = classify_pattern_area(code)
    return QuarkusSecurityReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: QuarkusSecurityReview) -> str:
    lines = ["# Quarkus Security Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
