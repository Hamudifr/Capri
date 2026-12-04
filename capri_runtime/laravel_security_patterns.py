"""Laravel security patterns core (S442).

Deterministic, stdlib-only model of ECC's `laravel-security` skill:
Laravel security best practices for authentication, authorization,
Eloquent safety, CSRF, XSS prevention, API security, and secure
deployment configuration. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and review**
machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> security area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (DEBUG=true, committed .env secrets, string-interpolated
  SQL, mass assignment, disabled CSRF, weak password hashing, insecure
  CORS, session fixation);
* ``LaravelSecurityReview`` / ``review_laravel_security_code(code)`` ->
  a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_CONFIG", "AREA_AUTH", "AREA_AUTHZ", "AREA_ELOQUENT",
    "AREA_XSS_CSRF", "AREA_SECRETS", "PATTERN_AREAS", "IDIOMS",
    "ANTI_PATTERNS", "classify_pattern_area", "select_idiom",
    "detect_anti_pattern", "LaravelSecurityReview",
    "review_laravel_security_code", "format_review",
"laravel_security_patterns_production_config_decision", "laravel_security_patterns_authentication_decision", "laravel_security_patterns_authorization_decision", "laravel_security_patterns_eloquent_sql_decision", "laravel_security_patterns_xss_csrf_decision", "laravel_security_patterns_secrets_sessions_decision", "laravel_security_patterns_anti_debug_true_decision", "laravel_security_patterns_anti_committed_env_secrets_decision", "laravel_security_patterns_anti_string_interpolated_sql_decision", "laravel_security_patterns_anti_mass_assignment_decision", "laravel_security_patterns_anti_disabled_csrf_decision", "laravel_security_patterns_anti_weak_password_hashing_decision", "laravel_security_patterns_anti_insecure_cors_decision", "laravel_security_patterns_anti_session_fixation_decision", ]

AREA_CONFIG = "production_config"
AREA_AUTH = "authentication"
AREA_AUTHZ = "authorization"
AREA_ELOQUENT = "eloquent_sql"
AREA_XSS_CSRF = "xss_csrf"
AREA_SECRETS = "secrets_sessions"

PATTERN_AREAS: Dict[str, str] = {
    AREA_CONFIG: "production config, HTTPS enforcement, and trusted proxies",
    AREA_AUTH: "Sanctum/Passport tokens, password hashing, session regeneration",
    AREA_AUTHZ: "gates, policies, and ability checks",
    AREA_ELOQUENT: "Eloquent query and raw-SQL injection prevention",
    AREA_XSS_CSRF: "Blade escaping, XSS, and CSRF middleware",
    AREA_SECRETS: "APP_KEY, .env, cookies, and session management",
}

IDIOMS: Dict[str, str] = {
    AREA_CONFIG: "Set APP_DEBUG=false, force HTTPS, and restrict trusted proxies to IP ranges",
    AREA_AUTH: "Use Sanctum with abilities, Argon2id/bcrypt, and regenerate sessions on login",
    AREA_AUTHZ: "Define gates/policies and authorize every mutating action",
    AREA_ELOQUENT: "Use Eloquent or parameter binding; never interpolate input into SQL",
    AREA_XSS_CSRF: "Rely on Blade escaping; keep CSRF middleware enabled",
    AREA_SECRETS: "Keep APP_KEY in the environment, never commit .env, and set secure cookies",
}


def _debug_true(code: str) -> bool:
    return bool(re.search(r"(?i)(APP_DEBUG['\"]?\s*[,=]\s*true|['\"]debug['\"]\s*=>\s*true|debug\s*=\s*true)", code))


def _committed_env_secrets(code: str) -> bool:
    return bool(re.search(r"(?i)(APP_KEY\s*=\s*['\"]?[^'\"\s]{8,}|DB_PASSWORD\s*=\s*['\"]?[^'\"\s]{4,}|SANCTUM_TOKEN)", code))


def _string_interpolated_sql(code: str) -> bool:
    return bool(re.search(r"(?i)(DB::(statement|select|insert|update|delete)\s*\(\s*f['\"]|->from\s*\(\s*f['\"]|raw\s*\(\s*f['\"])", code))


def _mass_assignment(code: str) -> bool:
    return bool(re.search(r"(?i)(Model::create\s*\(\s*\$request|->fill\s*\(\s*\$request|create\s*\(\s*\$request->all)", code))


def _disabled_csrf(code: str) -> bool:
    return bool(re.search(r"(?i)(verifyCsrfToken\s*\(\s*\$request\s*\)|csrf_exempt|except\s*:)", code))


def _weak_password_hashing(code: str) -> bool:
    return bool(re.search(r"(?i)(password\s*=\s*['\"]|Hash::make\s*\(\s*['\"]|bcrypt\s*\(\s*['\"])", code))


def _insecure_cors(code: str) -> bool:
    return bool(re.search(r"(?i)(['\"]?allowedOrigins['\"]?\s*=>\s*\[\s*['\"]?\*|cors\.allow_origins\s*=\s*\[\s*['\"]?\*|Access-Control-Allow-Origin\s*:\s*['\"]?\*)", code))


def _session_fixation(code: str) -> bool:
    return bool(re.search(r"(?i)(login\(|authenticated\s*\()", code)) and bool(
        re.search(r"(?i)(session\(\)->(regenerate|start)|login\(|->login\s*\()", code)
    ) and not bool(re.search(r"(?i)regenerate\s*\(", code))


ANTI_PATTERNS: Dict[str, str] = {
    "debug_true": "APP_DEBUG enabled in production",
    "committed_env_secrets": "secrets committed in .env or config",
    "string_interpolated_sql": "string-interpolated SQL in DB/Eloquent calls",
    "mass_assignment": "mass assignment from request data into models",
    "disabled_csrf": "CSRF verification exempted or disabled",
    "weak_password_hashing": "weak or plaintext password handling",
    "insecure_cors": "wildcard CORS origins",
    "session_fixation": "login without session regeneration",
}
_ANTI_CHECKS = {
    "debug_true": _debug_true,
    "committed_env_secrets": _committed_env_secrets,
    "string_interpolated_sql": _string_interpolated_sql,
    "mass_assignment": _mass_assignment,
    "disabled_csrf": _disabled_csrf,
    "weak_password_hashing": _weak_password_hashing,
    "insecure_cors": _insecure_cors,
    "session_fixation": _session_fixation,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_CONFIG: ("production config", "https", "trusted proxy", "app_debug", "environment"),
        AREA_AUTH: ("authentication", "sanctum", "passport", "password hashing", "session"),
        AREA_AUTHZ: ("authorization", "gate", "policy", "ability", "role"),
        AREA_ELOQUENT: ("eloquent", "sql injection", "raw query", "db::statement"),
        AREA_XSS_CSRF: ("xss", "csrf", "blade", "escaping"),
        AREA_SECRETS: ("app_key", ".env", "cookie", "secrets", "session management"),
    }
    for area in (AREA_CONFIG, AREA_AUTH, AREA_AUTHZ, AREA_ELOQUENT, AREA_XSS_CSRF, AREA_SECRETS):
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


def laravel_security_patterns_production_config_decision(ok: bool) -> dict:
    """Decide the production_config decision.

    Grounded in the laravel_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"production_config": bool, "reason": str}``.
    """
    if ok:
        return {"production_config": True, "reason": "Set APP_DEBUG=false, force HTTPS, and restrict trusted proxies to IP ranges"}
    return {"production_config": False, "reason": "the production_config idiom is not satisfied"}
def laravel_security_patterns_authentication_decision(ok: bool) -> dict:
    """Decide the authentication decision.

    Grounded in the laravel_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"authentication": bool, "reason": str}``.
    """
    if ok:
        return {"authentication": True, "reason": "Use Sanctum with abilities, Argon2id/bcrypt, and regenerate sessions on login"}
    return {"authentication": False, "reason": "the authentication idiom is not satisfied"}
def laravel_security_patterns_authorization_decision(ok: bool) -> dict:
    """Decide the authorization decision.

    Grounded in the laravel_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"authorization": bool, "reason": str}``.
    """
    if ok:
        return {"authorization": True, "reason": "Define gates/policies and authorize every mutating action"}
    return {"authorization": False, "reason": "the authorization idiom is not satisfied"}
def laravel_security_patterns_eloquent_sql_decision(ok: bool) -> dict:
    """Decide the eloquent_sql decision.

    Grounded in the laravel_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"eloquent_sql": bool, "reason": str}``.
    """
    if ok:
        return {"eloquent_sql": True, "reason": "Use Eloquent or parameter binding; never interpolate input into SQL"}
    return {"eloquent_sql": False, "reason": "the eloquent_sql idiom is not satisfied"}
def laravel_security_patterns_xss_csrf_decision(ok: bool) -> dict:
    """Decide the xss_csrf decision.

    Grounded in the laravel_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"xss_csrf": bool, "reason": str}``.
    """
    if ok:
        return {"xss_csrf": True, "reason": "Rely on Blade escaping; keep CSRF middleware enabled"}
    return {"xss_csrf": False, "reason": "the xss_csrf idiom is not satisfied"}
def laravel_security_patterns_secrets_sessions_decision(ok: bool) -> dict:
    """Decide the secrets_sessions decision.

    Grounded in the laravel_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"secrets_sessions": bool, "reason": str}``.
    """
    if ok:
        return {"secrets_sessions": True, "reason": "Keep APP_KEY in the environment, never commit .env, and set secure cookies"}
    return {"secrets_sessions": False, "reason": "the secrets_sessions idiom is not satisfied"}
def laravel_security_patterns_anti_debug_true_decision(clean: bool) -> dict:
    """Decide the laravel_security_patterns anti-debug_true decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: APP_DEBUG enabled in production"}
    return {"clean": False, "reason": "anti-pattern present: APP_DEBUG enabled in production"}
