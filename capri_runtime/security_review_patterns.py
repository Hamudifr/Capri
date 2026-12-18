"""Security review patterns core (S398).

Deterministic, stdlib-only model of ECC's `security-review` skill:
secrets management, input validation, SQL injection prevention,
authentication/authorization, XSS prevention, CSRF protection, rate
limiting, sensitive data exposure, blockchain security, and dependency
security. The skill ships code examples and checklists; the adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the security
  review area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (hardcoded secrets, unvalidated input, concatenated SQL,
  tokens in localStorage, unsanitized HTML, missing CSRF, missing rate
  limit, sensitive data in logs, exposed error details);
* ``SecurityReviewResult`` / ``review_security_code(code)`` -> a
  deterministic review combining area classification, detected
  anti-patterns, and idiom recommendations;
* ``format_review(review)`` -> render the review report.

The security runtime is external; classification and detection are fully
deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_SECRETS", "AREA_INPUT", "AREA_SQL", "AREA_AUTH",
    "AREA_XSS", "AREA_CSRF", "AREA_RATE", "AREA_DATA",
    "AREA_BLOCKCHAIN", "AREA_DEPENDENCIES",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "SecurityReviewResult", "review_security_code", "format_review",
"security_review_patterns_secrets_management_decision", "security_review_patterns_input_validation_decision", "security_review_patterns_sql_injection_decision", "security_review_patterns_auth_authz_decision", "security_review_patterns_xss_prevention_decision", "security_review_patterns_csrf_protection_decision", "security_review_patterns_rate_limiting_decision", "security_review_patterns_sensitive_data_exposure_decision", "security_review_patterns_blockchain_security_decision", "security_review_patterns_dependency_security_decision", "security_review_patterns_anti_hardcoded_secret_decision", "security_review_patterns_anti_unvalidated_input_decision", "security_review_patterns_anti_concatenated_sql_decision", "security_review_patterns_anti_token_in_localstorage_decision", "security_review_patterns_anti_unsanitized_html_decision", "security_review_patterns_anti_missing_csrf_decision", "security_review_patterns_anti_missing_rate_limit_decision", "security_review_patterns_anti_sensitive_in_logs_decision", "security_review_patterns_anti_exposed_error_details_decision", ]

AREA_SECRETS = "secrets_management"
AREA_INPUT = "input_validation"
AREA_SQL = "sql_injection"
AREA_AUTH = "auth_authz"
AREA_XSS = "xss_prevention"
AREA_CSRF = "csrf_protection"
AREA_RATE = "rate_limiting"
AREA_DATA = "sensitive_data_exposure"
AREA_BLOCKCHAIN = "blockchain_security"
AREA_DEPENDENCIES = "dependency_security"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SECRETS: "secrets in env vars, no hardcoded keys, .env in gitignore",
    AREA_INPUT: "schema validation, file upload restrictions, whitelist",
    AREA_SQL: "parameterized queries, no string concatenation in SQL",
    AREA_AUTH: "httpOnly cookies, authorization checks, RLS, RBAC",
    AREA_XSS: "sanitize HTML, CSP headers, no unvalidated dynamic content",
    AREA_CSRF: "CSRF tokens, SameSite=Strict cookies",
    AREA_RATE: "rate limiting on endpoints, stricter on expensive operations",
    AREA_DATA: "redact sensitive data in logs, generic error messages",
    AREA_BLOCKCHAIN: "wallet signature verification, transaction validation",
    AREA_DEPENDENCIES: "npm audit, lock files, regular updates, Dependabot",
}

# Recommended technique per area.
IDIOMS: Dict[str, str] = {
    AREA_SECRETS: "Store secrets in environment variables and verify they exist before use",
    AREA_INPUT: "Validate all user input with schemas and restrict file uploads by size, type, and extension",
    AREA_SQL: "Use parameterized queries and never concatenate user input into SQL strings",
    AREA_AUTH: "Store tokens in httpOnly cookies, check authorization before sensitive operations, and enable RLS",
    AREA_XSS: "Sanitize user-provided HTML and configure a strict Content-Security-Policy",
    AREA_CSRF: "Verify CSRF tokens on state-changing operations and use SameSite=Strict cookies",
    AREA_RATE: "Apply rate limiting to all API endpoints with stricter limits on expensive operations",
    AREA_DATA: "Redact sensitive data in logs and return generic error messages to users",
    AREA_BLOCKCHAIN: "Verify wallet signatures and validate transaction recipient, amount, and balance",
    AREA_DEPENDENCIES: "Run npm audit, commit lock files, and keep dependencies updated",
}

# Anti-pattern -> detection predicate over code text.
def _hardcoded_secret(code: str) -> bool:
    return bool(re.search(r"(?:api[_-]?key|password|secret|token|db[_-]?password)\s*=\s*['\"][^'\"]+['\"]", code, re.IGNORECASE))


def _unvalidated_input(code: str) -> bool:
    return bool(re.search(r"\b(req\.body|request\.json|input|userInput|params)\b", code)) and "parse" not in code and "validat" not in code.lower() and "schema" not in code.lower()


def _concatenated_sql(code: str) -> bool:
    return bool(re.search(r"`\s*SELECT\b.*\$\{", code, re.DOTALL | re.IGNORECASE)) or bool(
        re.search(r"['\"].*SELECT\b.*\$\{", code, re.DOTALL | re.IGNORECASE)
    ) or bool(re.search(r"\+\s*['\"]\s*(SELECT|WHERE|INSERT|UPDATE|DELETE)\b", code, re.IGNORECASE))


def _token_in_localstorage(code: str) -> bool:
    return bool(re.search(r"localStorage\.(setItem|getItem)\s*\(\s*['\"](?:token|jwt|auth)", code, re.IGNORECASE))


def _unsanitized_html(code: str) -> bool:
    return "dangerouslySetInnerHTML" in code and "DOMPurify" not in code and "sanitize" not in code.lower()


def _missing_csrf(code: str) -> bool:
    return bool(re.search(r"\b(POST|PUT|DELETE|PATCH)\s*\(", code, re.IGNORECASE)) and "csrf" not in code.lower() and "X-CSRF" not in code


def _missing_rate_limit(code: str) -> bool:
    return bool(re.search(r"\b(app|router)\.(use|get|post|put|delete|patch)\b", code)) and "rateLimit" not in code and "rate limit" not in code.lower()


def _sensitive_in_logs(code: str) -> bool:
    return bool(re.search(r"console\.(log|error)\s*\([^)]*\b(password|cardNumber|cvv|secret|token)\b", code, re.IGNORECASE))


def _exposed_error_details(code: str) -> bool:
    return bool(re.search(r"error\.(message|stack)\b", code))


ANTI_PATTERNS: Dict[str, str] = {
    "hardcoded_secret": "hardcoded API key, token, or password in source code",
    "unvalidated_input": "user input used without schema validation",
    "concatenated_sql": "SQL string concatenation with user input (injection risk)",
    "token_in_localstorage": "auth token stored in localStorage (XSS-vulnerable)",
    "unsanitized_html": "dangerouslySetInnerHTML without sanitization",
    "missing_csrf": "state-changing endpoint without CSRF protection",
    "missing_rate_limit": "API endpoint without rate limiting",
    "sensitive_in_logs": "sensitive data (passwords, card numbers) logged",
    "exposed_error_details": "internal error message/stack exposed to users",
}
_ANTI_CHECKS = {
    "hardcoded_secret": _hardcoded_secret,
    "unvalidated_input": _unvalidated_input,
    "concatenated_sql": _concatenated_sql,
    "token_in_localstorage": _token_in_localstorage,
    "unsanitized_html": _unsanitized_html,
    "missing_csrf": _missing_csrf,
    "missing_rate_limit": _missing_rate_limit,
    "sensitive_in_logs": _sensitive_in_logs,
    "exposed_error_details": _exposed_error_details,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a security review area.

    Matches keyword signals; defaults to secrets_management for
    unrecognized input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_SECRETS: ("secret", "api key", "credential", "env var", "environment variable", "hardcoded", ".env"),
        AREA_INPUT: ("input validation", "user input", "file upload", "schema validation", "whitelist", "validate input"),
        AREA_SQL: ("sql injection", "parameterized query", "sql query", "concatenated sql", "database query", "sql", "select "),
        AREA_AUTH: ("authentication", "authorization", "jwt", "httponly cookie", "row level security", "rbac", "token handling"),
        AREA_XSS: ("xss", "sanitize html", "content security policy", "csp", "cross-site scripting"),
        AREA_CSRF: ("csrf", "cross-site request forgery", "samesite", "csrf token"),
        AREA_RATE: ("rate limiting", "rate limit", "throttle", "request limit"),
        AREA_DATA: ("sensitive data", "data exposure", "logging", "redact", "error message", "stack trace"),
        AREA_BLOCKCHAIN: ("blockchain", "wallet", "solana", "signature verification", "transaction verification"),
        AREA_DEPENDENCIES: ("dependency", "npm audit", "lock file", "dependabot", "vulnerability", "package update"),
    }
    for area in (AREA_SECRETS, AREA_INPUT, AREA_SQL, AREA_AUTH,
                 AREA_XSS, AREA_CSRF, AREA_RATE, AREA_DATA,
                 AREA_BLOCKCHAIN, AREA_DEPENDENCIES):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SECRETS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a security review area."""
    return IDIOMS.get(area, IDIOMS[AREA_SECRETS])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented security anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def security_review_patterns_secrets_management_decision(ok: bool) -> dict:
    """Decide the secrets_management decision.

    Grounded in the security_review_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"secrets_management": bool, "reason": str}``.
    """
    if ok:
        return {"secrets_management": True, "reason": "Store secrets in environment variables and verify they exist before use"}
    return {"secrets_management": False, "reason": "the secrets_management idiom is not satisfied"}
