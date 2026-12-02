"""Django verification patterns core (S447).

Deterministic, stdlib-only model of ECC's `django-verification` skill:
the full Django verification loop — environment check, linting,
migration safety, pytest coverage, security scans, config review, and
diff review. The adoptable deterministic core is the **classification,
idiom selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> verification
  phase;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (DEBUG left in production config, unapplied migrations,
  missing coverage gate, vulnerable dependencies, hardcoded secrets in
  the diff, debug statements left, missing type hints);
* ``DjangoVerificationReview`` / ``review_django_verification_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_ENV", "AREA_LINT", "AREA_MIGRATIONS", "AREA_TESTS", "AREA_SECURITY",
    "AREA_CONFIG", "AREA_DIFF", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "DjangoVerificationReview", "review_django_verification_code",
    "format_review",
]

AREA_ENV = "environment_check"
AREA_LINT = "lint_format"
AREA_MIGRATIONS = "migrations"
AREA_TESTS = "tests_coverage"
AREA_SECURITY = "security_scan"
AREA_CONFIG = "config_review"
AREA_DIFF = "diff_review"

PATTERN_AREAS: Dict[str, str] = {
    AREA_ENV: "Python/env/variable environment checks",
    AREA_LINT: "mypy, ruff, black, isort, manage.py check",
    AREA_MIGRATIONS: "migration creation, application, and conflict checks",
    AREA_TESTS: "pytest with coverage targets",
    AREA_SECURITY: "pip-audit, bandit, gitleaks, deploy checks",
    AREA_CONFIG: "settings, logging, and API schema review",
    AREA_DIFF: "diff review for debug/TODO/secret leftovers",
}

IDIOMS: Dict[str, str] = {
    AREA_ENV: "Verify Python version, venv, and required env vars before anything else",
    AREA_LINT: "Run mypy, ruff, black, isort, and manage.py check --deploy",
    AREA_MIGRATIONS: "Check for unapplied migrations and conflicts before testing",
    AREA_TESTS: "Run pytest with coverage and per-component targets",
    AREA_SECURITY: "Run pip-audit, bandit, and secret scans",
    AREA_CONFIG: "Review settings, logging, and API schema for production readiness",
    AREA_DIFF: "Review the diff for debug statements, TODOs, and secrets",
}


def _debug_in_production_config(code: str) -> bool:
    return bool(re.search(r"(?i)(DEBUG\s*=\s*True|DEBUG\s*=\s*true)", code)) and bool(
        re.search(r"(?i)(production|deploy)", code)
    )


def _unapplied_migrations(code: str) -> bool:
    return bool(re.search(r"(?i)(showmigrations|makemigrations\s+--check|migrate\s+--plan)", code)) and bool(
        re.search(r"(?i)(unapplied|pending|conflict)", code)
    ) and not bool(re.search(r"(?i)(no unapplied|\bapplied\b|clean|0 unapplied)", code))


def _missing_coverage_gate(code: str) -> bool:
    return bool(re.search(r"(?i)(pytest|--cov)", code)) and bool(
        re.search(r"(?i)(coverage|cov)", code)
    ) and not bool(re.search(r"(?i)(--cov-fail-under|fail_under|threshold)", code))


def _vulnerable_dependencies(code: str) -> bool:
    return bool(re.search(r"(?i)(pip-audit|safety\s+check|dependency-check)", code)) and bool(
        re.search(r"(?i)(vulnerable|cve|vulnerabilit)", code)
    ) and not bool(re.search(r"(?i)(no (vulnerable|issues)|clean|pass)", code))


def _hardcoded_secrets_in_diff(code: str) -> bool:
    return bool(re.search(r"(?i)(git diff|diff\s+--stat)", code)) and bool(
        re.search(r"(?i)(secret|password|api_key|token)\s*=\s*['\"][^'\"]{4,}", code)
    )


def _debug_statements_left(code: str) -> bool:
    return bool(re.search(r"(?i)(print\s*\(|import pdb|breakpoint\s*\(|pdb\.set_trace)", code)) and bool(
        re.search(r"(?i)(diff|commit|staged)", code)
    )


def _missing_type_hints(code: str) -> bool:
    return bool(re.search(r"(?i)(mypy|type hint|type checking)", code)) and bool(
        re.search(r"(?i)(missing type|no type|untyped)", code)
    )


ANTI_PATTERNS: Dict[str, str] = {
    "debug_in_production_config": "DEBUG left enabled in a production config",
    "unapplied_migrations": "unapplied or conflicting migrations",
    "missing_coverage_gate": "tests run without a coverage fail-under gate",
    "vulnerable_dependencies": "vulnerable dependencies found",
    "hardcoded_secrets_in_diff": "hardcoded secrets in the diff",
    "debug_statements_left": "debug statements left in the diff",
    "missing_type_hints": "missing type hints on public functions",
}
_ANTI_CHECKS = {
    "debug_in_production_config": _debug_in_production_config,
    "unapplied_migrations": _unapplied_migrations,
    "missing_coverage_gate": _missing_coverage_gate,
    "vulnerable_dependencies": _vulnerable_dependencies,
    "hardcoded_secrets_in_diff": _hardcoded_secrets_in_diff,
    "debug_statements_left": _debug_statements_left,
    "missing_type_hints": _missing_type_hints,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_ENV: ("environment check", "env check", "python version", "venv", "env var"),
        AREA_LINT: ("lint", "mypy", "ruff", "black", "isort", "formatting"),
        AREA_MIGRATIONS: ("migration", "showmigrations", "migrate"),
        AREA_TESTS: ("test", "coverage", "pytest"),
        AREA_SECURITY: ("security scan", "pip-audit", "bandit", "gitleaks", "cve"),
        AREA_CONFIG: ("config review", "settings review", "logging", "api schema"),
        AREA_DIFF: ("diff review", "diff", "staged", "commit review"),
    }
    for area in (AREA_ENV, AREA_LINT, AREA_MIGRATIONS, AREA_TESTS, AREA_SECURITY, AREA_CONFIG, AREA_DIFF):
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
class DjangoVerificationReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_django_verification_code(code: str) -> DjangoVerificationReview:
    area = classify_pattern_area(code)
    return DjangoVerificationReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: DjangoVerificationReview) -> str:
    lines = ["# Django Verification Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
