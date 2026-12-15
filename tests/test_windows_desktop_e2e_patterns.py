"""Tests for windows_desktop_e2e_patterns."""

import pytest

from capri_runtime import windows_desktop_e2e_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_UIA, m.AREA_TESTABILITY, m.AREA_PAGES,
        m.AREA_FRAMEWORKS, m.AREA_CI, m.AREA_DEBUGGING,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_UIA", "AREA_TESTABILITY", "AREA_PAGES",
        "AREA_FRAMEWORKS", "AREA_CI", "AREA_DEBUGGING",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('UI automation drives tests through the pywinauto UIA backend and element tree.') == m.AREA_UIA
    assert m.classify_pattern_area('Testability setup gives every interactive control a stable AutomationId first.') == m.AREA_TESTABILITY
    assert m.classify_pattern_area('Page object model wraps locators and waits in a base page with failure screenshots.') == m.AREA_PAGES
    assert m.classify_pattern_area('Framework coverage follows WPF, WinForms, Win32, and Qt specific guidance.') == m.AREA_FRAMEWORKS
    assert m.classify_pattern_area('CI integration runs the desktop suite on windows-latest with pytest.') == m.AREA_CI
    assert m.classify_pattern_area('Test debugging diagnoses flaky tests with Accessibility Insights and artifacts.') == m.AREA_DEBUGGING


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_UIA) == m.IDIOMS[m.AREA_UIA]
    assert m.select_idiom(m.AREA_TESTABILITY) == m.IDIOMS[m.AREA_TESTABILITY]
    assert m.select_idiom(m.AREA_PAGES) == m.IDIOMS[m.AREA_PAGES]
    assert m.select_idiom(m.AREA_FRAMEWORKS) == m.IDIOMS[m.AREA_FRAMEWORKS]
    assert m.select_idiom(m.AREA_CI) == m.IDIOMS[m.AREA_CI]
    assert m.select_idiom(m.AREA_DEBUGGING) == m.IDIOMS[m.AREA_DEBUGGING]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('interactive controls without a stable AutomationId before testing', ['no_automationid'])),
        (('tests relying on fragile text matching instead of AutomationId', ['text_matching'])),
        (('locators scattered across tests without a page object', ['no_page_object'])),
        (('Qt accessibility left disabled with manual object names', ['qt_accessibility_off'])),
        (('desktop suite run only on a local machine without CI', ['no_ci'])),
        (('flaky tests retried without diagnosing the root cause', ['no_diagnosis'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Drive tests through the pywinauto UIA backend against the element tree; Give every interactive control a stable AutomationId before writing tests; Wrap locators and waits in a base page with failure screenshots; Follow the framework-specific guidance for WPF, WinForms, Win32, and Qt; Run the desktop suite on windows-latest with pytest in CI; Diagnose flaky tests with Accessibility Insights and capture artifacts') == []


def test_review_is_frozen_dataclass():
    review = m.review_windows_desktop_e2e_code('Drive tests through the pywinauto UIA backend against the element tree; Give every interactive control a stable AutomationId before writing tests; Wrap locators and waits in a base page with failure screenshots; Follow the framework-specific guidance for WPF, WinForms, Win32, and Qt; Run the desktop suite on windows-latest with pytest in CI; Diagnose flaky tests with Accessibility Insights and capture artifacts')
    assert review.area == m.classify_pattern_area('Drive tests through the pywinauto UIA backend against the element tree; Give every interactive control a stable AutomationId before writing tests; Wrap locators and waits in a base page with failure screenshots; Follow the framework-specific guidance for WPF, WinForms, Win32, and Qt; Run the desktop suite on windows-latest with pytest in CI; Diagnose flaky tests with Accessibility Insights and capture artifacts')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_windows_desktop_e2e_code('Drive tests through the pywinauto UIA backend against the element tree; Give every interactive control a stable AutomationId before writing tests; Wrap locators and waits in a base page with failure screenshots; Follow the framework-specific guidance for WPF, WinForms, Win32, and Qt; Run the desktop suite on windows-latest with pytest in CI; Diagnose flaky tests with Accessibility Insights and capture artifacts')
    out = m.format_review(review)
    assert "# Windows Desktop E2E Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['interactive controls without a stable AutomationId before testing', 'tests relying on fragile text matching instead of AutomationId', 'locators scattered across tests without a page object', 'Qt accessibility left disabled with manual object names', 'desktop suite run only on a local machine without CI', 'flaky tests retried without diagnosing the root cause'])
    review = m.review_windows_desktop_e2e_code(code)
    assert set(review.anti_patterns) == {'no_page_object', 'no_ci', 'qt_accessibility_off', 'no_diagnosis', 'no_automationid', 'text_matching'}


def test_windows_desktop_e2e_patterns_ui_automation_decision():
    import capri_runtime.windows_desktop_e2e_patterns as m
    r1 = m.windows_desktop_e2e_patterns_ui_automation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.windows_desktop_e2e_patterns_ui_automation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_windows_desktop_e2e_patterns_testability_setup_decision():
    import capri_runtime.windows_desktop_e2e_patterns as m
    r1 = m.windows_desktop_e2e_patterns_testability_setup_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.windows_desktop_e2e_patterns_testability_setup_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_windows_desktop_e2e_patterns_page_object_model_decision():
    import capri_runtime.windows_desktop_e2e_patterns as m
    r1 = m.windows_desktop_e2e_patterns_page_object_model_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.windows_desktop_e2e_patterns_page_object_model_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_windows_desktop_e2e_patterns_framework_coverage_decision():
    import capri_runtime.windows_desktop_e2e_patterns as m
    r1 = m.windows_desktop_e2e_patterns_framework_coverage_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.windows_desktop_e2e_patterns_framework_coverage_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_windows_desktop_e2e_patterns_ci_integration_decision():
    import capri_runtime.windows_desktop_e2e_patterns as m
    r1 = m.windows_desktop_e2e_patterns_ci_integration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.windows_desktop_e2e_patterns_ci_integration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_windows_desktop_e2e_patterns_test_debugging_decision():
    import capri_runtime.windows_desktop_e2e_patterns as m
    r1 = m.windows_desktop_e2e_patterns_test_debugging_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.windows_desktop_e2e_patterns_test_debugging_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_windows_desktop_e2e_patterns_anti_no_automationid_decision():
    import capri_runtime.windows_desktop_e2e_patterns as m
    r1 = m.windows_desktop_e2e_patterns_anti_no_automationid_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.windows_desktop_e2e_patterns_anti_no_automationid_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_windows_desktop_e2e_patterns_anti_text_matching_decision():
    import capri_runtime.windows_desktop_e2e_patterns as m
    r1 = m.windows_desktop_e2e_patterns_anti_text_matching_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.windows_desktop_e2e_patterns_anti_text_matching_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_windows_desktop_e2e_patterns_anti_no_page_object_decision():
    import capri_runtime.windows_desktop_e2e_patterns as m
    r1 = m.windows_desktop_e2e_patterns_anti_no_page_object_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.windows_desktop_e2e_patterns_anti_no_page_object_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_windows_desktop_e2e_patterns_anti_qt_accessibility_off_decision():
    import capri_runtime.windows_desktop_e2e_patterns as m
    r1 = m.windows_desktop_e2e_patterns_anti_qt_accessibility_off_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.windows_desktop_e2e_patterns_anti_qt_accessibility_off_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_windows_desktop_e2e_patterns_anti_no_ci_decision():
    import capri_runtime.windows_desktop_e2e_patterns as m
    r1 = m.windows_desktop_e2e_patterns_anti_no_ci_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.windows_desktop_e2e_patterns_anti_no_ci_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_windows_desktop_e2e_patterns_anti_no_diagnosis_decision():
    import capri_runtime.windows_desktop_e2e_patterns as m
    r1 = m.windows_desktop_e2e_patterns_anti_no_diagnosis_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.windows_desktop_e2e_patterns_anti_no_diagnosis_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
