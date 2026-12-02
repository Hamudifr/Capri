"""Laravel verification patterns core (S449).

Deterministic, stdlib-only model of ECC's `laravel-verification` skill:
the Laravel verification loop — environment checks, linting/static
analysis, tests with coverage, security/dependency checks, migrations,
and deployment readiness. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and review**
machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> verification
  phase;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (APP_DEBUG enabled, missing static analysis, vulnerable
  dependencies, destructive migration, cache not warmed, queue not
  configured);
* ``LaravelVerificationReview`` / ``review_laravel_verification_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_ENV", "AREA_LINT", "AREA_TESTS", "AREA_SECURITY", "AREA_MIGRATIONS",
    "AREA_DEPLOY", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "LaravelVerificationReview", "review_laravel_verification_code",
    "format_review",
]

AREA_ENV = "environment_check"
AREA_LINT = "lint_static"
AREA_TESTS = "tests_coverage"
AREA_SECURITY = "security_deps"
AREA_MIGRATIONS = "migrations"
AREA_DEPLOY = "deploy_readiness"

PATTERN_AREAS: Dict[str, str] = {
    AREA_ENV: "PHP/Composer/artisan environment checks",
    AREA_LINT: "Pint, PHPStan/Psalm static analysis",
    AREA_TESTS: "artisan test with coverage",
    AREA_SECURITY: "composer audit and dependency checks",
    AREA_MIGRATIONS: "migration pretend/status and rollback review",
    AREA_DEPLOY: "config/route/view cache, queue, and scheduler checks",
}

IDIOMS: Dict[str, str] = {
    AREA_ENV: "Verify PHP, Composer, artisan, and required env keys first",
    AREA_LINT: "Run Pint and PHPStan/Psalm before tests",
    AREA_TESTS: "Run artisan test with coverage",
    AREA_SECURITY: "Run composer audit for vulnerable dependencies",
    AREA_MIGRATIONS: "Review migrations with pretend/status and rollback safety",
    AREA_DEPLOY: "Warm caches and verify queue/scheduler configuration",
}


def _app_debug_enabled(code: str) -> bool:
    return bool(re.search(r"(?i)(APP_DEBUG\s*=\s*true|APP_DEBUG\s*[,=]\s*true)", code)) and bool(
        re.search(r"(?i)(production|deploy)", code)
    )


def _missing_static_analysis(code: str) -> bool:
    return bool(re.search(r"(?i)(phpstan|psalm|static analysis)", code)) and not bool(
        re.search(r"(?i)(phpstan\s+analyse|psalm\s+--|psalm\s+-)", code)
    )


def _vulnerable_dependencies(code: str) -> bool:
    return bool(re.search(r"(?i)(composer audit|audit)", code)) and bool(
        re.search(r"(?i)(vulnerable|cve|vulnerabilit)", code)
    ) and not bool(re.search(r"(?i)(no (vulnerable|issues)|clean|pass)", code))


def _destructive_migration(code: str) -> bool:
    return bool(re.search(r"(?i)(migrate|migration)", code)) and bool(
        re.search(r"(?i)(drop|delete|truncate|destroy|irreversible|data loss)", code)
    ) and not bool(re.search(r"(?i)(backup|rollback|down\s*\(\s*\))", code))


def _cache_not_warmed(code: str) -> bool:
    return bool(re.search(r"(?i)(config:cache|route:cache|view:cache|optimize:clear)", code)) and bool(
        re.search(r"(?i)(production|deploy|release)", code)
    ) and not bool(re.search(r"(?i)(warm|succeed|ok|passed)", code))


def _queue_not_configured(code: str) -> bool:
    return bool(re.search(r"(?i)(queue|scheduler|schedule:list|queue:failed)", code)) and bool(
        re.search(r"(?i)(production|deploy|release)", code)
    ) and bool(re.search(r"(?i)(\bnot\b|missing|unconfigured|disabled|down|failing)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "app_debug_enabled": "APP_DEBUG enabled for production",
    "missing_static_analysis": "static analysis not actually run",
    "vulnerable_dependencies": "vulnerable dependencies found",
    "destructive_migration": "destructive migration without backup/rollback",
    "cache_not_warmed": "production cache not warmed",
    "queue_not_configured": "queue/scheduler not configured for production",
}
_ANTI_CHECKS = {
    "app_debug_enabled": _app_debug_enabled,
    "missing_static_analysis": _missing_static_analysis,
    "vulnerable_dependencies": _vulnerable_dependencies,
    "destructive_migration": _destructive_migration,
    "cache_not_warmed": _cache_not_warmed,
    "queue_not_configured": _queue_not_configured,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_ENV: ("environment check", "env check", "php version", "composer install", "composer validate", "artisan about"),
        AREA_LINT: ("lint", "pint", "phpstan", "psalm", "static analysis"),
        AREA_TESTS: ("test", "coverage", "artisan test"),
        AREA_SECURITY: ("security", "composer audit", "dependency", "cve"),
        AREA_MIGRATIONS: ("migration", "migrate", "rollback"),
        AREA_DEPLOY: ("deploy", "cache", "queue", "scheduler", "release"),
    }
    for area in (AREA_ENV, AREA_LINT, AREA_TESTS, AREA_SECURITY, AREA_MIGRATIONS, AREA_DEPLOY):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_ENV


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_ENV])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class LaravelVerificationReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_laravel_verification_code(code: str) -> LaravelVerificationReview:
    area = classify_pattern_area(code)
    return LaravelVerificationReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: LaravelVerificationReview) -> str:
    lines = ["# Laravel Verification Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
