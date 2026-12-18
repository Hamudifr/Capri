"""Windows Desktop E2E patterns core (S751).

Deterministic, stdlib-only model of ECC's `windows-desktop-e2e` skill: End-to-end testing for Windows native desktop apps with pywinauto and UI Automation covering WPF, WinForms, Win32, and Qt frameworks The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (no_automationid, text_matching, no_page_object, qt_accessibility_off, no_ci, no_diagnosis);
* ``WindowsDesktopE2EReview`` / ``review_windows_desktop_e2e_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_UIA", "AREA_TESTABILITY", "AREA_PAGES", "AREA_FRAMEWORKS", "AREA_CI", "AREA_DEBUGGING",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "WindowsDesktopE2EReview", "review_windows_desktop_e2e_code", "format_review",
"windows_desktop_e2e_patterns_ui_automation_decision", "windows_desktop_e2e_patterns_testability_setup_decision", "windows_desktop_e2e_patterns_page_object_model_decision", "windows_desktop_e2e_patterns_framework_coverage_decision", "windows_desktop_e2e_patterns_ci_integration_decision", "windows_desktop_e2e_patterns_test_debugging_decision", "windows_desktop_e2e_patterns_anti_no_automationid_decision", "windows_desktop_e2e_patterns_anti_text_matching_decision", "windows_desktop_e2e_patterns_anti_no_page_object_decision", "windows_desktop_e2e_patterns_anti_qt_accessibility_off_decision", "windows_desktop_e2e_patterns_anti_no_ci_decision", "windows_desktop_e2e_patterns_anti_no_diagnosis_decision", ]

AREA_UIA = "ui_automation"
AREA_TESTABILITY = "testability_setup"
AREA_PAGES = "page_object_model"
AREA_FRAMEWORKS = "framework_coverage"
AREA_CI = "ci_integration"
AREA_DEBUGGING = "test_debugging"

PATTERN_AREAS: Dict[str, str] = {
    AREA_UIA: 'UI automation: the UIA backend, element tree, and framework quality',
    AREA_TESTABILITY: 'Testability setup: stable AutomationId and accessible names per framework',
    AREA_PAGES: 'Page object model: base page with locators, waits, and screenshots',
    AREA_FRAMEWORKS: 'Framework coverage: WPF, WinForms, Win32, and Qt specific guidance',
    AREA_CI: 'CI integration: GitHub Actions windows-latest and pytest setup',
    AREA_DEBUGGING: 'Test debugging: flaky test diagnosis, Accessibility Insights, and artifacts',
}

IDIOMS: Dict[str, str] = {
    AREA_UIA: 'Drive tests through the pywinauto UIA backend against the element tree',
    AREA_TESTABILITY: 'Give every interactive control a stable AutomationId before writing tests',
    AREA_PAGES: 'Wrap locators and waits in a base page with failure screenshots',
    AREA_FRAMEWORKS: 'Follow the framework-specific guidance for WPF, WinForms, Win32, and Qt',
    AREA_CI: 'Run the desktop suite on windows-latest with pytest in CI',
    AREA_DEBUGGING: 'Diagnose flaky tests with Accessibility Insights and capture artifacts',
}

ANTI_PATTERNS: Dict[str, str] = {
    'no_automationid': 'Controls without a stable AutomationId',
    'text_matching': 'Reliance on fragile text matching',
    'no_page_object': 'Locators scattered without a page object',
    'qt_accessibility_off': 'Qt accessibility left disabled',
    'no_ci': 'Desktop suite not run in CI',
    'no_diagnosis': 'Flaky tests without diagnosis',
}

def _check_no_automationid(code: str) -> bool:
    if not re.search(r"interactive controls without a stable AutomationId before testing", code, re.IGNORECASE):
        return False
    return not re.search(r"every interactive control given a stable AutomationId first", code, re.IGNORECASE)

def _check_text_matching(code: str) -> bool:
    if not re.search(r"tests relying on fragile text matching instead of AutomationId", code, re.IGNORECASE):
        return False
    return not re.search(r"tests using stable AutomationId locators", code, re.IGNORECASE)

def _check_no_page_object(code: str) -> bool:
    if not re.search(r"locators scattered across tests without a page object", code, re.IGNORECASE):
        return False
    return not re.search(r"locators wrapped in a base page object", code, re.IGNORECASE)

def _check_qt_accessibility_off(code: str) -> bool:
    if not re.search(r"Qt accessibility left disabled with manual object names", code, re.IGNORECASE):
        return False
    return not re.search(r"Qt accessibility enabled with proper object names", code, re.IGNORECASE)

def _check_no_ci(code: str) -> bool:
    if not re.search(r"desktop suite run only on a local machine without CI", code, re.IGNORECASE):
        return False
    return not re.search(r"desktop suite run on windows-latest in CI", code, re.IGNORECASE)

def _check_no_diagnosis(code: str) -> bool:
    if not re.search(r"flaky tests retried without diagnosing the root cause", code, re.IGNORECASE):
        return False
    return not re.search(r"flaky tests diagnosed with Accessibility Insights before retrying", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'no_automationid': _check_no_automationid,
    'text_matching': _check_text_matching,
    'no_page_object': _check_no_page_object,
    'qt_accessibility_off': _check_qt_accessibility_off,
    'no_ci': _check_no_ci,
    'no_diagnosis': _check_no_diagnosis
}

_CLASSIFY_SIGNALS = {
    AREA_UIA: ['ui automation', 'uia backend', 'element tree'],
    AREA_TESTABILITY: ['testability setup', 'automationid', 'accessible names'],
    AREA_PAGES: ['page object model', 'base page', 'locators and waits'],
    AREA_FRAMEWORKS: ['framework coverage', 'wpf, winforms', 'qt guidance'],
    AREA_CI: ['ci integration', 'windows-latest', 'pytest setup'],
    AREA_DEBUGGING: ['test debugging', 'flaky test diagnosis', 'accessibility insights'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_UIA, AREA_TESTABILITY, AREA_PAGES, AREA_FRAMEWORKS, AREA_CI, AREA_DEBUGGING):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_UIA


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_UIA])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def windows_desktop_e2e_patterns_ui_automation_decision(ok: bool) -> dict:
    """Decide the ui_automation decision.

    Grounded in the windows_desktop_e2e_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"ui_automation": bool, "reason": str}``.
    """
    if ok:
        return {"ui_automation": True, "reason": "Drive tests through the pywinauto UIA backend against the element tree"}
    return {"ui_automation": False, "reason": "the ui_automation idiom is not satisfied"}
def windows_desktop_e2e_patterns_testability_setup_decision(ok: bool) -> dict:
    """Decide the testability_setup decision.

    Grounded in the windows_desktop_e2e_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"testability_setup": bool, "reason": str}``.
    """
    if ok:
        return {"testability_setup": True, "reason": "Give every interactive control a stable AutomationId before writing tests"}
    return {"testability_setup": False, "reason": "the testability_setup idiom is not satisfied"}
def windows_desktop_e2e_patterns_page_object_model_decision(ok: bool) -> dict:
    """Decide the page_object_model decision.

    Grounded in the windows_desktop_e2e_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"page_object_model": bool, "reason": str}``.
    """
    if ok:
        return {"page_object_model": True, "reason": "Wrap locators and waits in a base page with failure screenshots"}
    return {"page_object_model": False, "reason": "the page_object_model idiom is not satisfied"}
def windows_desktop_e2e_patterns_framework_coverage_decision(ok: bool) -> dict:
    """Decide the framework_coverage decision.

    Grounded in the windows_desktop_e2e_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"framework_coverage": bool, "reason": str}``.
    """
    if ok:
        return {"framework_coverage": True, "reason": "Follow the framework-specific guidance for WPF, WinForms, Win32, and Qt"}
    return {"framework_coverage": False, "reason": "the framework_coverage idiom is not satisfied"}
def windows_desktop_e2e_patterns_ci_integration_decision(ok: bool) -> dict:
    """Decide the ci_integration decision.

    Grounded in the windows_desktop_e2e_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"ci_integration": bool, "reason": str}``.
    """
    if ok:
        return {"ci_integration": True, "reason": "Run the desktop suite on windows-latest with pytest in CI"}
    return {"ci_integration": False, "reason": "the ci_integration idiom is not satisfied"}
def windows_desktop_e2e_patterns_test_debugging_decision(ok: bool) -> dict:
    """Decide the test_debugging decision.

    Grounded in the windows_desktop_e2e_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"test_debugging": bool, "reason": str}``.
    """
    if ok:
        return {"test_debugging": True, "reason": "Diagnose flaky tests with Accessibility Insights and capture artifacts"}
    return {"test_debugging": False, "reason": "the test_debugging idiom is not satisfied"}
def windows_desktop_e2e_patterns_anti_no_automationid_decision(clean: bool) -> dict:
    """Decide the windows_desktop_e2e_patterns anti-no_automationid decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Controls without a stable AutomationId"}
    return {"clean": False, "reason": "anti-pattern present: Controls without a stable AutomationId"}
