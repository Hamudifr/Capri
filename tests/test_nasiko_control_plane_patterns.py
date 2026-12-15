"""Tests for capri_runtime.nasiko_control_plane_patterns (S624)."""

import dataclasses

import pytest

from capri_runtime.nasiko_control_plane_patterns import (
    AREA_STATUS, AREA_INSTALL, AREA_PREVIEW, AREA_VALIDATION, AREA_UNINSTALL, AREA_TELEMETRY,
    ANTI_PATTERNS, PATTERN_AREAS, NasikoControlPlaneReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_nasiko_control_plane_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ('status and read-only inspection', AREA_STATUS),
    ('install and consent yes', AREA_INSTALL),
    ('preview and dry-run', AREA_PREVIEW),
    ('validate digest and registry destination', AREA_VALIDATION),
    ('removal and ownership transfer', AREA_UNINSTALL),
    ('telemetry sharing and opt-in', AREA_TELEMETRY),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_area_status():
    assert classify_pattern_area("unrelated") == AREA_STATUS


@pytest.mark.parametrize("area", [AREA_STATUS, AREA_INSTALL, AREA_PREVIEW, AREA_VALIDATION, AREA_UNINSTALL, AREA_TELEMETRY])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_STATUS)


@pytest.mark.parametrize("anti,code", [
    ('install_without_consent', 'install without consent or yes'),
    ('unpinned_version', 'version not pinned, install latest'),
    ('secret_in_args', 'secret in arguments, credential in logs'),
    ('fallback_to_latest', 'fallback to latest unqualified version'),
    ('partial_install_as_success', 'partial install treated as success'),
    ('telemetry_opt_out', 'sharing enabled without disclosure of telemetry'),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        'install_without_consent': 'install with explicit consent obtained',
        'unpinned_version': 'pinned version and qualified version',
        'secret_in_args': 'secrets never in args, credentials protected',
        'fallback_to_latest': 'stop without executing, no fallback used',
        'partial_install_as_success': 'partial install detected and flagged',
        'telemetry_opt_out': 'telemetry opt in with separate disclosure',
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_nasiko_control_plane_code('status and read-only inspection')
    assert isinstance(review, NasikoControlPlaneReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_STATUS


def test_review_clean_code_no_anti_patterns():
    review = review_nasiko_control_plane_code('install with explicit consent and pinned qualified version')
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_nasiko_control_plane_code('install without consent or yes')
    text = format_review(review)
    assert 'Nasiko Control Plane Review' in text
    assert review.area in text
    assert 'install_without_consent' in text


def test_nasiko_control_plane_patterns_status_check_decision():
    import capri_runtime.nasiko_control_plane_patterns as m
    r1 = m.nasiko_control_plane_patterns_status_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nasiko_control_plane_patterns_status_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nasiko_control_plane_patterns_consent_install_decision():
    import capri_runtime.nasiko_control_plane_patterns as m
    r1 = m.nasiko_control_plane_patterns_consent_install_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nasiko_control_plane_patterns_consent_install_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nasiko_control_plane_patterns_dry_run_preview_decision():
    import capri_runtime.nasiko_control_plane_patterns as m
    r1 = m.nasiko_control_plane_patterns_dry_run_preview_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nasiko_control_plane_patterns_dry_run_preview_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nasiko_control_plane_patterns_validated_artifact_decision():
    import capri_runtime.nasiko_control_plane_patterns as m
    r1 = m.nasiko_control_plane_patterns_validated_artifact_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nasiko_control_plane_patterns_validated_artifact_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nasiko_control_plane_patterns_ownership_uninstall_decision():
    import capri_runtime.nasiko_control_plane_patterns as m
    r1 = m.nasiko_control_plane_patterns_ownership_uninstall_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nasiko_control_plane_patterns_ownership_uninstall_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nasiko_control_plane_patterns_telemetry_boundaries_decision():
    import capri_runtime.nasiko_control_plane_patterns as m
    r1 = m.nasiko_control_plane_patterns_telemetry_boundaries_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nasiko_control_plane_patterns_telemetry_boundaries_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nasiko_control_plane_patterns_anti_install_without_consent_decision():
    import capri_runtime.nasiko_control_plane_patterns as m
    r1 = m.nasiko_control_plane_patterns_anti_install_without_consent_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nasiko_control_plane_patterns_anti_install_without_consent_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nasiko_control_plane_patterns_anti_unpinned_version_decision():
    import capri_runtime.nasiko_control_plane_patterns as m
    r1 = m.nasiko_control_plane_patterns_anti_unpinned_version_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nasiko_control_plane_patterns_anti_unpinned_version_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nasiko_control_plane_patterns_anti_secret_in_args_decision():
    import capri_runtime.nasiko_control_plane_patterns as m
    r1 = m.nasiko_control_plane_patterns_anti_secret_in_args_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nasiko_control_plane_patterns_anti_secret_in_args_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nasiko_control_plane_patterns_anti_fallback_to_latest_decision():
    import capri_runtime.nasiko_control_plane_patterns as m
    r1 = m.nasiko_control_plane_patterns_anti_fallback_to_latest_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nasiko_control_plane_patterns_anti_fallback_to_latest_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nasiko_control_plane_patterns_anti_partial_install_as_success_decision():
    import capri_runtime.nasiko_control_plane_patterns as m
    r1 = m.nasiko_control_plane_patterns_anti_partial_install_as_success_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nasiko_control_plane_patterns_anti_partial_install_as_success_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nasiko_control_plane_patterns_anti_telemetry_opt_out_decision():
    import capri_runtime.nasiko_control_plane_patterns as m
    r1 = m.nasiko_control_plane_patterns_anti_telemetry_opt_out_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nasiko_control_plane_patterns_anti_telemetry_opt_out_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
