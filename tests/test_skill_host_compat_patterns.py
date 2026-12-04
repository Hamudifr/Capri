"""Tests for capri_runtime.skill_host_compat_patterns (S535)."""

import dataclasses

import pytest

from capri_runtime.skill_host_compat_patterns import (
    AREA_FM, AREA_FIELDS, AREA_TYPES, AREA_RULES, AREA_VALIDATE, AREA_MATRIX,
    ANTI_PATTERNS, PATTERN_AREAS, SkillHostCompatReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_skill_host_compat_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("frontmatter yaml valid", AREA_FM),
    ("field semantics name description", AREA_FIELDS),
    ("field types string", AREA_TYPES),
    ("host rules host specific", AREA_RULES),
    ("validation gate lint", AREA_VALIDATE),
    ("host matrix compatibility", AREA_MATRIX),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_fm():
    assert classify_pattern_area("unrelated") == AREA_FM


@pytest.mark.parametrize("area", [AREA_FM, AREA_FIELDS, AREA_TYPES, AREA_RULES, AREA_VALIDATE, AREA_MATRIX])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_FM)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("frontmatter valid, name and description present, host rules checked, lint gate") == []


def test_detect_no_fm_check():
    assert "no_fm_check" in detect_anti_pattern("skill deployed with no frontmatter check and skip the frontmatter")


def test_detect_missing_name():
    assert "missing_name" in detect_anti_pattern("frontmatter with a missing name and no name field")


def test_detect_missing_description():
    assert "missing_description" in detect_anti_pattern("frontmatter with a missing description and no description field")


def test_detect_bad_field_types():
    assert "bad_field_types" in detect_anti_pattern("field with a bad field type and wrong field type")


def test_detect_unsupported_fields():
    assert "unsupported_fields" in detect_anti_pattern("frontmatter with an unsupported field and host unsupported field")


def test_detect_no_host_rules():
    assert "no_host_rules" in detect_anti_pattern("host config with no host rule and skip the host rule")


def test_detect_copy_without_validation():
    assert "copy_without_validation" in detect_anti_pattern("copy and deploy without validation, copy unvalidated")


def test_detect_stale_host_matrix():
    assert "stale_host_matrix" in detect_anti_pattern("compatibility with a stale host matrix and host matrix outdated")


def test_review_is_frozen_dataclass():
    review = review_skill_host_compat_code("frontmatter valid")
    assert isinstance(review, SkillHostCompatReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_FM
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_skill_host_compat_code("deployed with no frontmatter check and missing name")
    assert "no_fm_check" in review.anti_patterns
    assert "missing_name" in review.anti_patterns


def test_format_review_renders():
    review = review_skill_host_compat_code("frontmatter valid")
    text = format_review(review)
    assert "Skill Host Compat" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_skill_host_compat_code("copy and deploy without validation")
    text = format_review(review)
    assert "copy_without_validation" in text


def test_skill_host_compat_patterns_frontmatter_decision():
    import capri_runtime.skill_host_compat_patterns as m
    r1 = m.skill_host_compat_patterns_frontmatter_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_host_compat_patterns_frontmatter_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_host_compat_patterns_field_semantics_decision():
    import capri_runtime.skill_host_compat_patterns as m
    r1 = m.skill_host_compat_patterns_field_semantics_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_host_compat_patterns_field_semantics_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_host_compat_patterns_field_types_decision():
    import capri_runtime.skill_host_compat_patterns as m
    r1 = m.skill_host_compat_patterns_field_types_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_host_compat_patterns_field_types_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_host_compat_patterns_host_rules_decision():
    import capri_runtime.skill_host_compat_patterns as m
    r1 = m.skill_host_compat_patterns_host_rules_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_host_compat_patterns_host_rules_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_host_compat_patterns_validation_gate_decision():
    import capri_runtime.skill_host_compat_patterns as m
    r1 = m.skill_host_compat_patterns_validation_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_host_compat_patterns_validation_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_host_compat_patterns_host_matrix_decision():
    import capri_runtime.skill_host_compat_patterns as m
    r1 = m.skill_host_compat_patterns_host_matrix_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_host_compat_patterns_host_matrix_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_host_compat_patterns_anti_no_fm_check_decision():
    import capri_runtime.skill_host_compat_patterns as m
    r1 = m.skill_host_compat_patterns_anti_no_fm_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_host_compat_patterns_anti_no_fm_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_host_compat_patterns_anti_missing_name_decision():
    import capri_runtime.skill_host_compat_patterns as m
    r1 = m.skill_host_compat_patterns_anti_missing_name_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_host_compat_patterns_anti_missing_name_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_host_compat_patterns_anti_missing_description_decision():
    import capri_runtime.skill_host_compat_patterns as m
    r1 = m.skill_host_compat_patterns_anti_missing_description_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_host_compat_patterns_anti_missing_description_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_host_compat_patterns_anti_bad_field_types_decision():
    import capri_runtime.skill_host_compat_patterns as m
    r1 = m.skill_host_compat_patterns_anti_bad_field_types_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_host_compat_patterns_anti_bad_field_types_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_host_compat_patterns_anti_unsupported_fields_decision():
    import capri_runtime.skill_host_compat_patterns as m
    r1 = m.skill_host_compat_patterns_anti_unsupported_fields_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_host_compat_patterns_anti_unsupported_fields_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_host_compat_patterns_anti_no_host_rules_decision():
    import capri_runtime.skill_host_compat_patterns as m
    r1 = m.skill_host_compat_patterns_anti_no_host_rules_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_host_compat_patterns_anti_no_host_rules_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_host_compat_patterns_anti_copy_without_validation_decision():
    import capri_runtime.skill_host_compat_patterns as m
    r1 = m.skill_host_compat_patterns_anti_copy_without_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_host_compat_patterns_anti_copy_without_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_host_compat_patterns_anti_stale_host_matrix_decision():
    import capri_runtime.skill_host_compat_patterns as m
    r1 = m.skill_host_compat_patterns_anti_stale_host_matrix_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_host_compat_patterns_anti_stale_host_matrix_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
