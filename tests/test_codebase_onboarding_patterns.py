"""Tests for capri_runtime.codebase_onboarding_patterns (S501)."""

import dataclasses

import pytest

from capri_runtime.codebase_onboarding_patterns import (
    AREA_RECON, AREA_ARCH, AREA_CONVENTION, AREA_GUIDE, AREA_CLAUDE, AREA_FLOW,
    ANTI_PATTERNS, PATTERN_AREAS, CodebaseOnboardingReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_codebase_onboarding_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("reconnaissance", AREA_RECON),
    ("architecture mapping", AREA_ARCH),
    ("convention detection", AREA_CONVENTION),
    ("onboarding guide", AREA_GUIDE),
    ("starter claude md", AREA_CLAUDE),
    ("request lifecycle", AREA_FLOW),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_recon():
    assert classify_pattern_area("unrelated") == AREA_RECON


@pytest.mark.parametrize("area", [AREA_RECON, AREA_ARCH, AREA_CONVENTION, AREA_GUIDE, AREA_CLAUDE, AREA_FLOW])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_read_everything():
    code = "read every file in the codebase\n"
    assert "read_everything" in detect_anti_pattern(code)


def test_detect_guessed_stack():
    code = "the stack is guessed\n"
    assert "guessed_stack" in detect_anti_pattern(code)


def test_detect_replaced_claude_md():
    code = "overwrite claude.md entirely\n"
    assert "replaced_claude_md" in detect_anti_pattern(code)


def test_detect_verbose_guide():
    code = "the onboarding guide is too long\n"
    assert "verbose_guide" in detect_anti_pattern(code)


def test_detect_listing_all_deps():
    code = "list every dependency in the stack\n"
    assert "listing_all_deps" in detect_anti_pattern(code)


def test_detect_obvious_dirs():
    code = "the directory src needs no explanation\n"
    assert "obvious_dirs" in detect_anti_pattern(code)


def test_detect_readme_copy():
    code = "the guide repeats the readme\n"
    assert "readme_copy" in detect_anti_pattern(code)


def test_detect_unverified_convention():
    code = "the naming convention is guessed\n"
    assert "unverified_convention" in detect_anti_pattern(code)


def test_detect_no_artifact():
    code = "onboarding with no artifact\n"
    assert "no_artifact" in detect_anti_pattern(code)


def test_detect_clean():
    code = "parallel recon with glob and grep; verify the stack against the code; enhance existing claude.md\n"
    assert detect_anti_pattern(code) == []


def test_review_is_frozen_dataclass():
    review = review_codebase_onboarding_code("architecture mapping")
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"
    assert review.area == AREA_ARCH
    assert review.anti_patterns == ()


def test_format_review_renders_fields():
    review = review_codebase_onboarding_code("convention detection")
    text = format_review(review)
    assert "# Codebase Onboarding Review" in text
    assert f"area: {AREA_CONVENTION}" in text
    assert "idiom:" in text


def test_codebase_onboarding_patterns_reconnaissance_decision():
    import capri_runtime.codebase_onboarding_patterns as m
    r1 = m.codebase_onboarding_patterns_reconnaissance_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.codebase_onboarding_patterns_reconnaissance_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_codebase_onboarding_patterns_architecture_mapping_decision():
    import capri_runtime.codebase_onboarding_patterns as m
    r1 = m.codebase_onboarding_patterns_architecture_mapping_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.codebase_onboarding_patterns_architecture_mapping_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_codebase_onboarding_patterns_convention_detection_decision():
    import capri_runtime.codebase_onboarding_patterns as m
    r1 = m.codebase_onboarding_patterns_convention_detection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.codebase_onboarding_patterns_convention_detection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_codebase_onboarding_patterns_onboarding_guide_decision():
    import capri_runtime.codebase_onboarding_patterns as m
    r1 = m.codebase_onboarding_patterns_onboarding_guide_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.codebase_onboarding_patterns_onboarding_guide_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_codebase_onboarding_patterns_starter_claude_md_decision():
    import capri_runtime.codebase_onboarding_patterns as m
    r1 = m.codebase_onboarding_patterns_starter_claude_md_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.codebase_onboarding_patterns_starter_claude_md_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_codebase_onboarding_patterns_request_lifecycle_decision():
    import capri_runtime.codebase_onboarding_patterns as m
    r1 = m.codebase_onboarding_patterns_request_lifecycle_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.codebase_onboarding_patterns_request_lifecycle_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_codebase_onboarding_patterns_anti_read_everything_decision():
    import capri_runtime.codebase_onboarding_patterns as m
    r1 = m.codebase_onboarding_patterns_anti_read_everything_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.codebase_onboarding_patterns_anti_read_everything_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_codebase_onboarding_patterns_anti_guessed_stack_decision():
    import capri_runtime.codebase_onboarding_patterns as m
    r1 = m.codebase_onboarding_patterns_anti_guessed_stack_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.codebase_onboarding_patterns_anti_guessed_stack_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_codebase_onboarding_patterns_anti_replaced_claude_md_decision():
    import capri_runtime.codebase_onboarding_patterns as m
    r1 = m.codebase_onboarding_patterns_anti_replaced_claude_md_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.codebase_onboarding_patterns_anti_replaced_claude_md_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_codebase_onboarding_patterns_anti_verbose_guide_decision():
    import capri_runtime.codebase_onboarding_patterns as m
    r1 = m.codebase_onboarding_patterns_anti_verbose_guide_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.codebase_onboarding_patterns_anti_verbose_guide_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_codebase_onboarding_patterns_anti_listing_all_deps_decision():
    import capri_runtime.codebase_onboarding_patterns as m
    r1 = m.codebase_onboarding_patterns_anti_listing_all_deps_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.codebase_onboarding_patterns_anti_listing_all_deps_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_codebase_onboarding_patterns_anti_obvious_dirs_decision():
    import capri_runtime.codebase_onboarding_patterns as m
    r1 = m.codebase_onboarding_patterns_anti_obvious_dirs_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.codebase_onboarding_patterns_anti_obvious_dirs_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_codebase_onboarding_patterns_anti_readme_copy_decision():
    import capri_runtime.codebase_onboarding_patterns as m
    r1 = m.codebase_onboarding_patterns_anti_readme_copy_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.codebase_onboarding_patterns_anti_readme_copy_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_codebase_onboarding_patterns_anti_unverified_convention_decision():
    import capri_runtime.codebase_onboarding_patterns as m
    r1 = m.codebase_onboarding_patterns_anti_unverified_convention_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.codebase_onboarding_patterns_anti_unverified_convention_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_codebase_onboarding_patterns_anti_no_artifact_decision():
    import capri_runtime.codebase_onboarding_patterns as m
    r1 = m.codebase_onboarding_patterns_anti_no_artifact_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.codebase_onboarding_patterns_anti_no_artifact_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
