"""Tests for capri_runtime.bun_runtime_patterns (S570)."""

import dataclasses

import pytest

from capri_runtime.bun_runtime_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_BUNDLE, AREA_PACKAGE, AREA_RUNTIME,
    AREA_SELECT, AREA_TEST, AREA_VERCEL,
    BunRuntimeReview, classify_pattern_area, detect_anti_pattern, format_review,
    review_bun_runtime_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("choose bun vs node", AREA_SELECT),
    ("bun run script runtime", AREA_RUNTIME),
    ("package management bun install", AREA_PACKAGE),
    ("bundling transpile build", AREA_BUNDLE),
    ("bun test jest runner", AREA_TEST),
    ("vercel deploy bunVersion", AREA_VERCEL),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_select():
    assert classify_pattern_area("unrelated") == AREA_SELECT


@pytest.mark.parametrize("area", [AREA_BUNDLE, AREA_PACKAGE, AREA_RUNTIME, AREA_SELECT, AREA_TEST, AREA_VERCEL])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_SELECT)


@pytest.mark.parametrize("anti,code", [
    ("no_version_check", "bun runtime with no version check"),
    ("npm_scripts_instead", "npm run scripts in bun project"),
    ("lockfile_not_committed", "lockfile not committed"),
    ("node_command_kept", "node command kept in bun project"),
    ("native_addon_assumed", "native addon assumed compatible"),
    ("audit_fix_blind", "bun audit fix blind"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "no_version_check": "bun --version checked first",
        "npm_scripts_instead": "bun run used for scripts",
        "lockfile_not_committed": "bun.lock committed for reproducible",
        "node_command_kept": "bun command used instead of node",
        "native_addon_assumed": "addon verified before depending",
        "audit_fix_blind": "bun audit fix reviewed",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_bun_runtime_code("choose bun vs node")
    assert isinstance(review, BunRuntimeReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_VERCEL


def test_review_clean_code_no_anti_patterns():
    review = review_bun_runtime_code("bun --version checked first")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_bun_runtime_code("lockfile not committed")
    text = format_review(review)
    assert "Bun Runtime Review" in text
    assert review.area in text
    assert "lockfile_not_committed" in text


def test_bun_runtime_patterns_runtime_selection_decision():
    import capri_runtime.bun_runtime_patterns as m
    r1 = m.bun_runtime_patterns_runtime_selection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.bun_runtime_patterns_runtime_selection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_bun_runtime_patterns_runtime_usage_decision():
    import capri_runtime.bun_runtime_patterns as m
    r1 = m.bun_runtime_patterns_runtime_usage_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.bun_runtime_patterns_runtime_usage_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_bun_runtime_patterns_package_management_decision():
    import capri_runtime.bun_runtime_patterns as m
    r1 = m.bun_runtime_patterns_package_management_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.bun_runtime_patterns_package_management_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_bun_runtime_patterns_bundling_decision():
    import capri_runtime.bun_runtime_patterns as m
    r1 = m.bun_runtime_patterns_bundling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.bun_runtime_patterns_bundling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_bun_runtime_patterns_testing_decision():
    import capri_runtime.bun_runtime_patterns as m
    r1 = m.bun_runtime_patterns_testing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.bun_runtime_patterns_testing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_bun_runtime_patterns_vercel_deploy_decision():
    import capri_runtime.bun_runtime_patterns as m
    r1 = m.bun_runtime_patterns_vercel_deploy_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.bun_runtime_patterns_vercel_deploy_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_bun_runtime_patterns_anti_no_version_check_decision():
    import capri_runtime.bun_runtime_patterns as m
    r1 = m.bun_runtime_patterns_anti_no_version_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.bun_runtime_patterns_anti_no_version_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_bun_runtime_patterns_anti_npm_scripts_instead_decision():
    import capri_runtime.bun_runtime_patterns as m
    r1 = m.bun_runtime_patterns_anti_npm_scripts_instead_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.bun_runtime_patterns_anti_npm_scripts_instead_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_bun_runtime_patterns_anti_lockfile_not_committed_decision():
    import capri_runtime.bun_runtime_patterns as m
    r1 = m.bun_runtime_patterns_anti_lockfile_not_committed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.bun_runtime_patterns_anti_lockfile_not_committed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_bun_runtime_patterns_anti_node_command_kept_decision():
    import capri_runtime.bun_runtime_patterns as m
    r1 = m.bun_runtime_patterns_anti_node_command_kept_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.bun_runtime_patterns_anti_node_command_kept_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_bun_runtime_patterns_anti_native_addon_assumed_decision():
    import capri_runtime.bun_runtime_patterns as m
    r1 = m.bun_runtime_patterns_anti_native_addon_assumed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.bun_runtime_patterns_anti_native_addon_assumed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_bun_runtime_patterns_anti_audit_fix_blind_decision():
    import capri_runtime.bun_runtime_patterns as m
    r1 = m.bun_runtime_patterns_anti_audit_fix_blind_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.bun_runtime_patterns_anti_audit_fix_blind_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
