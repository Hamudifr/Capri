"""Tests for capri_runtime.angular_developer_patterns (S561)."""

import dataclasses

import pytest

from capri_runtime.angular_developer_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_TOOLING, AREA_DI, AREA_FORMS,
    AREA_GENERATION, AREA_PROJECT, AREA_REACTIVITY, AREA_ROUTING,
    AngularDeveloperReview, classify_pattern_area, detect_anti_pattern, format_review,
    review_angular_developer_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 7
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("ng new project setup", AREA_PROJECT),
    ("generate component service", AREA_GENERATION),
    ("signals reactivity", AREA_REACTIVITY),
    ("template driven forms", AREA_FORMS),
    ("dependency injection provider", AREA_DI),
    ("lazy route routing", AREA_ROUTING),
    ("angular cli tooling", AREA_TOOLING),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_project():
    assert classify_pattern_area("unrelated") == AREA_PROJECT


@pytest.mark.parametrize("area", [AREA_TOOLING, AREA_DI, AREA_FORMS, AREA_GENERATION, AREA_PROJECT, AREA_REACTIVITY, AREA_ROUTING])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_PROJECT)


@pytest.mark.parametrize("anti,code", [
    ("no_version_analysis", "angular guidance without version analysis"),
    ("no_build_check", "angular project with build check skipped"),
    ("non_cli_scaffold", "hand write component instead of cli"),
    ("version_pinned_without_prompt", "ng new with version pinned without prompt"),
    ("css_inlined_without_styles", "global css with no component styles"),
    ("signal_forms_old_version", "signal forms on old version"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "no_version_analysis": "angular version analyzed before guidance",
        "no_build_check": "ng build ran and verified",
        "non_cli_scaffold": "ng generate used for scaffold",
        "version_pinned_without_prompt": "user specified version for ng new",
        "css_inlined_without_styles": "component styles scoped css used",
        "signal_forms_old_version": "version supports signal forms",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_angular_developer_code("ng new project setup")
    assert isinstance(review, AngularDeveloperReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_TOOLING


def test_review_clean_code_no_anti_patterns():
    review = review_angular_developer_code("angular version analyzed before guidance")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_angular_developer_code("ng build with build check skipped")
    text = format_review(review)
    assert "Angular Developer Review" in text
    assert review.area in text
    assert "no_build_check" in text


def test_angular_developer_patterns_project_setup_decision():
    import capri_runtime.angular_developer_patterns as m
    r1 = m.angular_developer_patterns_project_setup_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.angular_developer_patterns_project_setup_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_angular_developer_patterns_code_generation_decision():
    import capri_runtime.angular_developer_patterns as m
    r1 = m.angular_developer_patterns_code_generation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.angular_developer_patterns_code_generation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_angular_developer_patterns_reactivity_decision():
    import capri_runtime.angular_developer_patterns as m
    r1 = m.angular_developer_patterns_reactivity_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.angular_developer_patterns_reactivity_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_angular_developer_patterns_forms_decision():
    import capri_runtime.angular_developer_patterns as m
    r1 = m.angular_developer_patterns_forms_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.angular_developer_patterns_forms_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_angular_developer_patterns_dependency_injection_decision():
    import capri_runtime.angular_developer_patterns as m
    r1 = m.angular_developer_patterns_dependency_injection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.angular_developer_patterns_dependency_injection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_angular_developer_patterns_routing_ssr_decision():
    import capri_runtime.angular_developer_patterns as m
    r1 = m.angular_developer_patterns_routing_ssr_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.angular_developer_patterns_routing_ssr_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_angular_developer_patterns_cli_tooling_decision():
    import capri_runtime.angular_developer_patterns as m
    r1 = m.angular_developer_patterns_cli_tooling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.angular_developer_patterns_cli_tooling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_angular_developer_patterns_anti_no_version_analysis_decision():
    import capri_runtime.angular_developer_patterns as m
    r1 = m.angular_developer_patterns_anti_no_version_analysis_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.angular_developer_patterns_anti_no_version_analysis_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_angular_developer_patterns_anti_no_build_check_decision():
    import capri_runtime.angular_developer_patterns as m
    r1 = m.angular_developer_patterns_anti_no_build_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.angular_developer_patterns_anti_no_build_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_angular_developer_patterns_anti_non_cli_scaffold_decision():
    import capri_runtime.angular_developer_patterns as m
    r1 = m.angular_developer_patterns_anti_non_cli_scaffold_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.angular_developer_patterns_anti_non_cli_scaffold_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_angular_developer_patterns_anti_version_pinned_without_prompt_decision():
    import capri_runtime.angular_developer_patterns as m
    r1 = m.angular_developer_patterns_anti_version_pinned_without_prompt_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.angular_developer_patterns_anti_version_pinned_without_prompt_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_angular_developer_patterns_anti_css_inlined_without_styles_decision():
    import capri_runtime.angular_developer_patterns as m
    r1 = m.angular_developer_patterns_anti_css_inlined_without_styles_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.angular_developer_patterns_anti_css_inlined_without_styles_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_angular_developer_patterns_anti_signal_forms_old_version_decision():
    import capri_runtime.angular_developer_patterns as m
    r1 = m.angular_developer_patterns_anti_signal_forms_old_version_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.angular_developer_patterns_anti_signal_forms_old_version_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
