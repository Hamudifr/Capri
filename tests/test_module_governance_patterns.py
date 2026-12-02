"""Tests for capri_runtime.module_governance_patterns (S491)."""

import dataclasses

import pytest

from capri_runtime.module_governance_patterns import (
    AREA_LOCAL, AREA_DELEGATE, AREA_ADR, AREA_CONTRACT, AREA_MAP, AREA_AUDIT,
    AREA_SCOPE, ANTI_PATTERNS, PATTERN_AREAS, ModuleGovernanceReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_module_governance_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 7
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("module local", AREA_LOCAL),
    ("delegate route", AREA_DELEGATE),
    ("adr handoff", AREA_ADR),
    ("contract first", AREA_CONTRACT),
    ("docs map", AREA_MAP),
    ("verify audit", AREA_AUDIT),
    ("module scope", AREA_SCOPE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_module_local():
    assert classify_pattern_area("unrelated") == AREA_LOCAL


@pytest.mark.parametrize("area", [AREA_LOCAL, AREA_DELEGATE, AREA_ADR, AREA_CONTRACT, AREA_MAP, AREA_AUDIT, AREA_SCOPE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_global_copy():
    code = "copy global rules into module agents.md\n"
    assert "global_copy" in detect_anti_pattern(code)


def test_detect_no_delegate():
    code = "record the decision in the module file\n"
    assert "no_delegate" in detect_anti_pattern(code)


def test_detect_missing_adr_handoff():
    code = "durable decision stored in module governance notes\n"
    assert "missing_adr_handoff" in detect_anti_pattern(code)


def test_detect_public_contract_edit():
    code = "change the public contract api\n"
    assert "public_contract_edit" in detect_anti_pattern(code)


def test_detect_stale_map():
    code = "the module map is stale and unchanged\n"
    assert "stale_map" in detect_anti_pattern(code)


def test_detect_checklist_in_agents():
    code = "put a task checklist into module agents.md\n"
    assert "checklist_in_agents" in detect_anti_pattern(code)


def test_detect_module_local_scope_miss():
    code = "the module scope entry is missing\n"
    assert "module_local_scope_miss" in detect_anti_pattern(code)


def test_detect_non_verify_governance():
    code = "write the module governance rule\n"
    assert "non_verify_governance" in detect_anti_pattern(code)


def test_detect_clean():
    code = "module-local constraints; delegate decisions to the ADR workflow; verify with the module audit\n"
    assert detect_anti_pattern(code) == []


def test_review_is_frozen_dataclass():
    review = review_module_governance_code("contract first")
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"
    assert review.area == AREA_CONTRACT
    assert review.anti_patterns == ()


def test_format_review_renders_fields():
    review = review_module_governance_code("module local")
    text = format_review(review)
    assert "# Module Governance Review" in text
    assert f"area: {AREA_LOCAL}" in text
    assert "idiom:" in text
