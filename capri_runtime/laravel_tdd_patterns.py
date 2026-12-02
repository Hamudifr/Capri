"""Laravel TDD patterns core (S448).

Deterministic, stdlib-only model of ECC's `laravel-tdd` skill:
test-driven development for Laravel with PHPUnit/Pest, model factories,
HTTP tests, Sanctum auth testing, and coverage. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> TDD area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (tests written after implementation, missing
  RefreshDatabase, factory state leak, bcrypt rounds not lowered, real
  queue in tests, no coverage gate);
* ``LaravelTddReview`` / ``review_laravel_tdd_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_TDD", "AREA_SETUP", "AREA_FACTORIES", "AREA_MODEL_TESTS",
    "AREA_HTTP_TESTS", "AREA_COVERAGE", "PATTERN_AREAS", "IDIOMS",
    "ANTI_PATTERNS", "classify_pattern_area", "select_idiom",
    "detect_anti_pattern", "LaravelTddReview", "review_laravel_tdd_code",
    "format_review",
]

AREA_TDD = "tdd_workflow"
AREA_SETUP = "test_setup"
AREA_FACTORIES = "factories"
AREA_MODEL_TESTS = "model_tests"
AREA_HTTP_TESTS = "http_tests"
AREA_COVERAGE = "coverage"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TDD: "RED-GREEN-REFACTOR test-first cycle",
    AREA_SETUP: "PHPUnit/Pest config, TestCase, and test env",
    AREA_FACTORIES: "Laravel model factories and states",
    AREA_MODEL_TESTS: "Eloquent model, scope, and relationship tests",
    AREA_HTTP_TESTS: "feature/HTTP and Sanctum API tests",
    AREA_COVERAGE: "coverage measurement and thresholds",
}

IDIOMS: Dict[str, str] = {
    AREA_TDD: "Write a failing test first, implement to green, then refactor",
    AREA_SETUP: "Configure PHPUnit with testing env, in-memory SQLite, and array drivers",
    AREA_FACTORIES: "Build reusable model factories with states and sequences",
    AREA_MODEL_TESTS: "Test scopes, relationships, and accessors with RefreshDatabase",
    AREA_HTTP_TESTS: "Test HTTP flows and API auth with actingAs and assertDatabaseHas",
    AREA_COVERAGE: "Measure coverage with Xdebug and enforce a threshold",
}


def _test_after_implementation(code: str) -> bool:
    return bool(re.search(r"(?i)(function\s+test_|public function test_)", code)) and bool(
        re.search(r"(?i)(public function|class\s+\w+)", code)
    ) and not bool(re.search(r"(?i)(assert|expect|->assert)", code))


def _missing_refresh_database(code: str) -> bool:
    return bool(re.search(r"(?i)(User::factory|Product::factory|::factory\s*\(\s*\)|->create\s*\(\s*\[)", code)) and bool(
        re.search(r"(?i)(class\s+\w+Test|function\s+test_)", code)
    ) and not bool(re.search(r"(?i)RefreshDatabase", code))


def _factory_leak_state(code: str) -> bool:
    return bool(re.search(r"(?i)(::factory\s*\(\s*\)->count\s*\(\s*\d+\s*\)|factory\s*\(\s*\)->count)", code)) and bool(
        re.search(r"(?i)(static|global|shared)", code)
    )


def _bcrypt_rounds_not_lowered(code: str) -> bool:
    return bool(re.search(r"(?i)BCRYPT_ROUNDS", code)) and not bool(
        re.search(r"(?i)BCRYPT_ROUNDS\s*[,=]\s*(4|5|6)\b", code)
    )


def _real_queue_in_tests(code: str) -> bool:
    return bool(re.search(r"(?i)QUEUE_CONNECTION\s*[,=]\s*['\"]?(database|redis|sync_false)", code)) or bool(
        re.search(r"(?i)QUEUE_CONNECTION\s*=\s*['\"]?(database|redis)", code)
    )


def _coverage_not_enforced(code: str) -> bool:
    return bool(re.search(r"(?i)(coverage|--coverage)", code)) and not bool(
        re.search(r"(?i)(fail-under|fail_under|min.*coverage|threshold)", code)
    )


ANTI_PATTERNS: Dict[str, str] = {
    "test_after_implementation": "tests written without a failing-first assertion",
    "missing_refresh_database": "factory tests without RefreshDatabase",
    "factory_leak_state": "factory batches leaking shared state",
    "bcrypt_rounds_not_lowered": "bcrypt rounds not lowered for test speed",
    "real_queue_in_tests": "real queue connection configured for tests",
    "coverage_not_enforced": "coverage configured without a fail-under gate",
}
_ANTI_CHECKS = {
    "test_after_implementation": _test_after_implementation,
    "missing_refresh_database": _missing_refresh_database,
    "factory_leak_state": _factory_leak_state,
    "bcrypt_rounds_not_lowered": _bcrypt_rounds_not_lowered,
    "real_queue_in_tests": _real_queue_in_tests,
    "coverage_not_enforced": _coverage_not_enforced,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_TDD: ("tdd", "red-green-refactor", "test first", "test-first"),
        AREA_SETUP: ("phpunit", "pest", "test setup", "testcase", "test env"),
        AREA_FACTORIES: ("factory", "factories", "model factory", "factory state"),
        AREA_MODEL_TESTS: ("model test", "eloquent test", "scope test", "relationship test"),
        AREA_HTTP_TESTS: ("http test", "feature test", "sanctum", "api test", "controller test"),
        AREA_COVERAGE: ("coverage", "xdebug", "coverage threshold"),
    }
    for area in (AREA_TDD, AREA_SETUP, AREA_FACTORIES, AREA_MODEL_TESTS, AREA_HTTP_TESTS, AREA_COVERAGE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_TDD


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_TDD])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class LaravelTddReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_laravel_tdd_code(code: str) -> LaravelTddReview:
    area = classify_pattern_area(code)
    return LaravelTddReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: LaravelTddReview) -> str:
    lines = ["# Laravel TDD Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
