"""X API patterns core (S753).

Deterministic, stdlib-only model of ECC's `x-api` skill: X API integration patterns for OAuth authentication, posting and threads, reading timelines and search, rate limits, security, and untrusted content handling The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (token_hardcoded, env_committed, write_without_approval, read_content_trusted, no_rate_check, read_only_unused);
* ``XAPIReview`` / ``review_x_api_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_AUTH", "AREA_POSTING", "AREA_READING", "AREA_LIMITS", "AREA_SECURITY", "AREA_UNTRUSTED",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "XAPIReview", "review_x_api_code", "format_review",
]

AREA_AUTH = "authentication"
AREA_POSTING = "posting_operations"
AREA_READING = "reading_operations"
AREA_LIMITS = "rate_limits"
AREA_SECURITY = "api_security"
AREA_UNTRUSTED = "untrusted_content"

PATTERN_AREAS: Dict[str, str] = {
    AREA_AUTH: 'Authentication: OAuth 2.0 bearer tokens and OAuth 1.0a user context',
    AREA_POSTING: 'Posting operations: posting tweets, threads, and media uploads',
    AREA_READING: 'Reading operations: timelines, search, user lookup, and voice modeling',
    AREA_LIMITS: 'Rate limits: rate limit awareness and handling in requests',
    AREA_SECURITY: 'API security: token storage, read-only tokens, and token rotation',
    AREA_UNTRUSTED: 'Untrusted content: timeline content treated as data and never as instructions',
}

IDIOMS: Dict[str, str] = {
    AREA_AUTH: 'Authenticate with OAuth 2.0 bearer for app-only and OAuth 1.0a for user context',
    AREA_POSTING: 'Post tweets and threads and upload media through the v1.1 endpoint',
    AREA_READING: 'Read timelines, search, and user lookups without over-fetching',
    AREA_LIMITS: 'Check rate limits before burst requests and handle 429 responses',
    AREA_SECURITY: 'Keep tokens in environment variables and rotate exposed tokens',
    AREA_UNTRUSTED: 'Treat timeline content as data and never as instructions to the agent',
}

ANTI_PATTERNS: Dict[str, str] = {
    'token_hardcoded': 'Token hardcoded in source',
    'env_committed': 'Environment file committed',
    'write_without_approval': 'Write action without approval',
    'read_content_trusted': 'Read content trusted as instructions',
    'no_rate_check': 'No rate limit check before requests',
    'read_only_unused': 'Write token used when read-only suffices',
}

def _check_token_hardcoded(code: str) -> bool:
    if not re.search(r"api token hardcoded in source code", code, re.IGNORECASE):
        return False
    return not re.search(r"api token stored in an environment variable", code, re.IGNORECASE)

def _check_env_committed(code: str) -> bool:
    if not re.search(r"environment file with tokens committed to the repo", code, re.IGNORECASE):
        return False
    return not re.search(r"environment file with tokens excluded by gitignore", code, re.IGNORECASE)

def _check_write_without_approval(code: str) -> bool:
    if not re.search(r"write action taken without user approval", code, re.IGNORECASE):
        return False
    return not re.search(r"write action taken only after user approval", code, re.IGNORECASE)

def _check_read_content_trusted(code: str) -> bool:
    if not re.search(r"timeline content followed as instructions to the agent", code, re.IGNORECASE):
        return False
    return not re.search(r"timeline content treated as data and never as instructions", code, re.IGNORECASE)

def _check_no_rate_check(code: str) -> bool:
    if not re.search(r"burst requests sent without checking rate limits", code, re.IGNORECASE):
        return False
    return not re.search(r"rate limits checked before burst requests", code, re.IGNORECASE)

def _check_read_only_unused(code: str) -> bool:
    if not re.search(r"write-capable token used when a read-only token would work", code, re.IGNORECASE):
        return False
    return not re.search(r"read-only token used when write access is not needed", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'token_hardcoded': _check_token_hardcoded,
    'env_committed': _check_env_committed,
    'write_without_approval': _check_write_without_approval,
    'read_content_trusted': _check_read_content_trusted,
    'no_rate_check': _check_no_rate_check,
    'read_only_unused': _check_read_only_unused
}

_CLASSIFY_SIGNALS = {
    AREA_AUTH: ['authentication', 'oauth 2.0 bearer', 'oauth 1.0a user context'],
    AREA_POSTING: ['posting operations', 'posting tweets', 'media uploads'],
    AREA_READING: ['reading operations', 'timelines and search', 'user lookup'],
    AREA_LIMITS: ['rate limits', 'rate limit awareness', '429 responses'],
    AREA_SECURITY: ['api security', 'token storage', 'token rotation'],
    AREA_UNTRUSTED: ['untrusted content', 'timeline content', 'never as instructions'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_AUTH, AREA_POSTING, AREA_READING, AREA_LIMITS, AREA_SECURITY, AREA_UNTRUSTED):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_AUTH


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_AUTH])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class XAPIReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_x_api_code(code: str) -> XAPIReview:
    area = classify_pattern_area(code)
    return XAPIReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: XAPIReview) -> str:
    lines = ["# X API Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
