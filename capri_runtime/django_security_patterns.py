"""Django security patterns core (S441).

Deterministic, stdlib-only model of ECC's `django-security` skill: Django
security best practices for authentication, authorization, CSRF
protection, SQL injection prevention, XSS prevention, and secure
deployment configuration. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and review**
machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> security area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (DEBUG=True, hardcoded secret key, string-interpolated
  SQL, mark_safe on user input, disabled CSRF, weak password hashing,
  insecure cookie flags, mass assignment);
* ``DjangoSecurityReview`` / ``review_django_security_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_CONFIG", "AREA_AUTH", "AREA_AUTHZ", "AREA_SQL", "AREA_XSS_CSRF",
    "AREA_SECRETS", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "DjangoSecurityReview", "review_django_security_code", "format_review",
"django_security_patterns_production_config_decision", "django_security_patterns_authentication_decision", "django_security_patterns_authorization_decision", "django_security_patterns_sql_injection_decision", "django_security_patterns_xss_csrf_decision", "django_security_patterns_secrets_sessions_decision", "django_security_patterns_anti_debug_true_decision", "django_security_patterns_anti_hardcoded_secret_key_decision", "django_security_patterns_anti_string_interpolated_sql_decision", "django_security_patterns_anti_raw_html_mark_safe_decision", "django_security_patterns_anti_disabled_csrf_decision", "django_security_patterns_anti_weak_password_hashing_decision", "django_security_patterns_anti_insecure_cookie_flags_decision", "django_security_patterns_anti_mass_assignment_decision", ]

AREA_CONFIG = "production_config"
AREA_AUTH = "authentication"
AREA_AUTHZ = "authorization"
AREA_SQL = "sql_injection"
AREA_XSS_CSRF = "xss_csrf"
AREA_SECRETS = "secrets_sessions"

PATTERN_AREAS: Dict[str, str] = {
    AREA_CONFIG: "production settings and security headers",
    AREA_AUTH: "authentication, custom user model, password hashing",
    AREA_AUTHZ: "permissions, policies, and role-based access control",
    AREA_SQL: "ORM and raw-query SQL injection prevention",
    AREA_XSS_CSRF: "template escaping, XSS, and CSRF protection",
    AREA_SECRETS: "secret keys, cookies, and session management",
}

IDIOMS: Dict[str, str] = {
    AREA_CONFIG: "Set DEBUG=False, ALLOWED_HOSTS, HSTS, and secure cookie flags in production",
    AREA_AUTH: "Use a custom user model, strong password validators, and Argon2/PBKDF2 hashing",
    AREA_AUTHZ: "Enforce permissions with mixins/policies and fail closed with raise_exception",
    AREA_SQL: "Use the ORM or parameterized raw() queries; never interpolate user input",
    AREA_XSS_CSRF: "Rely on auto-escaping; mark_safe only trusted content and keep CSRF on",
    AREA_SECRETS: "Load SECRET_KEY from the environment and set HttpOnly/Secure/SameSite cookies",
}


def _debug_true(code: str) -> bool:
    return bool(re.search(r"(?m)^\s*DEBUG\s*=\s*True", code))


def _hardcoded_secret_key(code: str) -> bool:
    return bool(re.search(r"(?i)SECRET_KEY\s*=\s*[\"'][^\"'$]{8,}[\"']", code))


def _string_interpolated_sql(code: str) -> bool:
    return bool(re.search(r"(?i)(raw\s*\(\s*f['\"]|execute\s*\(\s*f['\"]|cursor\.execute\s*\(\s*f['\"])", code))


def _raw_html_mark_safe(code: str) -> bool:
    return bool(re.search(r"(?i)(mark_safe\s*\(|[|]safe\s*\})", code)) and bool(
        re.search(r"(?i)(user_input|request\.|params|get\(|POST|GET)", code)
    )


def _disabled_csrf(code: str) -> bool:
    return bool(re.search(r"(?i)(csrf_exempt|@csrf_exempt|CSRF_TRUSTED_ORIGINS\s*=\s*\[\s*\])", code))


def _weak_password_hashing(code: str) -> bool:
    return bool(re.search(r"(?i)(password\s*=\s*[\"']|hashlib\.md5|hashlib\.sha1|make_password\s*\(\s*[\"'])", code))


def _insecure_cookie_flags(code: str) -> bool:
    return bool(re.search(r"(?i)(SESSION_COOKIE_SECURE\s*=\s*False|CSRF_COOKIE_SECURE\s*=\s*False|SESSION_COOKIE_HTTPONLY\s*=\s*False)", code))


def _mass_assignment(code: str) -> bool:
    return bool(re.search(r"(?i)(Model\.objects\.(create|update|get)\s*\(\s*\*\*?\s*request|User\.objects\.create\s*\(\s*\*\*)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "debug_true": "DEBUG=True in a settings file",
    "hardcoded_secret_key": "hardcoded SECRET_KEY literal",
    "string_interpolated_sql": "string-interpolated SQL in raw/execute calls",
    "raw_html_mark_safe": "mark_safe or |safe applied to user input",
    "disabled_csrf": "CSRF protection disabled or exempted",
    "weak_password_hashing": "weak or plaintext password handling",
    "insecure_cookie_flags": "cookies without Secure/HttpOnly flags",
    "mass_assignment": "mass assignment from request data into models",
}
_ANTI_CHECKS = {
    "debug_true": _debug_true,
    "hardcoded_secret_key": _hardcoded_secret_key,
    "string_interpolated_sql": _string_interpolated_sql,
    "raw_html_mark_safe": _raw_html_mark_safe,
    "disabled_csrf": _disabled_csrf,
    "weak_password_hashing": _weak_password_hashing,
    "insecure_cookie_flags": _insecure_cookie_flags,
    "mass_assignment": _mass_assignment,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_CONFIG: ("production config", "security header", "hsts", "allowed_hosts", "settings"),
        AREA_AUTH: ("authentication", "password hashing", "custom user", "login"),
        AREA_AUTHZ: ("authorization", "permission", "policy", "role", "rbac"),
        AREA_SQL: ("sql injection", "raw query", "orm query", "sql"),
        AREA_XSS_CSRF: ("xss", "csrf", "template escaping", "mark_safe"),
        AREA_SECRETS: ("secret key", "cookie", "session", "secrets"),
    }
    for area in (AREA_CONFIG, AREA_AUTH, AREA_AUTHZ, AREA_SQL, AREA_XSS_CSRF, AREA_SECRETS):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_CONFIG


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_CONFIG])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def django_security_patterns_production_config_decision(ok: bool) -> dict:
    """Decide the production_config decision.

    Grounded in the django_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"production_config": bool, "reason": str}``.
    """
    if ok:
        return {"production_config": True, "reason": "Set DEBUG=False, ALLOWED_HOSTS, HSTS, and secure cookie flags in production"}
    return {"production_config": False, "reason": "the production_config idiom is not satisfied"}
def django_security_patterns_authentication_decision(ok: bool) -> dict:
    """Decide the authentication decision.

    Grounded in the django_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"authentication": bool, "reason": str}``.
    """
    if ok:
        return {"authentication": True, "reason": "Use a custom user model, strong password validators, and Argon2/PBKDF2 hashing"}
    return {"authentication": False, "reason": "the authentication idiom is not satisfied"}
def django_security_patterns_authorization_decision(ok: bool) -> dict:
    """Decide the authorization decision.

    Grounded in the django_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"authorization": bool, "reason": str}``.
    """
    if ok:
        return {"authorization": True, "reason": "Enforce permissions with mixins/policies and fail closed with raise_exception"}
    return {"authorization": False, "reason": "the authorization idiom is not satisfied"}
def django_security_patterns_sql_injection_decision(ok: bool) -> dict:
    """Decide the sql_injection decision.

    Grounded in the django_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"sql_injection": bool, "reason": str}``.
    """
    if ok:
        return {"sql_injection": True, "reason": "Use the ORM or parameterized raw() queries; never interpolate user input"}
    return {"sql_injection": False, "reason": "the sql_injection idiom is not satisfied"}
def django_security_patterns_xss_csrf_decision(ok: bool) -> dict:
    """Decide the xss_csrf decision.

    Grounded in the django_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"xss_csrf": bool, "reason": str}``.
    """
    if ok:
        return {"xss_csrf": True, "reason": "Rely on auto-escaping; mark_safe only trusted content and keep CSRF on"}
    return {"xss_csrf": False, "reason": "the xss_csrf idiom is not satisfied"}
def django_security_patterns_secrets_sessions_decision(ok: bool) -> dict:
    """Decide the secrets_sessions decision.

    Grounded in the django_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"secrets_sessions": bool, "reason": str}``.
    """
    if ok:
        return {"secrets_sessions": True, "reason": "Load SECRET_KEY from the environment and set HttpOnly/Secure/SameSite cookies"}
    return {"secrets_sessions": False, "reason": "the secrets_sessions idiom is not satisfied"}
def django_security_patterns_anti_debug_true_decision(clean: bool) -> dict:
    """Decide the django_security_patterns anti-debug_true decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: DEBUG=True in a settings file"}
    return {"clean": False, "reason": "anti-pattern present: DEBUG=True in a settings file"}
