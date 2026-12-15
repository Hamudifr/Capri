"""React testing patterns core (S436).

Deterministic, stdlib-only model of ECC's `react-testing` skill: React
component testing with React Testing Library, Vitest/Jest, MSW network
mocking, accessibility assertions with axe, and the decision boundary
between component tests and Playwright/Cypress E2E. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> testing area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (container.querySelector, render-count assertions,
  mocking React, mocking child components by default, ignoring act
  warnings, shared mutable state, skipped tests that pass);
* ``ReactTestingReview`` / ``review_react_testing_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_COMPONENT", "AREA_HOOKS", "AREA_NETWORK", "AREA_A11Y",
    "AREA_COVERAGE", "AREA_PYRAMID", "PATTERN_AREAS", "IDIOMS",
    "ANTI_PATTERNS", "classify_pattern_area", "select_idiom",
    "detect_anti_pattern", "ReactTestingReview", "review_react_testing_code",
    "format_review",
"react_testing_patterns_component_tests_decision", "react_testing_patterns_custom_hook_tests_decision", "react_testing_patterns_network_mocking_decision", "react_testing_patterns_accessibility_assertions_decision", "react_testing_patterns_coverage_targets_decision", "react_testing_patterns_test_pyramid_decision", "react_testing_patterns_anti_container_query_selector_decision", "react_testing_patterns_anti_assert_render_count_decision", "react_testing_patterns_anti_mock_react_decision", "react_testing_patterns_anti_mock_child_components_decision", "react_testing_patterns_anti_ignore_act_warnings_decision", "react_testing_patterns_anti_shared_mutable_state_decision", "react_testing_patterns_anti_skipped_test_passes_decision", ]

AREA_COMPONENT = "component_tests"
AREA_HOOKS = "custom_hook_tests"
AREA_NETWORK = "network_mocking"
AREA_A11Y = "accessibility_assertions"
AREA_COVERAGE = "coverage_targets"
AREA_PYRAMID = "test_pyramid"

PATTERN_AREAS: Dict[str, str] = {
    AREA_COMPONENT: "behavior-focused component tests via RTL queries",
    AREA_HOOKS: "custom hook tests with renderHook and act",
    AREA_NETWORK: "MSW network-layer mocking",
    AREA_A11Y: "axe accessibility assertions",
    AREA_COVERAGE: "per-layer coverage targets",
    AREA_PYRAMID: "RTL vs Playwright CT vs E2E decision boundary",
}

IDIOMS: Dict[str, str] = {
    AREA_COMPONENT: "Test what the user sees: render with providers, query by role/label, assert visible output",
    AREA_HOOKS: "Use renderHook and wrap state changes in act; test through the public hook API only",
    AREA_NETWORK: "Mock at the network layer with MSW; set onUnhandledRequest to error",
    AREA_A11Y: "Run axe on every interactive component and assert no violations",
    AREA_COVERAGE: "Apply per-layer targets (utilities 90%, hooks 85%, components 80%) to behavior not lines",
    AREA_PYRAMID: "Route hook/presentational to RTL, layout/browser APIs to Playwright CT, full flows to E2E",
}


def _container_query_selector(code: str) -> bool:
    return bool(re.search(r"(?i)container\.(querySelector|querySelectorAll)\s*\(", code))


def _assert_render_count(code: str) -> bool:
    return bool(re.search(r"(?i)(render\.count|toHaveBeenCalledTimes\s*\(\s*\d+\s*\)|number of renders|render count)", code))


def _mock_react(code: str) -> bool:
    return bool(re.search(r"(?i)jest\.mock\s*\(\s*[\"']react[\"']", code)) or bool(
        re.search(r"(?i)vi\.mock\s*\(\s*[\"']react[\"']", code)
    )


def _mock_child_components(code: str) -> bool:
    return bool(re.search(r"(?i)jest\.(mock|spyOn)\s*\(.*(Child|Component)", code)) or bool(
        re.search(r"(?i)vi\.(mock|spyOn)\s*\(.*(Child|Component)", code)
    )


def _ignore_act_warnings(code: str) -> bool:
    if not re.search(r"(?i)\bact\s*\(", code):
        return False
    if not re.search(r"(?i)(console\.(error|warn)\s*=|mockImplementation|\.mockRestore|suppress)", code):
        return False
    return not bool(re.search(r"(?i)(mockRestore|try\s*\{|finally)", code))


def _shared_mutable_state(code: str) -> bool:
    return bool(re.search(r"(?i)(let\s+(state|data|result)\s*=|var\s+(state|data|result)\s*=)", code)) and bool(
        re.search(r"(?i)(beforeAll|beforeEach|test|it)\s*\(", code)
    ) and not bool(re.search(r"(?i)(const\s+(state|data|result)\s*=|reset)", code))


def _skipped_test_passes(code: str) -> bool:
    return bool(re.search(r"(?i)\b(it|test)\.skip\s*\(", code)) and bool(
        re.search(r"(?i)(expect|assert|toBe|toEqual)", code)
    )


ANTI_PATTERNS: Dict[str, str] = {
    "container_query_selector": "querying the container instead of accessible queries",
    "assert_render_count": "asserting on the number of renders",
    "mock_react": "mocking React or framework hooks",
    "mock_child_components": "mocking child components by default",
    "ignore_act_warnings": "ignoring act() warnings",
    "shared_mutable_state": "sharing mutable state across tests",
    "skipped_test_passes": "skipped tests that still pass without real assertions",
}
_ANTI_CHECKS = {
    "container_query_selector": _container_query_selector,
    "assert_render_count": _assert_render_count,
    "mock_react": _mock_react,
    "mock_child_components": _mock_child_components,
    "ignore_act_warnings": _ignore_act_warnings,
    "shared_mutable_state": _shared_mutable_state,
    "skipped_test_passes": _skipped_test_passes,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_COMPONENT: ("component test", "component testing", "render the component", "rtl query"),
        AREA_HOOKS: ("custom hook", "hook test", "renderhook", "usecounter"),
        AREA_NETWORK: ("network mocking", "msw", "mock service worker", "unhandled request"),
        AREA_A11Y: ("accessibility", "a11y", "axe", "tohavenoviolations"),
        AREA_COVERAGE: ("coverage", "coverage target", "coverage threshold"),
        AREA_PYRAMID: ("test pyramid", "playwright component", "cypress component", "e2e vs rtl", "jsdom"),
    }
    for area in (AREA_COMPONENT, AREA_HOOKS, AREA_NETWORK, AREA_A11Y, AREA_COVERAGE, AREA_PYRAMID):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_COMPONENT


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_COMPONENT])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def react_testing_patterns_component_tests_decision(ok: bool) -> dict:
    """Decide the component_tests decision.

    Grounded in the react_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"component_tests": bool, "reason": str}``.
    """
    if ok:
        return {"component_tests": True, "reason": "Test what the user sees: render with providers, query by role/label, assert visible output"}
    return {"component_tests": False, "reason": "the component_tests idiom is not satisfied"}
def react_testing_patterns_custom_hook_tests_decision(ok: bool) -> dict:
    """Decide the custom_hook_tests decision.

    Grounded in the react_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"custom_hook_tests": bool, "reason": str}``.
    """
    if ok:
        return {"custom_hook_tests": True, "reason": "Use renderHook and wrap state changes in act; test through the public hook API only"}
    return {"custom_hook_tests": False, "reason": "the custom_hook_tests idiom is not satisfied"}
def react_testing_patterns_network_mocking_decision(ok: bool) -> dict:
    """Decide the network_mocking decision.

    Grounded in the react_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"network_mocking": bool, "reason": str}``.
    """
    if ok:
        return {"network_mocking": True, "reason": "Mock at the network layer with MSW; set onUnhandledRequest to error"}
    return {"network_mocking": False, "reason": "the network_mocking idiom is not satisfied"}
def react_testing_patterns_accessibility_assertions_decision(ok: bool) -> dict:
    """Decide the accessibility_assertions decision.

    Grounded in the react_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"accessibility_assertions": bool, "reason": str}``.
    """
    if ok:
        return {"accessibility_assertions": True, "reason": "Run axe on every interactive component and assert no violations"}
    return {"accessibility_assertions": False, "reason": "the accessibility_assertions idiom is not satisfied"}
def react_testing_patterns_coverage_targets_decision(ok: bool) -> dict:
    """Decide the coverage_targets decision.

    Grounded in the react_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"coverage_targets": bool, "reason": str}``.
    """
    if ok:
        return {"coverage_targets": True, "reason": "Apply per-layer targets (utilities 90%, hooks 85%, components 80%) to behavior not lines"}
    return {"coverage_targets": False, "reason": "the coverage_targets idiom is not satisfied"}
def react_testing_patterns_test_pyramid_decision(ok: bool) -> dict:
    """Decide the test_pyramid decision.

    Grounded in the react_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"test_pyramid": bool, "reason": str}``.
    """
    if ok:
        return {"test_pyramid": True, "reason": "Route hook/presentational to RTL, layout/browser APIs to Playwright CT, full flows to E2E"}
    return {"test_pyramid": False, "reason": "the test_pyramid idiom is not satisfied"}
def react_testing_patterns_anti_container_query_selector_decision(clean: bool) -> dict:
    """Decide the react_testing_patterns anti-container_query_selector decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: querying the container instead of accessible queries"}
    return {"clean": False, "reason": "anti-pattern present: querying the container instead of accessible queries"}
