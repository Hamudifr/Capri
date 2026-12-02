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
]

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


@dataclass(frozen=True)
class SecurityReviewResult:
    """A deterministic security code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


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
