"""Tests for capri_runtime.living_docs_governance_patterns (S488)."""

import dataclasses

import pytest

from capri_runtime.living_docs_governance_patterns import (
    AREA_INVENTORY, AREA_CONSTITUTION, AREA_MAP, AREA_STATUS, AREA_HISTORY,
    AREA_WIRE, ANTI_PATTERNS, PATTERN_AREAS, LivingDocsGovernanceReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_living_docs_governance_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("inventory", AREA_INVENTORY),
    ("constitution", AREA_CONSTITUTION),
    ("map", AREA_MAP),
    ("status", AREA_STATUS),
    ("history", AREA_HISTORY),
    ("harness wiring", AREA_WIRE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_inventory():
    assert classify_pattern_area("unrelated") == AREA_INVENTORY


@pytest.mark.parametrize("area", [AREA_INVENTORY, AREA_CONSTITUTION, AREA_MAP, AREA_STATUS, AREA_HISTORY, AREA_WIRE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_no_inventory():
    code = "create the governance docs now before anything else\n"
    assert "no_inventory" in detect_anti_pattern(code)


def test_detect_role_duplication():
    code = "the map and status keep two copies of the same fact\n"
    assert "role_duplication" in detect_anti_pattern(code)


def test_detect_no_harness_wiring():
    code = "roles defined but the harness is not connected\n"
    assert "no_harness_wiring" in detect_anti_pattern(code)


def test_detect_doc_as_truth():
    code = "the documentation is the truth agents must execute\n"
    assert "doc_as_truth" in detect_anti_pattern(code)


def test_detect_wrong_role_update():
    code = "update the history role for a status-only change\n"
    assert "wrong_role_update" in detect_anti_pattern(code)


def test_detect_secret_in_docs():
    code = "put the secret and api key into the governance doc\n"
    assert "secret_in_docs" in detect_anti_pattern(code)


def test_detect_parallel_system():
    code = "build a new parallel documentation system\n"
    assert "parallel_system" in detect_anti_pattern(code)


def test_detect_clean():
    code = "inventory existing surfaces; one canonical owner per fact; wire the harness\n"
    assert detect_anti_pattern(code) == []


def test_review_is_frozen_dataclass():
    review = review_living_docs_governance_code("map")
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"
    assert review.area == AREA_MAP
    assert review.anti_patterns == ()


def test_format_review_renders_fields():
    review = review_living_docs_governance_code("constitution")
    text = format_review(review)
    assert "# Living Docs Governance Review" in text
    assert f"area: {AREA_CONSTITUTION}" in text
    assert "idiom:" in text


def test_living_docs_governance_patterns_inventory_decision():
    import capri_runtime.living_docs_governance_patterns as m
    r1 = m.living_docs_governance_patterns_inventory_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.living_docs_governance_patterns_inventory_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_living_docs_governance_patterns_constitution_decision():
    import capri_runtime.living_docs_governance_patterns as m
    r1 = m.living_docs_governance_patterns_constitution_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.living_docs_governance_patterns_constitution_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_living_docs_governance_patterns_map_decision():
    import capri_runtime.living_docs_governance_patterns as m
    r1 = m.living_docs_governance_patterns_map_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.living_docs_governance_patterns_map_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_living_docs_governance_patterns_status_decision():
    import capri_runtime.living_docs_governance_patterns as m
    r1 = m.living_docs_governance_patterns_status_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.living_docs_governance_patterns_status_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_living_docs_governance_patterns_history_decision():
    import capri_runtime.living_docs_governance_patterns as m
    r1 = m.living_docs_governance_patterns_history_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.living_docs_governance_patterns_history_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_living_docs_governance_patterns_harness_wiring_decision():
    import capri_runtime.living_docs_governance_patterns as m
    r1 = m.living_docs_governance_patterns_harness_wiring_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.living_docs_governance_patterns_harness_wiring_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_living_docs_governance_patterns_anti_no_inventory_decision():
    import capri_runtime.living_docs_governance_patterns as m
    r1 = m.living_docs_governance_patterns_anti_no_inventory_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.living_docs_governance_patterns_anti_no_inventory_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_living_docs_governance_patterns_anti_role_duplication_decision():
    import capri_runtime.living_docs_governance_patterns as m
    r1 = m.living_docs_governance_patterns_anti_role_duplication_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.living_docs_governance_patterns_anti_role_duplication_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_living_docs_governance_patterns_anti_no_harness_wiring_decision():
    import capri_runtime.living_docs_governance_patterns as m
    r1 = m.living_docs_governance_patterns_anti_no_harness_wiring_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.living_docs_governance_patterns_anti_no_harness_wiring_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_living_docs_governance_patterns_anti_doc_as_truth_decision():
    import capri_runtime.living_docs_governance_patterns as m
    r1 = m.living_docs_governance_patterns_anti_doc_as_truth_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.living_docs_governance_patterns_anti_doc_as_truth_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_living_docs_governance_patterns_anti_wrong_role_update_decision():
    import capri_runtime.living_docs_governance_patterns as m
    r1 = m.living_docs_governance_patterns_anti_wrong_role_update_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.living_docs_governance_patterns_anti_wrong_role_update_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_living_docs_governance_patterns_anti_secret_in_docs_decision():
    import capri_runtime.living_docs_governance_patterns as m
    r1 = m.living_docs_governance_patterns_anti_secret_in_docs_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.living_docs_governance_patterns_anti_secret_in_docs_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_living_docs_governance_patterns_anti_parallel_system_decision():
    import capri_runtime.living_docs_governance_patterns as m
    r1 = m.living_docs_governance_patterns_anti_parallel_system_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.living_docs_governance_patterns_anti_parallel_system_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
