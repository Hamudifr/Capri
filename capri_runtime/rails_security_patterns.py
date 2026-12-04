"""Rails security patterns core (S443).

Deterministic, stdlib-only model of ECC's `rails-security` skill: Ruby on
Rails security practices for Rails 7.1+/8.x covering production
configuration, authentication, authorization, strong parameters, SQL
injection, XSS/output escaping, CSRF, file uploads, API security, and
dependency scanning. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and review**
machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> security area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (raw params mass assignment, string-interpolated SQL,
  html_safe/raw on user data, disabled CSRF, unfiltered logs, insecure
  host header, unvalidated uploads, debug in production);
* ``RailsSecurityReview`` / ``review_rails_security_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_CONFIG", "AREA_AUTH", "AREA_AUTHZ", "AREA_SQL", "AREA_XSS_CSRF",
    "AREA_SECRETS_UPLOADS", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "RailsSecurityReview", "review_rails_security_code", "format_review",
"rails_security_patterns_production_config_decision", "rails_security_patterns_authentication_decision", "rails_security_patterns_authorization_decision", "rails_security_patterns_sql_injection_decision", "rails_security_patterns_xss_csrf_decision", "rails_security_patterns_secrets_uploads_decision", "rails_security_patterns_anti_raw_params_mass_assignment_decision", "rails_security_patterns_anti_string_interpolated_sql_decision", "rails_security_patterns_anti_html_safe_raw_decision", "rails_security_patterns_anti_disabled_csrf_decision", "rails_security_patterns_anti_unfiltered_logs_decision", "rails_security_patterns_anti_insecure_host_header_decision", "rails_security_patterns_anti_unvalidated_uploads_decision", "rails_security_patterns_anti_debug_in_production_decision", ]

AREA_CONFIG = "production_config"
AREA_AUTH = "authentication"
AREA_AUTHZ = "authorization"
AREA_SQL = "sql_injection"
AREA_XSS_CSRF = "xss_csrf"
AREA_SECRETS_UPLOADS = "secrets_uploads"

PATTERN_AREAS: Dict[str, str] = {
    AREA_CONFIG: "production config, force_ssl, hosts, and logging filters",
    AREA_AUTH: "has_secure_password, authenticate_by, session rotation",
    AREA_AUTHZ: "policy objects, ownership scoping, and fail-closed verification",
    AREA_SQL: "Active Record parameterization and allowlisted ordering",
    AREA_XSS_CSRF: "ERB escaping, html_safe/raw, CSRF, and CSP",
    AREA_SECRETS_UPLOADS: "credentials, parameter filters, and file upload validation",
}

IDIOMS: Dict[str, str] = {
    AREA_CONFIG: "Set force_ssl, restrict config.hosts, and filter sensitive log parameters",
    AREA_AUTH: "Use has_secure_password/authenticate_by and reset_session on sign-in",
    AREA_AUTHZ: "Scope through the owner and verify authorization with after_action",
    AREA_SQL: "Use parameterized queries and allowlist order/sort inputs",
    AREA_XSS_CSRF: "Rely on ERB escaping; sanitize rich text and keep CSRF on",
    AREA_SECRETS_UPLOADS: "Filter secrets from logs and validate upload size/type/extension",
}


def _raw_params_mass_assignment(code: str) -> bool:
    return bool(re.search(r"(?i)(Model\.(new|create)\s*\(\s*params(\[|\.)|User\.new\s*\(\s*params)", code))


def _string_interpolated_sql(code: str) -> bool:
    return bool(re.search(r"(?i)(where\s*\(\s*[\"'].*#\{|order\s*\(\s*[\"'].*#\{|Arel\.sql\s*\(\s*f['\"])", code))


def _html_safe_raw(code: str) -> bool:
    return bool(re.search(r"(?i)(html_safe|\braw\s*\(|raw\s+@)", code)) and bool(
        re.search(r"(?i)(params|@comment|@data|user|request)", code)
    )


def _disabled_csrf(code: str) -> bool:
    return bool(re.search(r"(?i)(skip_before_action\s*:\s*verify_authenticity_token|skip_forgery_protection)", code))


def _unfiltered_logs(code: str) -> bool:
    return bool(re.search(r"(?i)filter_parameters", code)) and not bool(
        re.search(r"(?i)filter_parameters\s*\+?=.*(passw|secret|token|_key)", code)
    )


def _insecure_host_header(code: str) -> bool:
    return bool(re.search(r"(?i)config\.hosts\s*<<\s*['\"]\*|config\.hosts\s*=\s*\[\s*['\"]\*", code))


def _unvalidated_uploads(code: str) -> bool:
    return bool(re.search(r"(?i)(upload|attachment|file)\b", code)) and bool(
        re.search(r"(?i)(send|save|write)\s*\(.*(file|upload)", code)
    ) and not bool(re.search(r"(?i)(content_type|content_length|extension|validate)", code))


def _debug_in_production(code: str) -> bool:
    return bool(re.search(r"(?i)(config\.(debug|consider_all_requests_local)\s*=\s*true|RAILS_ENV\s*=\s*['\"]development)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "raw_params_mass_assignment": "raw params passed into models",
    "string_interpolated_sql": "string-interpolated SQL in where/order",
    "html_safe_raw": "html_safe or raw applied to user data",
    "disabled_csrf": "CSRF verification skipped",
    "unfiltered_logs": "sensitive parameters not filtered from logs",
    "insecure_host_header": "wildcard config.hosts accepting any Host header",
    "unvalidated_uploads": "file uploads without content/type validation",
    "debug_in_production": "debug mode enabled in a production config",
}
_ANTI_CHECKS = {
    "raw_params_mass_assignment": _raw_params_mass_assignment,
    "string_interpolated_sql": _string_interpolated_sql,
    "html_safe_raw": _html_safe_raw,
    "disabled_csrf": _disabled_csrf,
    "unfiltered_logs": _unfiltered_logs,
    "insecure_host_header": _insecure_host_header,
    "unvalidated_uploads": _unvalidated_uploads,
    "debug_in_production": _debug_in_production,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_CONFIG: ("production config", "force_ssl", "host header", "logging", "config"),
        AREA_AUTH: ("authentication", "has_secure_password", "session", "password reset"),
        AREA_AUTHZ: ("authorization", "policy", "ownership", "pundit", "authorize"),
        AREA_SQL: ("sql injection", "active record", "where clause", "order by"),
        AREA_XSS_CSRF: ("xss", "csrf", "html_safe", "erb", "csp"),
        AREA_SECRETS_UPLOADS: ("credentials", "upload", "file upload", "parameter filter", "secrets"),
    }
    for area in (AREA_CONFIG, AREA_AUTH, AREA_AUTHZ, AREA_SQL, AREA_XSS_CSRF, AREA_SECRETS_UPLOADS):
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


def rails_security_patterns_production_config_decision(ok: bool) -> dict:
    """Decide the production_config decision.

    Grounded in the rails_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"production_config": bool, "reason": str}``.
    """
    if ok:
        return {"production_config": True, "reason": "Set force_ssl, restrict config.hosts, and filter sensitive log parameters"}
    return {"production_config": False, "reason": "the production_config idiom is not satisfied"}
def rails_security_patterns_authentication_decision(ok: bool) -> dict:
    """Decide the authentication decision.

    Grounded in the rails_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"authentication": bool, "reason": str}``.
    """
    if ok:
        return {"authentication": True, "reason": "Use has_secure_password/authenticate_by and reset_session on sign-in"}
    return {"authentication": False, "reason": "the authentication idiom is not satisfied"}
def rails_security_patterns_authorization_decision(ok: bool) -> dict:
    """Decide the authorization decision.

    Grounded in the rails_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"authorization": bool, "reason": str}``.
    """
    if ok:
        return {"authorization": True, "reason": "Scope through the owner and verify authorization with after_action"}
    return {"authorization": False, "reason": "the authorization idiom is not satisfied"}
def rails_security_patterns_sql_injection_decision(ok: bool) -> dict:
    """Decide the sql_injection decision.

    Grounded in the rails_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"sql_injection": bool, "reason": str}``.
    """
    if ok:
        return {"sql_injection": True, "reason": "Use parameterized queries and allowlist order/sort inputs"}
    return {"sql_injection": False, "reason": "the sql_injection idiom is not satisfied"}
def rails_security_patterns_xss_csrf_decision(ok: bool) -> dict:
    """Decide the xss_csrf decision.

    Grounded in the rails_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"xss_csrf": bool, "reason": str}``.
    """
    if ok:
        return {"xss_csrf": True, "reason": "Rely on ERB escaping; sanitize rich text and keep CSRF on"}
    return {"xss_csrf": False, "reason": "the xss_csrf idiom is not satisfied"}
def rails_security_patterns_secrets_uploads_decision(ok: bool) -> dict:
    """Decide the secrets_uploads decision.

    Grounded in the rails_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"secrets_uploads": bool, "reason": str}``.
    """
    if ok:
        return {"secrets_uploads": True, "reason": "Filter secrets from logs and validate upload size/type/extension"}
    return {"secrets_uploads": False, "reason": "the secrets_uploads idiom is not satisfied"}
def rails_security_patterns_anti_raw_params_mass_assignment_decision(clean: bool) -> dict:
    """Decide the rails_security_patterns anti-raw_params_mass_assignment decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: raw params passed into models"}
    return {"clean": False, "reason": "anti-pattern present: raw params passed into models"}
