"""Tests for capri_runtime.configure_ecc_patterns (S536)."""

import dataclasses

import pytest

from capri_runtime.configure_ecc_patterns import (
    AREA_DETECT, AREA_ROUTING, AREA_PATH, AREA_VERIFY, AREA_CONFIRM, AREA_HARNESS,
    ANTI_PATTERNS, PATTERN_AREAS, ConfigureEccReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_configure_ecc_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("harness detection detect the active harness", AREA_DETECT),
    ("routing correct setup path", AREA_ROUTING),
    ("setup path claude code codex kimi", AREA_PATH),
    ("verification verify the installed", AREA_VERIFY),
    ("confirmation confirm each", AREA_CONFIRM),
    ("harness support supported harness", AREA_HARNESS),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_detect():
    assert classify_pattern_area("unrelated") == AREA_DETECT


@pytest.mark.parametrize("area", [AREA_DETECT, AREA_ROUTING, AREA_PATH, AREA_VERIFY, AREA_CONFIRM, AREA_HARNESS])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_DETECT)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("harness detected, correct path, verified setup, confirmed with user") == []


def test_detect_skip_detection():
    assert "skip_detection" in detect_anti_pattern("harness setup that skips the detection and detection omitted")


def test_detect_wrong_harness_path():
    assert "wrong_harness_path" in detect_anti_pattern("setup that misroutes the harness and wrong harness path")


def test_detect_manual_without_wizard():
    assert "manual_without_wizard" in detect_anti_pattern("configure manually without the wizard and no wizard used")


def test_detect_unverified_setup():
    assert "unverified_setup" in detect_anti_pattern("setup unverified and no verification after, skip verification")


def test_detect_no_post_verification():
    assert "no_post_verification" in detect_anti_pattern("check with no post setup verification and post setup check omitted")


def test_detect_mixed_harness_config():
    assert "mixed_harness_config" in detect_anti_pattern("harness config with a mixed harness config")


def test_detect_force_claude_path():
    assert "force_claude_path" in detect_anti_pattern("claude codex kimi and force the claude path regardless")


def test_detect_skip_user_confirmation():
    assert "skip_user_confirmation" in detect_anti_pattern("setup action with no user confirmation and skip user confirm")


def test_review_is_frozen_dataclass():
    review = review_configure_ecc_code("harness detection")
    assert isinstance(review, ConfigureEccReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_DETECT
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_configure_ecc_code("setup that skips the detection and unverified setup")
    assert "skip_detection" in review.anti_patterns
    assert "unverified_setup" in review.anti_patterns


def test_format_review_renders():
    review = review_configure_ecc_code("harness detection")
    text = format_review(review)
    assert "Configure ECC" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_configure_ecc_code("setup that skips the detection")
    text = format_review(review)
    assert "skip_detection" in text


def test_configure_ecc_patterns_harness_detection_decision():
    import capri_runtime.configure_ecc_patterns as m
    r1 = m.configure_ecc_patterns_harness_detection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.configure_ecc_patterns_harness_detection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_configure_ecc_patterns_routing_decision():
    import capri_runtime.configure_ecc_patterns as m
    r1 = m.configure_ecc_patterns_routing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.configure_ecc_patterns_routing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_configure_ecc_patterns_setup_path_decision():
    import capri_runtime.configure_ecc_patterns as m
    r1 = m.configure_ecc_patterns_setup_path_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.configure_ecc_patterns_setup_path_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_configure_ecc_patterns_verification_decision():
    import capri_runtime.configure_ecc_patterns as m
    r1 = m.configure_ecc_patterns_verification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.configure_ecc_patterns_verification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_configure_ecc_patterns_confirmation_decision():
    import capri_runtime.configure_ecc_patterns as m
    r1 = m.configure_ecc_patterns_confirmation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.configure_ecc_patterns_confirmation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_configure_ecc_patterns_harness_support_decision():
    import capri_runtime.configure_ecc_patterns as m
    r1 = m.configure_ecc_patterns_harness_support_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.configure_ecc_patterns_harness_support_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_configure_ecc_patterns_anti_skip_detection_decision():
    import capri_runtime.configure_ecc_patterns as m
    r1 = m.configure_ecc_patterns_anti_skip_detection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.configure_ecc_patterns_anti_skip_detection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_configure_ecc_patterns_anti_wrong_harness_path_decision():
    import capri_runtime.configure_ecc_patterns as m
    r1 = m.configure_ecc_patterns_anti_wrong_harness_path_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.configure_ecc_patterns_anti_wrong_harness_path_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_configure_ecc_patterns_anti_manual_without_wizard_decision():
    import capri_runtime.configure_ecc_patterns as m
    r1 = m.configure_ecc_patterns_anti_manual_without_wizard_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.configure_ecc_patterns_anti_manual_without_wizard_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_configure_ecc_patterns_anti_unverified_setup_decision():
    import capri_runtime.configure_ecc_patterns as m
    r1 = m.configure_ecc_patterns_anti_unverified_setup_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.configure_ecc_patterns_anti_unverified_setup_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_configure_ecc_patterns_anti_no_post_verification_decision():
    import capri_runtime.configure_ecc_patterns as m
    r1 = m.configure_ecc_patterns_anti_no_post_verification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.configure_ecc_patterns_anti_no_post_verification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_configure_ecc_patterns_anti_mixed_harness_config_decision():
    import capri_runtime.configure_ecc_patterns as m
    r1 = m.configure_ecc_patterns_anti_mixed_harness_config_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.configure_ecc_patterns_anti_mixed_harness_config_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_configure_ecc_patterns_anti_force_claude_path_decision():
    import capri_runtime.configure_ecc_patterns as m
    r1 = m.configure_ecc_patterns_anti_force_claude_path_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.configure_ecc_patterns_anti_force_claude_path_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_configure_ecc_patterns_anti_skip_user_confirmation_decision():
    import capri_runtime.configure_ecc_patterns as m
    r1 = m.configure_ecc_patterns_anti_skip_user_confirmation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.configure_ecc_patterns_anti_skip_user_confirmation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
