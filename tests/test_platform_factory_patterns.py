"""Tests for capri_runtime.platform_factory_patterns (S539)."""

import dataclasses

import pytest

from capri_runtime.platform_factory_patterns import (
    AREA_WORKFLOW, AREA_FREEZE, AREA_VERIFY, AREA_SECURITY, AREA_HOOKS, AREA_AUTH,
    ANTI_PATTERNS, PATTERN_AREAS, PlatformFactoryReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_platform_factory_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("workflow detect plan build run", AREA_WORKFLOW),
    ("freeze gate freeze lock", AREA_FREEZE),
    ("verify gate pf verify", AREA_VERIFY),
    ("security build inputs evidence", AREA_SECURITY),
    ("hooks callback hook config", AREA_HOOKS),
    ("authorization publish deploy", AREA_AUTH),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_workflow():
    assert classify_pattern_area("unrelated") == AREA_WORKFLOW


@pytest.mark.parametrize("area", [AREA_WORKFLOW, AREA_FREEZE, AREA_VERIFY, AREA_SECURITY, AREA_HOOKS, AREA_AUTH])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_WORKFLOW)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("workflow in order, freeze before build, pf verify gate, no secrets in inputs") == []


def test_detect_build_before_freeze():
    assert "build_before_freeze" in detect_anti_pattern("build after the manifest change and build without freeze")


def test_detect_skip_verify():
    assert "skip_verify" in detect_anti_pattern("build and verify with skip the verify and no verify gate")


def test_detect_unreviewed_plugins():
    assert "unreviewed_plugins" in detect_anti_pattern("plugin detection with an unreviewed plugin and no plugin review")


def test_detect_ambiguity_bypass():
    assert "ambiguity_bypass" in detect_anti_pattern("accept ambiguous without confirming, bypass detect exit code 2")


def test_detect_secrets_in_inputs():
    assert "secrets_in_inputs" in detect_anti_pattern("secret handling with secret in input and add secret to inputs")


def test_detect_unreviewed_hook_config():
    assert "unreviewed_hook_config" in detect_anti_pattern("hook callback with an unreviewed hook and hook config unreviewed")


def test_detect_hand_edited_lock():
    assert "hand_edited_lock" in detect_anti_pattern("freeze lock edited manually, hand edit the lock")


def test_detect_unauthorized_launch():
    assert "unauthorized_launch" in detect_anti_pattern("publish and deploy launch without authorization and no authorization check")


def test_detect_no_dry_run():
    assert "no_dry_run" in detect_anti_pattern("mutation with no dry run and skip the dry run")


def test_review_is_frozen_dataclass():
    review = review_platform_factory_code("workflow in order")
    assert isinstance(review, PlatformFactoryReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_WORKFLOW
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_platform_factory_code("build without freeze after the manifest change and skip the verify")
    assert "build_before_freeze" in review.anti_patterns
    assert "skip_verify" in review.anti_patterns


def test_format_review_renders():
    review = review_platform_factory_code("workflow in order")
    text = format_review(review)
    assert "Platform Factory" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_platform_factory_code("secret in input and hand edit the lock")
    text = format_review(review)
    assert "secrets_in_inputs" in text


def test_platform_factory_patterns_workflow_decision():
    import capri_runtime.platform_factory_patterns as m
    r1 = m.platform_factory_patterns_workflow_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.platform_factory_patterns_workflow_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_platform_factory_patterns_freeze_gate_decision():
    import capri_runtime.platform_factory_patterns as m
    r1 = m.platform_factory_patterns_freeze_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.platform_factory_patterns_freeze_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_platform_factory_patterns_verify_gate_decision():
    import capri_runtime.platform_factory_patterns as m
    r1 = m.platform_factory_patterns_verify_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.platform_factory_patterns_verify_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_platform_factory_patterns_security_decision():
    import capri_runtime.platform_factory_patterns as m
    r1 = m.platform_factory_patterns_security_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.platform_factory_patterns_security_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_platform_factory_patterns_hooks_decision():
    import capri_runtime.platform_factory_patterns as m
    r1 = m.platform_factory_patterns_hooks_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.platform_factory_patterns_hooks_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_platform_factory_patterns_authorization_decision():
    import capri_runtime.platform_factory_patterns as m
    r1 = m.platform_factory_patterns_authorization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.platform_factory_patterns_authorization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_platform_factory_patterns_anti_build_before_freeze_decision():
    import capri_runtime.platform_factory_patterns as m
    r1 = m.platform_factory_patterns_anti_build_before_freeze_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.platform_factory_patterns_anti_build_before_freeze_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_platform_factory_patterns_anti_skip_verify_decision():
    import capri_runtime.platform_factory_patterns as m
    r1 = m.platform_factory_patterns_anti_skip_verify_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.platform_factory_patterns_anti_skip_verify_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_platform_factory_patterns_anti_unreviewed_plugins_decision():
    import capri_runtime.platform_factory_patterns as m
    r1 = m.platform_factory_patterns_anti_unreviewed_plugins_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.platform_factory_patterns_anti_unreviewed_plugins_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_platform_factory_patterns_anti_ambiguity_bypass_decision():
    import capri_runtime.platform_factory_patterns as m
    r1 = m.platform_factory_patterns_anti_ambiguity_bypass_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.platform_factory_patterns_anti_ambiguity_bypass_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_platform_factory_patterns_anti_secrets_in_inputs_decision():
    import capri_runtime.platform_factory_patterns as m
    r1 = m.platform_factory_patterns_anti_secrets_in_inputs_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.platform_factory_patterns_anti_secrets_in_inputs_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_platform_factory_patterns_anti_unreviewed_hook_config_decision():
    import capri_runtime.platform_factory_patterns as m
    r1 = m.platform_factory_patterns_anti_unreviewed_hook_config_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.platform_factory_patterns_anti_unreviewed_hook_config_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_platform_factory_patterns_anti_hand_edited_lock_decision():
    import capri_runtime.platform_factory_patterns as m
    r1 = m.platform_factory_patterns_anti_hand_edited_lock_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.platform_factory_patterns_anti_hand_edited_lock_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_platform_factory_patterns_anti_unauthorized_launch_decision():
    import capri_runtime.platform_factory_patterns as m
    r1 = m.platform_factory_patterns_anti_unauthorized_launch_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.platform_factory_patterns_anti_unauthorized_launch_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_platform_factory_patterns_anti_no_dry_run_decision():
    import capri_runtime.platform_factory_patterns as m
    r1 = m.platform_factory_patterns_anti_no_dry_run_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.platform_factory_patterns_anti_no_dry_run_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
