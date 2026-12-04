"""Tests for the E2E testing patterns runtime module (S439)."""

from capri_runtime.e2e_testing_patterns import (
    AREA_ARTIFACTS, AREA_CICD, AREA_CONFIG, AREA_FLAKY, AREA_POM,
    AREA_STRUCTURE, ANTI_PATTERNS, PATTERN_AREAS, classify_pattern_area,
    detect_anti_pattern, format_review, review_e2e_testing_code,
    select_idiom,
)

AREAS = {AREA_POM, AREA_STRUCTURE, AREA_CONFIG, AREA_FLAKY, AREA_ARTIFACTS, AREA_CICD}


class TestClassification:
    def test_every_area_registered(self):
        assert set(PATTERN_AREAS) == AREAS

    def test_classify_pom(self):
        assert classify_pattern_area("page object model") == AREA_POM

    def test_classify_structure(self):
        assert classify_pattern_area("test.describe structure") == AREA_STRUCTURE

    def test_classify_config(self):
        assert classify_pattern_area("playwright config retries") == AREA_CONFIG

    def test_classify_flaky(self):
        assert classify_pattern_area("flaky quarantine") == AREA_FLAKY

    def test_classify_artifacts(self):
        assert classify_pattern_area("screenshot trace artifacts") == AREA_ARTIFACTS

    def test_classify_cicd(self):
        assert classify_pattern_area("github actions ci/cd") == AREA_CICD

    def test_classify_unknown_falls_back(self):
        assert classify_pattern_area("unrelated") == AREA_POM


class TestIdioms:
    def test_idiom_non_empty(self):
        for area in AREAS:
            assert select_idiom(area)

    def test_unknown_area_falls_back(self):
        assert select_idiom("nope") == select_idiom(AREA_POM)


class TestAntiPatterns:
    def test_every_anti_pattern_documented(self):
        for name in ANTI_PATTERNS:
            assert ANTI_PATTERNS[name]

    def test_arbitrary_timeouts(self):
        assert "arbitrary_timeouts" in detect_anti_pattern("await page.waitForTimeout(5000)\n")

    def test_missing_autowait(self):
        assert "missing_autowait" in detect_anti_pattern("await page.click('[data-testid=btn]')\n")

    def test_autowait_clean(self):
        assert "missing_autowait" not in detect_anti_pattern("await page.locator('[data-testid=btn]').click()\n")

    def test_click_during_animation(self):
        assert "click_during_animation" in detect_anti_pattern("await page.click('[data-testid=menu-item]')\n# animation\n")

    def test_quarantine_without_fix(self):
        assert "quarantine_without_fix" in detect_anti_pattern("test.fixme(true, 'Flaky')\n")

    def test_quarantine_with_fix_clean(self):
        assert "quarantine_without_fix" not in detect_anti_pattern("test.fixme(true, 'Flaky - Issue #123')\n")

    def test_silent_unhandled_request(self):
        assert "silent_unhandled_request" in detect_anti_pattern("server.listen({ onUnhandledRequest: 'bypass' })\n")

    def test_strict_unhandled_request_clean(self):
        assert "silent_unhandled_request" not in detect_anti_pattern("server.listen({ onUnhandledRequest: 'error' })\n")

    def test_no_ci_retries(self):
        assert "no_ci_retries" in detect_anti_pattern("// playwright.config\nretries: undefined\n")

    def test_ci_retries_clean(self):
        assert "no_ci_retries" not in detect_anti_pattern("// playwright.config\nretries: 2\n")

    def test_brittle_snapshot_assertions(self):
        assert "brittle_snapshot_assertions" in detect_anti_pattern("expect(component).toMatchSnapshot()\n# rendered dom\n")

    def test_clean_code_no_anti(self):
        code = "await page.locator('#x').click()\nawait expect(el).toBeVisible()\n"
        assert detect_anti_pattern(code) == []


