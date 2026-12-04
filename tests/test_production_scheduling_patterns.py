"""Tests for capri_runtime.production_scheduling_patterns (S532)."""

import dataclasses

import pytest

from capri_runtime.production_scheduling_patterns import (
    AREA_TOC, AREA_DBR, AREA_SMED, AREA_OEE, AREA_DISRUPTION, AREA_LABOUR,
    ANTI_PATTERNS, PATTERN_AREAS, ProductionSchedulingReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_production_scheduling_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("toc constraint drum required hours", AREA_TOC),
    ("dbr buffer penetration", AREA_DBR),
    ("smed changeover campaign", AREA_SMED),
    ("oee availability performance", AREA_OEE),
    ("disruption breakdown resequenc", AREA_DISRUPTION),
    ("labour skill matrix shift", AREA_LABOUR),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_toc():
    assert classify_pattern_area("unrelated") == AREA_TOC


@pytest.mark.parametrize("area", [AREA_TOC, AREA_DBR, AREA_SMED, AREA_OEE, AREA_DISRUPTION, AREA_LABOUR])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_TOC)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("schedule the constraint, drb buffer, smed changeover, oee losses, subordination") == []


def test_detect_utilization_maximization():
    assert "utilization_maximization" in detect_anti_pattern("scheduling that maximises utilization at every work centre")


def test_detect_shortest_job_first():
    assert "shortest_job_first" in detect_anti_pattern("sequence with shortest job first, always shortest processing time")


def test_detect_ignore_bottleneck():
    assert "ignore_bottleneck" in detect_anti_pattern("constraint ignored, skip the constraint focus")


def test_detect_no_buffer():
    assert "no_buffer" in detect_anti_pattern("dbr run with no buffer and zero buffer")


def test_detect_ignore_changeover():
    assert "ignore_changeover" in detect_anti_pattern("sequence campaign that ignores changeover and no changeover cost")


def test_detect_ignore_oee():
    assert "ignore_oee" in detect_anti_pattern("capacity plan that ignores oee and no oee loss")


def test_detect_no_subordination():
    assert "no_subordination" in detect_anti_pattern("non constraint run with no subordination and subordination omitted")


def test_detect_reactive_reschedule():
    assert "reactive_reschedule" in detect_anti_pattern("reschedule reactive with constant reschedule and no lock")


def test_detect_no_disruption_plan():
    assert "no_disruption_plan" in detect_anti_pattern("breakdown handled with no disruption plan and disruption ignored")


def test_detect_ignore_labour_matrix():
    assert "ignore_labour_matrix" in detect_anti_pattern("labour plan that ignores the skill matrix and no labour constraint")


def test_review_is_frozen_dataclass():
    review = review_production_scheduling_code("schedule the constraint")
    assert isinstance(review, ProductionSchedulingReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_TOC
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_production_scheduling_code("scheduling that maximises utilization and ignores the bottleneck")
    assert "utilization_maximization" in review.anti_patterns
    assert "ignore_bottleneck" in review.anti_patterns


def test_format_review_renders():
    review = review_production_scheduling_code("schedule the constraint")
    text = format_review(review)
    assert "Production Scheduling" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_production_scheduling_code("dbr run with no buffer")
    text = format_review(review)
    assert "no_buffer" in text


def test_ps_toc_constraint_decision():
    import capri_runtime.production_scheduling_patterns as m
    assert m.ps_toc_constraint_decision(True)["scheduled"] is True
    assert m.ps_toc_constraint_decision(False)["scheduled"] is False


def test_ps_dbr_buffer_decision():
    import capri_runtime.production_scheduling_patterns as m
    assert m.ps_dbr_buffer_decision(True)["buffer_set"] is True
    assert m.ps_dbr_buffer_decision(False)["buffer_set"] is False


def test_ps_smed_changeover_decision():
    import capri_runtime.production_scheduling_patterns as m
    assert m.ps_smed_changeover_decision(True)["smed_applied"] is True
    assert m.ps_smed_changeover_decision(False)["smed_applied"] is False


def test_ps_oee_losses_decision():
    import capri_runtime.production_scheduling_patterns as m
    assert m.ps_oee_losses_decision(True)["decomposed"] is True
    assert m.ps_oee_losses_decision(False)["decomposed"] is False


def test_ps_disruption_response_decision():
    import capri_runtime.production_scheduling_patterns as m
    assert m.ps_disruption_response_decision(True)["protected"] is True
    assert m.ps_disruption_response_decision(False)["protected"] is False


def test_ps_labour_constraints_decision():
    import capri_runtime.production_scheduling_patterns as m
    assert m.ps_labour_constraints_decision(True)["respected"] is True
    assert m.ps_labour_constraints_decision(False)["respected"] is False


def test_ps_anti_utilization_max_decision():
    import capri_runtime.production_scheduling_patterns as m
    assert m.ps_anti_utilization_max_decision(True)["clean"] is True
    assert m.ps_anti_utilization_max_decision(False)["clean"] is False


def test_ps_anti_ignore_bottleneck_decision():
    import capri_runtime.production_scheduling_patterns as m
    assert m.ps_anti_ignore_bottleneck_decision(True)["clean"] is True
    assert m.ps_anti_ignore_bottleneck_decision(False)["clean"] is False


def test_ps_anti_no_buffer_decision():
    import capri_runtime.production_scheduling_patterns as m
    assert m.ps_anti_no_buffer_decision(True)["clean"] is True
    assert m.ps_anti_no_buffer_decision(False)["clean"] is False


def test_ps_anti_ignore_changeover_decision():
    import capri_runtime.production_scheduling_patterns as m
    assert m.ps_anti_ignore_changeover_decision(True)["clean"] is True
    assert m.ps_anti_ignore_changeover_decision(False)["clean"] is False


def test_ps_anti_reactive_reschedule_decision():
    import capri_runtime.production_scheduling_patterns as m
    assert m.ps_anti_reactive_reschedule_decision(True)["clean"] is True
    assert m.ps_anti_reactive_reschedule_decision(False)["clean"] is False


def test_ps_anti_ignore_labour_decision():
    import capri_runtime.production_scheduling_patterns as m
    assert m.ps_anti_ignore_labour_decision(True)["clean"] is True
    assert m.ps_anti_ignore_labour_decision(False)["clean"] is False