def security_review_patterns_input_validation_decision(ok: bool) -> dict:
    """Decide the input_validation decision.

    Grounded in the security_review_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"input_validation": bool, "reason": str}``.
    """
    if ok:
        return {"input_validation": True, "reason": "Validate all user input with schemas and restrict file uploads by size, type, and extension"}
    return {"input_validation": False, "reason": "the input_validation idiom is not satisfied"}
def security_review_patterns_sql_injection_decision(ok: bool) -> dict:
    """Decide the sql_injection decision.

    Grounded in the security_review_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"sql_injection": bool, "reason": str}``.
    """
    if ok:
        return {"sql_injection": True, "reason": "Use parameterized queries and never concatenate user input into SQL strings"}
    return {"sql_injection": False, "reason": "the sql_injection idiom is not satisfied"}
def security_review_patterns_auth_authz_decision(ok: bool) -> dict:
    """Decide the auth_authz decision.

    Grounded in the security_review_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"auth_authz": bool, "reason": str}``.
    """
    if ok:
        return {"auth_authz": True, "reason": "Store tokens in httpOnly cookies, check authorization before sensitive operations, and enable RLS"}
    return {"auth_authz": False, "reason": "the auth_authz idiom is not satisfied"}
def security_review_patterns_xss_prevention_decision(ok: bool) -> dict:
    """Decide the xss_prevention decision.

    Grounded in the security_review_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"xss_prevention": bool, "reason": str}``.
    """
    if ok:
        return {"xss_prevention": True, "reason": "Sanitize user-provided HTML and configure a strict Content-Security-Policy"}
    return {"xss_prevention": False, "reason": "the xss_prevention idiom is not satisfied"}
