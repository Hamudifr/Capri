"""Deterministic pattern rules for the mailtrap-email-integration skill (S617).

Adopts the mailtrap-email-integration ECC skill: transactional email
sending via Mailtrap's Email API with sandbox/production separation,
domain verification, and fallible send handling.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_SEPARATION", "AREA_AUTH", "AREA_VERIFICATION", "AREA_SEND",
    "AREA_ERRORS", "AREA_DEBUG",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "MailtrapEmailIntegrationReview", "review_mailtrap_email_integration_code",
    "format_review",
]

AREA_SEPARATION = "environment_separation"
AREA_AUTH = "authentication"
AREA_VERIFICATION = "domain_verification"
AREA_SEND = "send_implementation"
AREA_ERRORS = "error_handling"
AREA_DEBUG = "delivery_debugging"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SEPARATION: "Environment separation: route non-production environments to the Sandbox endpoint",
    AREA_AUTH: "Authentication: Bearer tokens scoped per project, sandbox and production separate",
    AREA_VERIFICATION: "Domain verification: verify SPF, DKIM, and DMARC records before production sending",
    AREA_SEND: "Send implementation: POST to the send API with from, to, subject, and html",
    AREA_ERRORS: "Error handling: check response status, log failures, and surface actionable errors",
    AREA_DEBUG: "Delivery debugging: log recipient, template, timestamp, and response code for failures",
}

IDIOMS: Dict[str, str] = {
    AREA_SEPARATION: "Point dev and staging at the Sandbox endpoint, never the production sending endpoint",
    AREA_AUTH: "Keep sandbox and production tokens in separate environment variables",
    AREA_VERIFICATION: "Verify sending domain DNS records before enabling production sending",
    AREA_SEND: "Treat email sending as a fallible network call and check the response status",
    AREA_ERRORS: "Wrap sends in try/catch and surface actionable errors instead of silent failures",
    AREA_DEBUG: "Log delivery failures with recipient, template, timestamp, and response code",
}


def _prod_endpoint_in_dev(code: str) -> bool:
    return bool(re.search(r"(?i)(endpoint|dev|sandbox)", code)) and bool(
        re.search(r"(?i)(production.*endpoint.*in.*dev|dev.*pointed.*at.*production.*send)", code)
    ) and not bool(re.search(r"(?i)(sandbox.*endpoint.*in.*dev|dev.*routed.*sandbox)", code))


def _token_hardcoded(code: str) -> bool:
    return bool(re.search(r"(?i)(token|api.?key|credential)", code)) and bool(
        re.search(r"(?i)(token.*hardcoded|api.*key.*in.*source|token.*literal.*in.*code)", code)
    ) and not bool(re.search(r"(?i)(token.*from.*env|token.*from.*secrets)", code))


def _send_before_verification(code: str) -> bool:
    return bool(re.search(r"(?i)(verification|send|domain)", code)) and bool(
        re.search(r"(?i)(send.*before.*domain.*verification|sending.*enabled.*before.*verified|dkim.*not.*verified)", code)
    ) and not bool(re.search(r"(?i)(verified.*before.*send|dkim.*checked)", code))


def _no_retry_handling(code: str) -> bool:
    return bool(re.search(r"(?i)(retry|error|handling)", code)) and bool(
        re.search(r"(?i)(no.*retry.*handling|error.*handling.*missing|failures.*silent)", code)
    ) and not bool(re.search(r"(?i)(retry.*implemented|errors.*handled)", code))


def _shared_token(code: str) -> bool:
    return bool(re.search(r"(?i)(token|environment)", code)) and bool(
        re.search(r"(?i)(shared.*token.*across.*env|one.*token.*for.*both)", code)
    ) and not bool(re.search(r"(?i)(tokens.*separate|separate.*env.*tokens)", code))


def _no_failure_logging(code: str) -> bool:
    return bool(re.search(r"(?i)(log|failure|delivery)", code)) and bool(
        re.search(r"(?i)(no.*failure.*logging|delivery.*failures.*not.*logged)", code)
    ) and not bool(re.search(r"(?i)(failures.*logged|delivery.*logged)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "prod_endpoint_in_dev": "The production sending endpoint is used in dev or test",
    "token_hardcoded": "API tokens are hardcoded in source instead of loaded from environment",
    "send_before_verification": "Sending is enabled before domain verification completes",
    "no_retry_handling": "Send failures have no retry or error handling and fail silently",
    "shared_token": "One token is shared across sandbox and production environments",
    "no_failure_logging": "Delivery failures are not logged with debugging context",
}

_ANTI_CHECKS = {
    "prod_endpoint_in_dev": _prod_endpoint_in_dev,
    "token_hardcoded": _token_hardcoded,
    "send_before_verification": _send_before_verification,
    "no_retry_handling": _no_retry_handling,
    "shared_token": _shared_token,
    "no_failure_logging": _no_failure_logging,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_SEPARATION: ("sandbox", "environment", "dev", "staging"),
        AREA_AUTH: ("auth", "token", "bearer"),
        AREA_VERIFICATION: ("verification", "dkim", "spf", "dmarc", "domain"),
        AREA_SEND: ("send", "api/send", "post", "implementation"),
        AREA_ERRORS: ("error", "retry", "handling", "fallible"),
        AREA_DEBUG: ("debug", "delivery", "log", "troubleshoot"),
    }
    for area in (AREA_SEPARATION, AREA_AUTH, AREA_VERIFICATION,
                 AREA_SEND, AREA_ERRORS, AREA_DEBUG):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SEPARATION


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SEPARATION])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


@dataclass(frozen=True)
class MailtrapEmailIntegrationReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_mailtrap_email_integration_code(code: str) -> MailtrapEmailIntegrationReview:
    area = classify_pattern_area(code)
    return MailtrapEmailIntegrationReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: MailtrapEmailIntegrationReview) -> str:
    lines = [
        "# Mailtrap Email Integration Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
