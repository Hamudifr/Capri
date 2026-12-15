"""Tests for capri_runtime.hermes_imports_patterns (S603)."""

import dataclasses

import pytest

from capri_runtime.hermes_imports_patterns import (
    ANTI_PATTERNS,
    PATTERN_AREAS,
    HermesImportsReview,
    classify_pattern_area,
    detect_anti_pattern,
    format_review,
    review_hermes_imports_code,
    select_idiom,
    AREA_IDENTIFICATION,
    AREA_SANITIZATION,
    AREA_PATHS,
    AREA_ROLE_LABELS,
    AREA_CONTRACT,
    AREA_RISK
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("workflow identification in hermes", AREA_IDENTIFICATION),
        ("sanitization scan of the export", AREA_SANITIZATION),
        ("path conversion for the files", AREA_PATHS),
        ("role labeling for operators", AREA_ROLE_LABELS),
        ("output contract for the skill", AREA_CONTRACT),
        ("risk assessment of the imported files", AREA_RISK),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_first_area():
    assert classify_pattern_area("unrelated") == AREA_IDENTIFICATION


@pytest.mark.parametrize("area", [AREA_IDENTIFICATION, AREA_SANITIZATION, AREA_PATHS, AREA_ROLE_LABELS, AREA_CONTRACT, AREA_RISK])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_IDENTIFICATION)


@pytest.mark.parametrize("anti,code", [
    ("raw_export_shipped", "ship raw export unsanitized to the workflow"),
        ("local_paths_kept", "local paths kept and the local path remains"),
        ("credentials_shipped", "token shipped and the api key committed in the skill"),
        ("private_names_kept", "client name shipped and live account name kept"),
        ("no_pr_scan", "commit without scan so the scan skipped"),
        ("private_state_required", "workflow requires private state shipped to the skill"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "raw_export_shipped": "clean and sanitize the export before shipping",
                "local_paths_kept": "convert local paths and rewrite them first",
                "credentials_shipped": "remove credentials and scrub secrets from the export",
                "private_names_kept": "redact private names and anonymize team names",
                "no_pr_scan": "scan the pr and merge after review",
                "private_state_required": "sanitize private state and remove workflow state",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_hermes_imports_code("workflow identification in hermes")
    assert isinstance(review, HermesImportsReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_IDENTIFICATION


def test_format_review_contains_area_and_anti_patterns():
    review = review_hermes_imports_code("ship raw export unsanitized to the workflow")
    out = format_review(review)
    assert "Hermes Imports Review" in out
    assert review.area in out
    for anti in review.anti_patterns:
        assert anti in out


def test_hermes_imports_patterns_workflow_identification_decision():
    import capri_runtime.hermes_imports_patterns as m
    r1 = m.hermes_imports_patterns_workflow_identification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hermes_imports_patterns_workflow_identification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hermes_imports_patterns_sanitization_scan_decision():
    import capri_runtime.hermes_imports_patterns as m
    r1 = m.hermes_imports_patterns_sanitization_scan_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hermes_imports_patterns_sanitization_scan_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hermes_imports_patterns_path_conversion_decision():
    import capri_runtime.hermes_imports_patterns as m
    r1 = m.hermes_imports_patterns_path_conversion_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hermes_imports_patterns_path_conversion_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hermes_imports_patterns_role_labeling_decision():
    import capri_runtime.hermes_imports_patterns as m
    r1 = m.hermes_imports_patterns_role_labeling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hermes_imports_patterns_role_labeling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hermes_imports_patterns_output_contract_decision():
    import capri_runtime.hermes_imports_patterns as m
    r1 = m.hermes_imports_patterns_output_contract_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hermes_imports_patterns_output_contract_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hermes_imports_patterns_risk_assessment_decision():
    import capri_runtime.hermes_imports_patterns as m
    r1 = m.hermes_imports_patterns_risk_assessment_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hermes_imports_patterns_risk_assessment_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hermes_imports_patterns_anti_raw_export_shipped_decision():
    import capri_runtime.hermes_imports_patterns as m
    r1 = m.hermes_imports_patterns_anti_raw_export_shipped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hermes_imports_patterns_anti_raw_export_shipped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hermes_imports_patterns_anti_local_paths_kept_decision():
    import capri_runtime.hermes_imports_patterns as m
    r1 = m.hermes_imports_patterns_anti_local_paths_kept_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hermes_imports_patterns_anti_local_paths_kept_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hermes_imports_patterns_anti_credentials_shipped_decision():
    import capri_runtime.hermes_imports_patterns as m
    r1 = m.hermes_imports_patterns_anti_credentials_shipped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hermes_imports_patterns_anti_credentials_shipped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hermes_imports_patterns_anti_private_names_kept_decision():
    import capri_runtime.hermes_imports_patterns as m
    r1 = m.hermes_imports_patterns_anti_private_names_kept_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hermes_imports_patterns_anti_private_names_kept_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hermes_imports_patterns_anti_no_pr_scan_decision():
    import capri_runtime.hermes_imports_patterns as m
    r1 = m.hermes_imports_patterns_anti_no_pr_scan_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hermes_imports_patterns_anti_no_pr_scan_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hermes_imports_patterns_anti_private_state_required_decision():
    import capri_runtime.hermes_imports_patterns as m
    r1 = m.hermes_imports_patterns_anti_private_state_required_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hermes_imports_patterns_anti_private_state_required_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