def windows_desktop_e2e_patterns_anti_text_matching_decision(clean: bool) -> dict:
    """Decide the windows_desktop_e2e_patterns anti-text_matching decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Reliance on fragile text matching"}
    return {"clean": False, "reason": "anti-pattern present: Reliance on fragile text matching"}
def windows_desktop_e2e_patterns_anti_no_page_object_decision(clean: bool) -> dict:
    """Decide the windows_desktop_e2e_patterns anti-no_page_object decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Locators scattered without a page object"}
    return {"clean": False, "reason": "anti-pattern present: Locators scattered without a page object"}
def windows_desktop_e2e_patterns_anti_qt_accessibility_off_decision(clean: bool) -> dict:
    """Decide the windows_desktop_e2e_patterns anti-qt_accessibility_off decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Qt accessibility left disabled"}
    return {"clean": False, "reason": "anti-pattern present: Qt accessibility left disabled"}
def windows_desktop_e2e_patterns_anti_no_ci_decision(clean: bool) -> dict:
    """Decide the windows_desktop_e2e_patterns anti-no_ci decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Desktop suite not run in CI"}
    return {"clean": False, "reason": "anti-pattern present: Desktop suite not run in CI"}
def windows_desktop_e2e_patterns_anti_no_diagnosis_decision(clean: bool) -> dict:
    """Decide the windows_desktop_e2e_patterns anti-no_diagnosis decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Flaky tests without diagnosis"}
    return {"clean": False, "reason": "anti-pattern present: Flaky tests without diagnosis"}


@dataclass(frozen=True)
class WindowsDesktopE2EReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_windows_desktop_e2e_code(code: str) -> WindowsDesktopE2EReview:
    area = classify_pattern_area(code)
    return WindowsDesktopE2EReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: WindowsDesktopE2EReview) -> str:
    lines = ["# Windows Desktop E2E Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
