"""Tests for capri_runtime.skill_stocktake_patterns (S533)."""

import dataclasses

import pytest

from capri_runtime.skill_stocktake_patterns import (
    AREA_SCAN, AREA_EVAL, AREA_VERDICT, AREA_REASON, AREA_TABLE, AREA_CONSOLIDATE,
    ANTI_PATTERNS, PATTERN_AREAS, SkillStocktakeReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_skill_stocktake_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("scan quick scan mtime", AREA_SCAN),
    ("evaluation checklist actionability", AREA_EVAL),
    ("verdict keep improve retire", AREA_VERDICT),
    ("reason quality decision enabling", AREA_REASON),
    ("summary table verdict reason", AREA_TABLE),
    ("consolidation user confirmation", AREA_CONSOLIDATE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_scan():
    assert classify_pattern_area("unrelated") == AREA_SCAN


@pytest.mark.parametrize("area", [AREA_SCAN, AREA_EVAL, AREA_VERDICT, AREA_REASON, AREA_TABLE, AREA_CONSOLIDATE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_SCAN)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("scan all skills, evaluate blind, verdict per skill, decision enabling reasons") == []


def test_detect_skip_mtime():
    assert "skip_mtime" in detect_anti_pattern("stocktake scan that skips the mtime and ignore the mtime")


def test_detect_blanket_verdict():
    assert "blanket_verdict" in detect_anti_pattern("verdict with a blanket verdict, all skills the same")


def test_detect_vague_reason():
    assert "vague_reason" in detect_anti_pattern("reason is vague and a bare reason unchanged alone")


def test_detect_no_overlap_check():
    assert "no_overlap_check" in detect_anti_pattern("checklist with no overlap check and skip the overlap")


def test_detect_stale_references():
    assert "stale_references" in detect_anti_pattern("freshness with stale references and ignore freshness")


def test_detect_no_freshness_verify():
    assert "no_freshness_verify" in detect_anti_pattern("technical with no freshness verify and skip freshness verify")


def test_detect_no_usage_frequency():
    assert "no_usage_frequency" in detect_anti_pattern("usage with no usage frequency and usage omitted")


def test_detect_origin_branching():
    assert "origin_branching" in detect_anti_pattern("ecc skill with verdict by origin and origin branch")


def test_review_is_frozen_dataclass():
    review = review_skill_stocktake_code("scan all skills")
    assert isinstance(review, SkillStocktakeReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_SCAN
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_skill_stocktake_code("scan that skips the mtime and blanket verdict")
    assert "skip_mtime" in review.anti_patterns
    assert "blanket_verdict" in review.anti_patterns


def test_format_review_renders():
    review = review_skill_stocktake_code("scan all skills")
    text = format_review(review)
    assert "Skill Stocktake" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_skill_stocktake_code("vague reason and bare reason")
    text = format_review(review)
    assert "vague_reason" in text


def test_skill_stocktake_patterns_scan_decision():
    import capri_runtime.skill_stocktake_patterns as m
    r1 = m.skill_stocktake_patterns_scan_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_stocktake_patterns_scan_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_stocktake_patterns_evaluation_decision():
    import capri_runtime.skill_stocktake_patterns as m
    r1 = m.skill_stocktake_patterns_evaluation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_stocktake_patterns_evaluation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_stocktake_patterns_verdict_decision():
    import capri_runtime.skill_stocktake_patterns as m
    r1 = m.skill_stocktake_patterns_verdict_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_stocktake_patterns_verdict_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_stocktake_patterns_reason_quality_decision():
    import capri_runtime.skill_stocktake_patterns as m
    r1 = m.skill_stocktake_patterns_reason_quality_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_stocktake_patterns_reason_quality_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_stocktake_patterns_summary_table_decision():
    import capri_runtime.skill_stocktake_patterns as m
    r1 = m.skill_stocktake_patterns_summary_table_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_stocktake_patterns_summary_table_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_stocktake_patterns_consolidation_decision():
    import capri_runtime.skill_stocktake_patterns as m
    r1 = m.skill_stocktake_patterns_consolidation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_stocktake_patterns_consolidation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_stocktake_patterns_anti_skip_mtime_decision():
    import capri_runtime.skill_stocktake_patterns as m
    r1 = m.skill_stocktake_patterns_anti_skip_mtime_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_stocktake_patterns_anti_skip_mtime_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_stocktake_patterns_anti_blanket_verdict_decision():
    import capri_runtime.skill_stocktake_patterns as m
    r1 = m.skill_stocktake_patterns_anti_blanket_verdict_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_stocktake_patterns_anti_blanket_verdict_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_stocktake_patterns_anti_vague_reason_decision():
    import capri_runtime.skill_stocktake_patterns as m
    r1 = m.skill_stocktake_patterns_anti_vague_reason_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_stocktake_patterns_anti_vague_reason_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_stocktake_patterns_anti_no_overlap_check_decision():
    import capri_runtime.skill_stocktake_patterns as m
    r1 = m.skill_stocktake_patterns_anti_no_overlap_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_stocktake_patterns_anti_no_overlap_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_stocktake_patterns_anti_stale_references_decision():
    import capri_runtime.skill_stocktake_patterns as m
    r1 = m.skill_stocktake_patterns_anti_stale_references_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_stocktake_patterns_anti_stale_references_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_stocktake_patterns_anti_no_freshness_verify_decision():
    import capri_runtime.skill_stocktake_patterns as m
    r1 = m.skill_stocktake_patterns_anti_no_freshness_verify_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_stocktake_patterns_anti_no_freshness_verify_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_stocktake_patterns_anti_no_usage_frequency_decision():
    import capri_runtime.skill_stocktake_patterns as m
    r1 = m.skill_stocktake_patterns_anti_no_usage_frequency_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_stocktake_patterns_anti_no_usage_frequency_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_stocktake_patterns_anti_origin_branching_decision():
    import capri_runtime.skill_stocktake_patterns as m
    r1 = m.skill_stocktake_patterns_anti_origin_branching_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_stocktake_patterns_anti_origin_branching_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