def django_security_patterns_anti_hardcoded_secret_key_decision(clean: bool) -> dict:
    """Decide the django_security_patterns anti-hardcoded_secret_key decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: hardcoded SECRET_KEY literal"}
    return {"clean": False, "reason": "anti-pattern present: hardcoded SECRET_KEY literal"}
def django_security_patterns_anti_string_interpolated_sql_decision(clean: bool) -> dict:
    """Decide the django_security_patterns anti-string_interpolated_sql decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: string-interpolated SQL in raw/execute calls"}
    return {"clean": False, "reason": "anti-pattern present: string-interpolated SQL in raw/execute calls"}
def django_security_patterns_anti_raw_html_mark_safe_decision(clean: bool) -> dict:
    """Decide the django_security_patterns anti-raw_html_mark_safe decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: mark_safe or |safe applied to user input"}
    return {"clean": False, "reason": "anti-pattern present: mark_safe or |safe applied to user input"}
def django_security_patterns_anti_disabled_csrf_decision(clean: bool) -> dict:
    """Decide the django_security_patterns anti-disabled_csrf decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: CSRF protection disabled or exempted"}
    return {"clean": False, "reason": "anti-pattern present: CSRF protection disabled or exempted"}
def django_security_patterns_anti_weak_password_hashing_decision(clean: bool) -> dict:
    """Decide the django_security_patterns anti-weak_password_hashing decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: weak or plaintext password handling"}
    return {"clean": False, "reason": "anti-pattern present: weak or plaintext password handling"}
def django_security_patterns_anti_insecure_cookie_flags_decision(clean: bool) -> dict:
    """Decide the django_security_patterns anti-insecure_cookie_flags decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: cookies without Secure/HttpOnly flags"}
    return {"clean": False, "reason": "anti-pattern present: cookies without Secure/HttpOnly flags"}
def django_security_patterns_anti_mass_assignment_decision(clean: bool) -> dict:
    """Decide the django_security_patterns anti-mass_assignment decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: mass assignment from request data into models"}
    return {"clean": False, "reason": "anti-pattern present: mass assignment from request data into models"}


@dataclass(frozen=True)
class DjangoSecurityReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_django_security_code(code: str) -> DjangoSecurityReview:
    area = classify_pattern_area(code)
    return DjangoSecurityReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: DjangoSecurityReview) -> str:
    lines = ["# Django Security Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