def laravel_security_patterns_anti_committed_env_secrets_decision(clean: bool) -> dict:
    """Decide the laravel_security_patterns anti-committed_env_secrets decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: secrets committed in .env or config"}
    return {"clean": False, "reason": "anti-pattern present: secrets committed in .env or config"}
def laravel_security_patterns_anti_string_interpolated_sql_decision(clean: bool) -> dict:
    """Decide the laravel_security_patterns anti-string_interpolated_sql decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: string-interpolated SQL in DB/Eloquent calls"}
    return {"clean": False, "reason": "anti-pattern present: string-interpolated SQL in DB/Eloquent calls"}
def laravel_security_patterns_anti_mass_assignment_decision(clean: bool) -> dict:
    """Decide the laravel_security_patterns anti-mass_assignment decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: mass assignment from request data into models"}
    return {"clean": False, "reason": "anti-pattern present: mass assignment from request data into models"}
def laravel_security_patterns_anti_disabled_csrf_decision(clean: bool) -> dict:
    """Decide the laravel_security_patterns anti-disabled_csrf decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: CSRF verification exempted or disabled"}
    return {"clean": False, "reason": "anti-pattern present: CSRF verification exempted or disabled"}
def laravel_security_patterns_anti_weak_password_hashing_decision(clean: bool) -> dict:
    """Decide the laravel_security_patterns anti-weak_password_hashing decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: weak or plaintext password handling"}
    return {"clean": False, "reason": "anti-pattern present: weak or plaintext password handling"}
def laravel_security_patterns_anti_insecure_cors_decision(clean: bool) -> dict:
    """Decide the laravel_security_patterns anti-insecure_cors decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: wildcard CORS origins"}
    return {"clean": False, "reason": "anti-pattern present: wildcard CORS origins"}
def laravel_security_patterns_anti_session_fixation_decision(clean: bool) -> dict:
    """Decide the laravel_security_patterns anti-session_fixation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: login without session regeneration"}
    return {"clean": False, "reason": "anti-pattern present: login without session regeneration"}


@dataclass(frozen=True)
class LaravelSecurityReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_laravel_security_code(code: str) -> LaravelSecurityReview:
    area = classify_pattern_area(code)
    return LaravelSecurityReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: LaravelSecurityReview) -> str:
    lines = ["# Laravel Security Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