def react_testing_patterns_anti_assert_render_count_decision(clean: bool) -> dict:
    """Decide the react_testing_patterns anti-assert_render_count decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: asserting on the number of renders"}
    return {"clean": False, "reason": "anti-pattern present: asserting on the number of renders"}
def react_testing_patterns_anti_mock_react_decision(clean: bool) -> dict:
    """Decide the react_testing_patterns anti-mock_react decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: mocking React or framework hooks"}
    return {"clean": False, "reason": "anti-pattern present: mocking React or framework hooks"}
def react_testing_patterns_anti_mock_child_components_decision(clean: bool) -> dict:
    """Decide the react_testing_patterns anti-mock_child_components decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: mocking child components by default"}
    return {"clean": False, "reason": "anti-pattern present: mocking child components by default"}
def react_testing_patterns_anti_ignore_act_warnings_decision(clean: bool) -> dict:
    """Decide the react_testing_patterns anti-ignore_act_warnings decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: ignoring act() warnings"}
    return {"clean": False, "reason": "anti-pattern present: ignoring act() warnings"}
def react_testing_patterns_anti_shared_mutable_state_decision(clean: bool) -> dict:
    """Decide the react_testing_patterns anti-shared_mutable_state decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: sharing mutable state across tests"}
    return {"clean": False, "reason": "anti-pattern present: sharing mutable state across tests"}
def react_testing_patterns_anti_skipped_test_passes_decision(clean: bool) -> dict:
    """Decide the react_testing_patterns anti-skipped_test_passes decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: skipped tests that still pass without real assertions"}
    return {"clean": False, "reason": "anti-pattern present: skipped tests that still pass without real assertions"}


@dataclass(frozen=True)
class ReactTestingReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_react_testing_code(code: str) -> ReactTestingReview:
    area = classify_pattern_area(code)
    return ReactTestingReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: ReactTestingReview) -> str:
    lines = ["# React Testing Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