def rails_security_patterns_anti_string_interpolated_sql_decision(clean: bool) -> dict:
    """Decide the rails_security_patterns anti-string_interpolated_sql decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: string-interpolated SQL in where/order"}
    return {"clean": False, "reason": "anti-pattern present: string-interpolated SQL in where/order"}
def rails_security_patterns_anti_html_safe_raw_decision(clean: bool) -> dict:
    """Decide the rails_security_patterns anti-html_safe_raw decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: html_safe or raw applied to user data"}
    return {"clean": False, "reason": "anti-pattern present: html_safe or raw applied to user data"}
def rails_security_patterns_anti_disabled_csrf_decision(clean: bool) -> dict:
    """Decide the rails_security_patterns anti-disabled_csrf decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: CSRF verification skipped"}
    return {"clean": False, "reason": "anti-pattern present: CSRF verification skipped"}
def rails_security_patterns_anti_unfiltered_logs_decision(clean: bool) -> dict:
    """Decide the rails_security_patterns anti-unfiltered_logs decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: sensitive parameters not filtered from logs"}
    return {"clean": False, "reason": "anti-pattern present: sensitive parameters not filtered from logs"}
def rails_security_patterns_anti_insecure_host_header_decision(clean: bool) -> dict:
    """Decide the rails_security_patterns anti-insecure_host_header decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: wildcard config.hosts accepting any Host header"}
    return {"clean": False, "reason": "anti-pattern present: wildcard config.hosts accepting any Host header"}
def rails_security_patterns_anti_unvalidated_uploads_decision(clean: bool) -> dict:
    """Decide the rails_security_patterns anti-unvalidated_uploads decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: file uploads without content/type validation"}
    return {"clean": False, "reason": "anti-pattern present: file uploads without content/type validation"}
def rails_security_patterns_anti_debug_in_production_decision(clean: bool) -> dict:
    """Decide the rails_security_patterns anti-debug_in_production decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: debug mode enabled in a production config"}
    return {"clean": False, "reason": "anti-pattern present: debug mode enabled in a production config"}


@dataclass(frozen=True)
class RailsSecurityReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_rails_security_code(code: str) -> RailsSecurityReview:
    area = classify_pattern_area(code)
    return RailsSecurityReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: RailsSecurityReview) -> str:
    lines = ["# Rails Security Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
