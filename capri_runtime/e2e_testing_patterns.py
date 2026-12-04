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
"e2e_testing_patterns_page_object_model_decision", "e2e_testing_patterns_test_structure_decision", "e2e_testing_patterns_playwright_config_decision", "e2e_testing_patterns_flaky_test_patterns_decision", "e2e_testing_patterns_artifact_management_decision", "e2e_testing_patterns_ci_cd_integration_decision", "e2e_testing_patterns_anti_arbitrary_timeouts_decision", "e2e_testing_patterns_anti_missing_autowait_decision", "e2e_testing_patterns_anti_click_during_animation_decision", "e2e_testing_patterns_anti_quarantine_without_fix_decision", "e2e_testing_patterns_anti_silent_unhandled_request_decision", "e2e_testing_patterns_anti_no_ci_retries_decision", "e2e_testing_patterns_anti_brittle_snapshot_assertions_decision", ]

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


def e2e_testing_patterns_page_object_model_decision(ok: bool) -> dict:
    """Decide the page_object_model decision.

    Grounded in the e2e_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"page_object_model": bool, "reason": str}``.
    """
    if ok:
        return {"page_object_model": True, "reason": "Encapsulate locators and actions in page objects; assert via locators"}
    return {"page_object_model": False, "reason": "the page_object_model idiom is not satisfied"}
def e2e_testing_patterns_test_structure_decision(ok: bool) -> dict:
    """Decide the test_structure decision.

    Grounded in the e2e_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"test_structure": bool, "reason": str}``.
    """
    if ok:
        return {"test_structure": True, "reason": "Group tests with test.describe and set up pages in beforeEach"}
    return {"test_structure": False, "reason": "the test_structure idiom is not satisfied"}
def e2e_testing_patterns_playwright_config_decision(ok: bool) -> dict:
    """Decide the playwright_config decision.

    Grounded in the e2e_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"playwright_config": bool, "reason": str}``.
    """
    if ok:
        return {"playwright_config": True, "reason": "Set retries/workers in CI and configure trace/screenshot/video on failure"}
    return {"playwright_config": False, "reason": "the playwright_config idiom is not satisfied"}
def e2e_testing_patterns_flaky_test_patterns_decision(ok: bool) -> dict:
    """Decide the flaky_test_patterns decision.

    Grounded in the e2e_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"flaky_test_patterns": bool, "reason": str}``.
    """
    if ok:
        return {"flaky_test_patterns": True, "reason": "Quarantine with a linked issue and diagnose with --repeat-each"}
    return {"flaky_test_patterns": False, "reason": "the flaky_test_patterns idiom is not satisfied"}
def e2e_testing_patterns_artifact_management_decision(ok: bool) -> dict:
    """Decide the artifact_management decision.

    Grounded in the e2e_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"artifact_management": bool, "reason": str}``.
    """
    if ok:
        return {"artifact_management": True, "reason": "Capture screenshots on failure and traces on first retry"}
    return {"artifact_management": False, "reason": "the artifact_management idiom is not satisfied"}
def e2e_testing_patterns_ci_cd_integration_decision(ok: bool) -> dict:
    """Decide the ci_cd_integration decision.

    Grounded in the e2e_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"ci_cd_integration": bool, "reason": str}``.
    """
    if ok:
        return {"ci_cd_integration": True, "reason": "Run playwright install, the suite, and upload artifacts in CI"}
    return {"ci_cd_integration": False, "reason": "the ci_cd_integration idiom is not satisfied"}
def e2e_testing_patterns_anti_arbitrary_timeouts_decision(clean: bool) -> dict:
    """Decide the e2e_testing_patterns anti-arbitrary_timeouts decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: arbitrary waitForTimeout instead of waiting on a condition"}
    return {"clean": False, "reason": "anti-pattern present: arbitrary waitForTimeout instead of waiting on a condition"}
def e2e_testing_patterns_anti_missing_autowait_decision(clean: bool) -> dict:
    """Decide the e2e_testing_patterns anti-missing_autowait decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: page.click without a locator's auto-wait"}
    return {"clean": False, "reason": "anti-pattern present: page.click without a locator's auto-wait"}
def e2e_testing_patterns_anti_click_during_animation_decision(clean: bool) -> dict:
    """Decide the e2e_testing_patterns anti-click_during_animation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: clicking during an animation without waiting for stability"}
    return {"clean": False, "reason": "anti-pattern present: clicking during an animation without waiting for stability"}
def e2e_testing_patterns_anti_quarantine_without_fix_decision(clean: bool) -> dict:
    """Decide the e2e_testing_patterns anti-quarantine_without_fix decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: quarantining flaky tests without a linked issue"}
    return {"clean": False, "reason": "anti-pattern present: quarantining flaky tests without a linked issue"}
def e2e_testing_patterns_anti_silent_unhandled_request_decision(clean: bool) -> dict:
    """Decide the e2e_testing_patterns anti-silent_unhandled_request decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: MSW onUnhandledRequest set to bypass/warn instead of error"}
    return {"clean": False, "reason": "anti-pattern present: MSW onUnhandledRequest set to bypass/warn instead of error"}
def e2e_testing_patterns_anti_no_ci_retries_decision(clean: bool) -> dict:
    """Decide the e2e_testing_patterns anti-no_ci_retries decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Playwright config without retries configured for CI"}
    return {"clean": False, "reason": "anti-pattern present: Playwright config without retries configured for CI"}
def e2e_testing_patterns_anti_brittle_snapshot_assertions_decision(clean: bool) -> dict:
    """Decide the e2e_testing_patterns anti-brittle_snapshot_assertions decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: toMatchSnapshot on component/DOM output"}
    return {"clean": False, "reason": "anti-pattern present: toMatchSnapshot on component/DOM output"}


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
