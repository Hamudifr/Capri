"""Tests for capri_runtime.ralphinho_rfc_pipeline_patterns (S517)."""

import dataclasses

import pytest

from capri_runtime.ralphinho_rfc_pipeline_patterns import (
    AREA_DECOMPOSITION, AREA_UNITS, AREA_QUALITY, AREA_MERGE_QUEUE, AREA_REBASE, AREA_RECOVERY, AREA_VERIFICATION,
    ANTI_PATTERNS, PATTERN_AREAS, RalphinhoRfcPipelineReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_ralphinho_rfc_pipeline_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 7
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("dag decomposition work units", AREA_DECOMPOSITION),
    ("unit specs acceptance tests", AREA_UNITS),
    ("quality pipeline per unit", AREA_QUALITY),
    ("merge queue", AREA_MERGE_QUEUE),
    ("rebase branches", AREA_REBASE),
    ("stall recovery", AREA_RECOVERY),
    ("final verification", AREA_VERIFICATION),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_decomposition():
    assert classify_pattern_area("unrelated") == AREA_DECOMPOSITION


@pytest.mark.parametrize("area", [AREA_DECOMPOSITION, AREA_UNITS, AREA_QUALITY, AREA_MERGE_QUEUE, AREA_REBASE, AREA_RECOVERY, AREA_VERIFICATION])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_DECOMPOSITION)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("dag units with acceptance tests, rebased, gated merges") == []


def test_detect_merged_bad_deps():
    assert "merged_bad_deps" in detect_anti_pattern("merge queue with unresolved dependency failures")


def test_detect_stale_branch():
    assert "stale_branch" in detect_anti_pattern("branch not rebased, stale base")


def test_detect_skipped_integration():
    assert "skipped_integration" in detect_anti_pattern("skip integration test after merge")


def test_detect_no_acceptance():
    assert "no_acceptance" in detect_anti_pattern("unit without acceptance tests")


def test_detect_no_rollback():
    assert "no_rollback" in detect_anti_pattern("unit spec with no rollback plan")


def test_detect_stall_ignored():
    assert "stall_ignored" in detect_anti_pattern("stalled unit never recovered")


def test_detect_no_final_verify():
    assert "no_final_verify" in detect_anti_pattern("skip final system verification")


def test_review_is_frozen_dataclass():
    review = review_ralphinho_rfc_pipeline_code("dag decomposition")
    assert isinstance(review, RalphinhoRfcPipelineReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_DECOMPOSITION
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_ralphinho_rfc_pipeline_code("merge with unresolved deps and no rollback")
    assert "merged_bad_deps" in review.anti_patterns
    assert "no_rollback" in review.anti_patterns


def test_format_review_renders():
    review = review_ralphinho_rfc_pipeline_code("dag decomposition")
    text = format_review(review)
    assert "Ralphinho RFC Pipeline" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_ralphinho_rfc_pipeline_code("stalled unit never recovered")
    text = format_review(review)
    assert "stall_ignored" in text


def test_ralphinho_rfc_pipeline_patterns_dag_decomposition_decision():
    import capri_runtime.ralphinho_rfc_pipeline_patterns as m
    r1 = m.ralphinho_rfc_pipeline_patterns_dag_decomposition_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ralphinho_rfc_pipeline_patterns_dag_decomposition_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ralphinho_rfc_pipeline_patterns_unit_specs_decision():
    import capri_runtime.ralphinho_rfc_pipeline_patterns as m
    r1 = m.ralphinho_rfc_pipeline_patterns_unit_specs_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ralphinho_rfc_pipeline_patterns_unit_specs_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ralphinho_rfc_pipeline_patterns_quality_pipeline_decision():
    import capri_runtime.ralphinho_rfc_pipeline_patterns as m
    r1 = m.ralphinho_rfc_pipeline_patterns_quality_pipeline_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ralphinho_rfc_pipeline_patterns_quality_pipeline_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ralphinho_rfc_pipeline_patterns_merge_queue_decision():
    import capri_runtime.ralphinho_rfc_pipeline_patterns as m
    r1 = m.ralphinho_rfc_pipeline_patterns_merge_queue_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ralphinho_rfc_pipeline_patterns_merge_queue_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ralphinho_rfc_pipeline_patterns_rebase_branches_decision():
    import capri_runtime.ralphinho_rfc_pipeline_patterns as m
    r1 = m.ralphinho_rfc_pipeline_patterns_rebase_branches_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ralphinho_rfc_pipeline_patterns_rebase_branches_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ralphinho_rfc_pipeline_patterns_stall_recovery_decision():
    import capri_runtime.ralphinho_rfc_pipeline_patterns as m
    r1 = m.ralphinho_rfc_pipeline_patterns_stall_recovery_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ralphinho_rfc_pipeline_patterns_stall_recovery_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ralphinho_rfc_pipeline_patterns_final_verification_decision():
    import capri_runtime.ralphinho_rfc_pipeline_patterns as m
    r1 = m.ralphinho_rfc_pipeline_patterns_final_verification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ralphinho_rfc_pipeline_patterns_final_verification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ralphinho_rfc_pipeline_patterns_anti_merged_bad_deps_decision():
    import capri_runtime.ralphinho_rfc_pipeline_patterns as m
    r1 = m.ralphinho_rfc_pipeline_patterns_anti_merged_bad_deps_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ralphinho_rfc_pipeline_patterns_anti_merged_bad_deps_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ralphinho_rfc_pipeline_patterns_anti_stale_branch_decision():
    import capri_runtime.ralphinho_rfc_pipeline_patterns as m
    r1 = m.ralphinho_rfc_pipeline_patterns_anti_stale_branch_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ralphinho_rfc_pipeline_patterns_anti_stale_branch_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ralphinho_rfc_pipeline_patterns_anti_skipped_integration_decision():
    import capri_runtime.ralphinho_rfc_pipeline_patterns as m
    r1 = m.ralphinho_rfc_pipeline_patterns_anti_skipped_integration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ralphinho_rfc_pipeline_patterns_anti_skipped_integration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ralphinho_rfc_pipeline_patterns_anti_no_acceptance_decision():
    import capri_runtime.ralphinho_rfc_pipeline_patterns as m
    r1 = m.ralphinho_rfc_pipeline_patterns_anti_no_acceptance_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ralphinho_rfc_pipeline_patterns_anti_no_acceptance_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ralphinho_rfc_pipeline_patterns_anti_no_rollback_decision():
    import capri_runtime.ralphinho_rfc_pipeline_patterns as m
    r1 = m.ralphinho_rfc_pipeline_patterns_anti_no_rollback_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ralphinho_rfc_pipeline_patterns_anti_no_rollback_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ralphinho_rfc_pipeline_patterns_anti_stall_ignored_decision():
    import capri_runtime.ralphinho_rfc_pipeline_patterns as m
    r1 = m.ralphinho_rfc_pipeline_patterns_anti_stall_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ralphinho_rfc_pipeline_patterns_anti_stall_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ralphinho_rfc_pipeline_patterns_anti_no_final_verify_decision():
    import capri_runtime.ralphinho_rfc_pipeline_patterns as m
    r1 = m.ralphinho_rfc_pipeline_patterns_anti_no_final_verify_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ralphinho_rfc_pipeline_patterns_anti_no_final_verify_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
