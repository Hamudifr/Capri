"""E2E testing patterns core (S439).

Deterministic, stdlib-only model of ECC's `e2e-testing` skill: Playwright
E2E patterns, Page Object Model, configuration, CI/CD integration,
artifact management, and flaky-test strategies. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> E2E area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (arbitrary timeouts, missing auto-wait, clicking during
  animation, quarantine without a fix, silent unhandled requests, no CI
  retries, brittle snapshot assertions);
* ``E2eTestingReview`` / ``review_e2e_testing_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_POM", "AREA_STRUCTURE", "AREA_CONFIG", "AREA_FLAKY",
    "AREA_ARTIFACTS", "AREA_CICD", "PATTERN_AREAS", "IDIOMS",
    "ANTI_PATTERNS", "classify_pattern_area", "select_idiom",
    "detect_anti_pattern", "E2eTestingReview", "review_e2e_testing_code",
    "format_review",
]

AREA_POM = "page_object_model"
AREA_STRUCTURE = "test_structure"
AREA_CONFIG = "playwright_config"
AREA_FLAKY = "flaky_test_patterns"
AREA_ARTIFACTS = "artifact_management"
AREA_CICD = "ci_cd_integration"

PATTERN_AREAS: Dict[str, str] = {
    AREA_POM: "Page Object Model encapsulation of locators and actions",
    AREA_STRUCTURE: "test.describe / beforeEach test structure",
    AREA_CONFIG: "Playwright config (retries, workers, projects)",
    AREA_FLAKY: "quarantine and flakiness diagnosis",
    AREA_ARTIFACTS: "screenshots, traces, and video artifacts",
    AREA_CICD: "GitHub Actions CI/CD integration",
}

IDIOMS: Dict[str, str] = {
    AREA_POM: "Encapsulate locators and actions in page objects; assert via locators",
    AREA_STRUCTURE: "Group tests with test.describe and set up pages in beforeEach",
    AREA_CONFIG: "Set retries/workers in CI and configure trace/screenshot/video on failure",
    AREA_FLAKY: "Quarantine with a linked issue and diagnose with --repeat-each",
    AREA_ARTIFACTS: "Capture screenshots on failure and traces on first retry",
    AREA_CICD: "Run playwright install, the suite, and upload artifacts in CI",
}


def _arbitrary_timeouts(code: str) -> bool:
    return bool(re.search(r"(?i)waitForTimeout\s*\(\s*\d+", code))


def _missing_autowait(code: str) -> bool:
    return bool(re.search(r"(?i)(page|page)\.click\s*\(\s*['\"]", code)) and not bool(
        re.search(r"(?i)\.locator\s*\(", code)
    )


def _click_during_animation(code: str) -> bool:
    return bool(re.search(r"(?i)page\.click\s*\(\s*['\"]", code)) and bool(
        re.search(r"(?i)(animation|transition|menu-item|fade)", code)
    ) and not bool(re.search(r"(?i)waitFor\s*\(|waitForLoadState", code))


def _quarantine_without_fix(code: str) -> bool:
    return bool(re.search(r"(?i)(test\.fixme|test\.skip)\s*\(\s*(true|process\.env\.CI)", code)) and bool(
        re.search(r"(?i)flaky", code)
    ) and not bool(re.search(r"(?i)(issue\s*#|linked|tracked)", code))


def _silent_unhandled_request(code: str) -> bool:
    if not re.search(r"(?i)(msw|setupServer|onUnhandledRequest)", code):
        return False
    return bool(re.search(r"(?i)onUnhandledRequest\s*:\s*\W*(bypass|warn)\b", code))


def _no_ci_retries(code: str) -> bool:
    if not re.search(r"(?i)(playwright\.config|defineConfig)", code):
        return False
    if not re.search(r"(?i)(retries|workers)", code):
        return False
    return not bool(re.search(r"(?i)retries\s*:\s*\d+", code))


def _brittle_snapshot_assertions(code: str) -> bool:
    return bool(re.search(r"(?i)toMatchSnapshot\s*\(\s*\)", code)) and bool(
        re.search(r"(?i)(component|dom|rendered)", code)
    )


ANTI_PATTERNS: Dict[str, str] = {
    "arbitrary_timeouts": "arbitrary waitForTimeout instead of waiting on a condition",
    "missing_autowait": "page.click without a locator's auto-wait",
    "click_during_animation": "clicking during an animation without waiting for stability",
    "quarantine_without_fix": "quarantining flaky tests without a linked issue",
    "silent_unhandled_request": "MSW onUnhandledRequest set to bypass/warn instead of error",
    "no_ci_retries": "Playwright config without retries configured for CI",
    "brittle_snapshot_assertions": "toMatchSnapshot on component/DOM output",
}
_ANTI_CHECKS = {
    "arbitrary_timeouts": _arbitrary_timeouts,
    "missing_autowait": _missing_autowait,
    "click_during_animation": _click_during_animation,
    "quarantine_without_fix": _quarantine_without_fix,
    "silent_unhandled_request": _silent_unhandled_request,
    "no_ci_retries": _no_ci_retries,
    "brittle_snapshot_assertions": _brittle_snapshot_assertions,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_POM: ("page object", "page object model", "pom", "locator encapsulation"),
        AREA_STRUCTURE: ("test structure", "test.describe", "beforeeach", "test organization"),
        AREA_CONFIG: ("playwright config", "configuration", "retries", "workers", "projects"),
        AREA_FLAKY: ("flaky", "flakiness", "quarantine", "repeat-each"),
        AREA_ARTIFACTS: ("artifact", "screenshot", "trace", "video"),
        AREA_CICD: ("ci/cd", "cicd", "github actions", "pipeline", "upload-artifact"),
    }
    for area in (AREA_POM, AREA_STRUCTURE, AREA_CONFIG, AREA_FLAKY, AREA_ARTIFACTS, AREA_CICD):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_POM


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_POM])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class E2eTestingReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_e2e_testing_code(code: str) -> E2eTestingReview:
    area = classify_pattern_area(code)
    return E2eTestingReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: E2eTestingReview) -> str:
    lines = ["# E2E Testing Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