def security_review_patterns_csrf_protection_decision(ok: bool) -> dict:
    """Decide the csrf_protection decision.

    Grounded in the security_review_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"csrf_protection": bool, "reason": str}``.
    """
    if ok:
        return {"csrf_protection": True, "reason": "Verify CSRF tokens on state-changing operations and use SameSite=Strict cookies"}
    return {"csrf_protection": False, "reason": "the csrf_protection idiom is not satisfied"}
def security_review_patterns_rate_limiting_decision(ok: bool) -> dict:
    """Decide the rate_limiting decision.

    Grounded in the security_review_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"rate_limiting": bool, "reason": str}``.
    """
    if ok:
        return {"rate_limiting": True, "reason": "Apply rate limiting to all API endpoints with stricter limits on expensive operations"}
    return {"rate_limiting": False, "reason": "the rate_limiting idiom is not satisfied"}
def security_review_patterns_sensitive_data_exposure_decision(ok: bool) -> dict:
    """Decide the sensitive_data_exposure decision.

    Grounded in the security_review_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"sensitive_data_exposure": bool, "reason": str}``.
    """
    if ok:
        return {"sensitive_data_exposure": True, "reason": "Redact sensitive data in logs and return generic error messages to users"}
    return {"sensitive_data_exposure": False, "reason": "the sensitive_data_exposure idiom is not satisfied"}
