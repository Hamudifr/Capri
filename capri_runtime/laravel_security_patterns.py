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
]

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
