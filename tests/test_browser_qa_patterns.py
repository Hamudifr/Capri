"""Tests for capri_runtime.browser_qa_patterns (S569)."""

import dataclasses

import pytest

from capri_runtime.browser_qa_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_A11Y, AREA_INTERACT, AREA_SMOKE,
    AREA_VERDICT, AREA_VITAL, AREA_VISUAL,
    BrowserQaReview, classify_pattern_area, detect_anti_pattern, format_review,
    review_browser_qa_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("smoke test console", AREA_SMOKE),
    ("interaction test auth form", AREA_INTERACT),
    ("visual regression baseline", AREA_VISUAL),
    ("axe accessibility audit", AREA_A11Y),
    ("core web vitals lcp", AREA_VITAL),
    ("ship verdict decision", AREA_VERDICT),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_smoke():
    assert classify_pattern_area("unrelated") == AREA_SMOKE


@pytest.mark.parametrize("area", [AREA_A11Y, AREA_INTERACT, AREA_SMOKE, AREA_VERDICT, AREA_VITAL, AREA_VISUAL])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_SMOKE)


@pytest.mark.parametrize("anti,code", [
    ("mutating_on_prod", "mutating journey production checkout"),
    ("real_credentials", "real credentials used for login"),
    ("no_baseline_silent_pass", "no baseline silent pass"),
    ("axe_only_claim", "axe only accessible claim"),
    ("vitals_skipped", "core web vitals skipped"),
    ("no_verdict", "report with no verdict"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "mutating_on_prod": "checkout on staging with test creds",
        "real_credentials": "test credentials for login",
        "no_baseline_silent_pass": "no baseline report inconclusive",
        "axe_only_claim": "keyboard verified after axe",
        "vitals_skipped": "lcp checked in performance",
        "no_verdict": "ship verdict emitted",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_browser_qa_code("smoke test console")
    assert isinstance(review, BrowserQaReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_VERDICT


def test_review_clean_code_no_anti_patterns():
    review = review_browser_qa_code("checkout on staging with test creds")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_browser_qa_code("report with no verdict")
    text = format_review(review)
    assert "Browser QA Review" in text
    assert review.area in text
    assert "no_verdict" in text


def test_browser_qa_patterns_smoke_test_decision():
    import capri_runtime.browser_qa_patterns as m
    r1 = m.browser_qa_patterns_smoke_test_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.browser_qa_patterns_smoke_test_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_browser_qa_patterns_interaction_test_decision():
    import capri_runtime.browser_qa_patterns as m
    r1 = m.browser_qa_patterns_interaction_test_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.browser_qa_patterns_interaction_test_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_browser_qa_patterns_visual_regression_decision():
    import capri_runtime.browser_qa_patterns as m
    r1 = m.browser_qa_patterns_visual_regression_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.browser_qa_patterns_visual_regression_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_browser_qa_patterns_accessibility_audit_decision():
    import capri_runtime.browser_qa_patterns as m
    r1 = m.browser_qa_patterns_accessibility_audit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.browser_qa_patterns_accessibility_audit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_browser_qa_patterns_vitals_check_decision():
    import capri_runtime.browser_qa_patterns as m
    r1 = m.browser_qa_patterns_vitals_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.browser_qa_patterns_vitals_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_browser_qa_patterns_verdict_decision():
    import capri_runtime.browser_qa_patterns as m
    r1 = m.browser_qa_patterns_verdict_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.browser_qa_patterns_verdict_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_browser_qa_patterns_anti_mutating_on_prod_decision():
    import capri_runtime.browser_qa_patterns as m
    r1 = m.browser_qa_patterns_anti_mutating_on_prod_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.browser_qa_patterns_anti_mutating_on_prod_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_browser_qa_patterns_anti_real_credentials_decision():
    import capri_runtime.browser_qa_patterns as m
    r1 = m.browser_qa_patterns_anti_real_credentials_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.browser_qa_patterns_anti_real_credentials_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_browser_qa_patterns_anti_no_baseline_silent_pass_decision():
    import capri_runtime.browser_qa_patterns as m
    r1 = m.browser_qa_patterns_anti_no_baseline_silent_pass_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.browser_qa_patterns_anti_no_baseline_silent_pass_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_browser_qa_patterns_anti_axe_only_claim_decision():
    import capri_runtime.browser_qa_patterns as m
    r1 = m.browser_qa_patterns_anti_axe_only_claim_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.browser_qa_patterns_anti_axe_only_claim_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_browser_qa_patterns_anti_vitals_skipped_decision():
    import capri_runtime.browser_qa_patterns as m
    r1 = m.browser_qa_patterns_anti_vitals_skipped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.browser_qa_patterns_anti_vitals_skipped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_browser_qa_patterns_anti_no_verdict_decision():
    import capri_runtime.browser_qa_patterns as m
    r1 = m.browser_qa_patterns_anti_no_verdict_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.browser_qa_patterns_anti_no_verdict_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