def security_review_patterns_blockchain_security_decision(ok: bool) -> dict:
    """Decide the blockchain_security decision.

    Grounded in the security_review_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"blockchain_security": bool, "reason": str}``.
    """
    if ok:
        return {"blockchain_security": True, "reason": "Verify wallet signatures and validate transaction recipient, amount, and balance"}
    return {"blockchain_security": False, "reason": "the blockchain_security idiom is not satisfied"}
def security_review_patterns_dependency_security_decision(ok: bool) -> dict:
    """Decide the dependency_security decision.

    Grounded in the security_review_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dependency_security": bool, "reason": str}``.
    """
    if ok:
        return {"dependency_security": True, "reason": "Run npm audit, commit lock files, and keep dependencies updated"}
    return {"dependency_security": False, "reason": "the dependency_security idiom is not satisfied"}
def security_review_patterns_anti_hardcoded_secret_decision(clean: bool) -> dict:
    """Decide the security_review_patterns anti-hardcoded_secret decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: hardcoded API key, token, or password in source code"}
    return {"clean": False, "reason": "anti-pattern present: hardcoded API key, token, or password in source code"}
def security_review_patterns_anti_unvalidated_input_decision(clean: bool) -> dict:
    """Decide the security_review_patterns anti-unvalidated_input decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: user input used without schema validation"}
    return {"clean": False, "reason": "anti-pattern present: user input used without schema validation"}
def security_review_patterns_anti_concatenated_sql_decision(clean: bool) -> dict:
    """Decide the security_review_patterns anti-concatenated_sql decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: SQL string concatenation with user input (injection risk)"}
    return {"clean": False, "reason": "anti-pattern present: SQL string concatenation with user input (injection risk)"}
def security_review_patterns_anti_token_in_localstorage_decision(clean: bool) -> dict:
    """Decide the security_review_patterns anti-token_in_localstorage decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: auth token stored in localStorage (XSS-vulnerable)"}
    return {"clean": False, "reason": "anti-pattern present: auth token stored in localStorage (XSS-vulnerable)"}
def security_review_patterns_anti_unsanitized_html_decision(clean: bool) -> dict:
    """Decide the security_review_patterns anti-unsanitized_html decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: dangerouslySetInnerHTML without sanitization"}
    return {"clean": False, "reason": "anti-pattern present: dangerouslySetInnerHTML without sanitization"}
def security_review_patterns_anti_missing_csrf_decision(clean: bool) -> dict:
    """Decide the security_review_patterns anti-missing_csrf decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: state-changing endpoint without CSRF protection"}
    return {"clean": False, "reason": "anti-pattern present: state-changing endpoint without CSRF protection"}
def security_review_patterns_anti_missing_rate_limit_decision(clean: bool) -> dict:
    """Decide the security_review_patterns anti-missing_rate_limit decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: API endpoint without rate limiting"}
    return {"clean": False, "reason": "anti-pattern present: API endpoint without rate limiting"}
def security_review_patterns_anti_sensitive_in_logs_decision(clean: bool) -> dict:
    """Decide the security_review_patterns anti-sensitive_in_logs decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: sensitive data (passwords, card numbers) logged"}
    return {"clean": False, "reason": "anti-pattern present: sensitive data (passwords, card numbers) logged"}
def security_review_patterns_anti_exposed_error_details_decision(clean: bool) -> dict:
    """Decide the security_review_patterns anti-exposed_error_details decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: internal error message/stack exposed to users"}
    return {"clean": False, "reason": "anti-pattern present: internal error message/stack exposed to users"}


@dataclass(frozen=True)
class SecurityReview:
    """A deterministic security code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


# Backward-compatible alias (the review type is named SecurityReview).
SecurityReviewResult = SecurityReview


def review_security_code(code: str) -> SecurityReviewResult:
    """Review security code: classify the area, detect anti-patterns,
    recommend a technique."""
    area = classify_pattern_area(code)
    return SecurityReviewResult(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: SecurityReviewResult) -> str:
    """Render the security code review report."""
    lines = ["# Security Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