class TestReview:
    def test_review_returns_dataclass(self):
        rv = review_e2e_testing_code("await page.locator('#x').click()\n")
        assert rv.area in AREAS
        assert isinstance(rv.anti_patterns, tuple)
        assert rv.idiom

    def test_review_frozen(self):
        rv = review_e2e_testing_code("await page.locator('#x').click()\n")
        try:
            rv.area = AREA_POM
            raised = False
        except Exception:
            raised = True
        assert raised

    def test_review_records_anti_patterns(self):
        rv = review_e2e_testing_code("await page.waitForTimeout(5000)\n")
        assert "arbitrary_timeouts" in rv.anti_patterns

    def test_format_review(self):
        rv = review_e2e_testing_code("await page.locator('#x').click()\n")
        text = format_review(rv)
        assert "E2E Testing Pattern Review" in text
        assert rv.area in text


def test_e2e_testing_patterns_page_object_model_decision():
    import capri_runtime.e2e_testing_patterns as m
    r1 = m.e2e_testing_patterns_page_object_model_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.e2e_testing_patterns_page_object_model_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_e2e_testing_patterns_test_structure_decision():
    import capri_runtime.e2e_testing_patterns as m
    r1 = m.e2e_testing_patterns_test_structure_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.e2e_testing_patterns_test_structure_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_e2e_testing_patterns_playwright_config_decision():
    import capri_runtime.e2e_testing_patterns as m
    r1 = m.e2e_testing_patterns_playwright_config_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.e2e_testing_patterns_playwright_config_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_e2e_testing_patterns_flaky_test_patterns_decision():
    import capri_runtime.e2e_testing_patterns as m
    r1 = m.e2e_testing_patterns_flaky_test_patterns_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.e2e_testing_patterns_flaky_test_patterns_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_e2e_testing_patterns_artifact_management_decision():
    import capri_runtime.e2e_testing_patterns as m
    r1 = m.e2e_testing_patterns_artifact_management_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.e2e_testing_patterns_artifact_management_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_e2e_testing_patterns_ci_cd_integration_decision():
    import capri_runtime.e2e_testing_patterns as m
    r1 = m.e2e_testing_patterns_ci_cd_integration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.e2e_testing_patterns_ci_cd_integration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_e2e_testing_patterns_anti_arbitrary_timeouts_decision():
    import capri_runtime.e2e_testing_patterns as m
    r1 = m.e2e_testing_patterns_anti_arbitrary_timeouts_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.e2e_testing_patterns_anti_arbitrary_timeouts_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_e2e_testing_patterns_anti_missing_autowait_decision():
    import capri_runtime.e2e_testing_patterns as m
    r1 = m.e2e_testing_patterns_anti_missing_autowait_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.e2e_testing_patterns_anti_missing_autowait_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_e2e_testing_patterns_anti_click_during_animation_decision():
    import capri_runtime.e2e_testing_patterns as m
    r1 = m.e2e_testing_patterns_anti_click_during_animation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.e2e_testing_patterns_anti_click_during_animation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_e2e_testing_patterns_anti_quarantine_without_fix_decision():
    import capri_runtime.e2e_testing_patterns as m
    r1 = m.e2e_testing_patterns_anti_quarantine_without_fix_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.e2e_testing_patterns_anti_quarantine_without_fix_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_e2e_testing_patterns_anti_silent_unhandled_request_decision():
    import capri_runtime.e2e_testing_patterns as m
    r1 = m.e2e_testing_patterns_anti_silent_unhandled_request_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.e2e_testing_patterns_anti_silent_unhandled_request_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_e2e_testing_patterns_anti_no_ci_retries_decision():
    import capri_runtime.e2e_testing_patterns as m
    r1 = m.e2e_testing_patterns_anti_no_ci_retries_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.e2e_testing_patterns_anti_no_ci_retries_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_e2e_testing_patterns_anti_brittle_snapshot_assertions_decision():
    import capri_runtime.e2e_testing_patterns as m
    r1 = m.e2e_testing_patterns_anti_brittle_snapshot_assertions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.e2e_testing_patterns_anti_brittle_snapshot_assertions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
