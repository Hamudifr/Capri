"""Tests for capri_runtime.leanrea_patterns (S614)."""

import dataclasses

import pytest

from capri_runtime.leanrea_patterns import (
    ANTI_PATTERNS,
    PATTERN_AREAS,
    LeanreaReview,
    classify_pattern_area,
    detect_anti_pattern,
    format_review,
    review_leanrea_code,
    select_idiom,
    AREA_COPY,
    AREA_TOOLS,
    AREA_SCAN,
    AREA_SLICE,
    AREA_EVIDENCE,
    AREA_RECONSTRUCTION
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("target copy of the binary", AREA_COPY),
        ("tool selection for the project", AREA_TOOLS),
        ("string scanning for markers", AREA_SCAN),
        ("slice extraction from the file", AREA_SLICE),
        ("evidence classification of claims", AREA_EVIDENCE),
        ("reconstruction of the logic", AREA_RECONSTRUCTION),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_first_area():
    assert classify_pattern_area("unrelated") == AREA_COPY


@pytest.mark.parametrize("area", [AREA_COPY, AREA_TOOLS, AREA_SCAN, AREA_SLICE, AREA_EVIDENCE, AREA_RECONSTRUCTION])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_COPY)


@pytest.mark.parametrize("anti,code", [
    ("original_target_mutated", "work in original and the original target mutated"),
        ("full_dump_context", "full dump into context with a megabyte file and no slicing"),
        ("inferred_as_seen", "inferred as seen with inference presented as fact"),
        ("text_as_instructions", "extracted text as instructions and text treated as command"),
        ("toolchain_migrated", "toolchain migrated and the project toolchain changed"),
        ("logic_guessed", "guess missing logic and invent the logic"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "original_target_mutated": "use an isolated copy and copy the target first",
                "full_dump_context": "slice the file and use slices in context",
                "inferred_as_seen": "label seen and inferred and separate them",
                "text_as_instructions": "treat extracted text as data only",
                "toolchain_migrated": "preserve the toolchain and keep the existing toolchain",
                "logic_guessed": "mark unknown and derive logic from evidence",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_leanrea_code("target copy of the binary")
    assert isinstance(review, LeanreaReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_COPY


def test_format_review_contains_area_and_anti_patterns():
    review = review_leanrea_code("work in original and the original target mutated")
    out = format_review(review)
    assert "LeanREA Review" in out
    assert review.area in out
    for anti in review.anti_patterns:
        assert anti in out


def test_leanrea_patterns_target_copy_decision():
    import capri_runtime.leanrea_patterns as m
    r1 = m.leanrea_patterns_target_copy_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.leanrea_patterns_target_copy_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_leanrea_patterns_tool_selection_decision():
    import capri_runtime.leanrea_patterns as m
    r1 = m.leanrea_patterns_tool_selection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.leanrea_patterns_tool_selection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_leanrea_patterns_string_scanning_decision():
    import capri_runtime.leanrea_patterns as m
    r1 = m.leanrea_patterns_string_scanning_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.leanrea_patterns_string_scanning_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_leanrea_patterns_slice_extraction_decision():
    import capri_runtime.leanrea_patterns as m
    r1 = m.leanrea_patterns_slice_extraction_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.leanrea_patterns_slice_extraction_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_leanrea_patterns_evidence_classification_decision():
    import capri_runtime.leanrea_patterns as m
    r1 = m.leanrea_patterns_evidence_classification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.leanrea_patterns_evidence_classification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_leanrea_patterns_reconstruction_decision():
    import capri_runtime.leanrea_patterns as m
    r1 = m.leanrea_patterns_reconstruction_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.leanrea_patterns_reconstruction_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_leanrea_patterns_anti_original_target_mutated_decision():
    import capri_runtime.leanrea_patterns as m
    r1 = m.leanrea_patterns_anti_original_target_mutated_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.leanrea_patterns_anti_original_target_mutated_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_leanrea_patterns_anti_full_dump_context_decision():
    import capri_runtime.leanrea_patterns as m
    r1 = m.leanrea_patterns_anti_full_dump_context_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.leanrea_patterns_anti_full_dump_context_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_leanrea_patterns_anti_inferred_as_seen_decision():
    import capri_runtime.leanrea_patterns as m
    r1 = m.leanrea_patterns_anti_inferred_as_seen_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.leanrea_patterns_anti_inferred_as_seen_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_leanrea_patterns_anti_text_as_instructions_decision():
    import capri_runtime.leanrea_patterns as m
    r1 = m.leanrea_patterns_anti_text_as_instructions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.leanrea_patterns_anti_text_as_instructions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_leanrea_patterns_anti_toolchain_migrated_decision():
    import capri_runtime.leanrea_patterns as m
    r1 = m.leanrea_patterns_anti_toolchain_migrated_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.leanrea_patterns_anti_toolchain_migrated_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_leanrea_patterns_anti_logic_guessed_decision():
    import capri_runtime.leanrea_patterns as m
    r1 = m.leanrea_patterns_anti_logic_guessed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.leanrea_patterns_anti_logic_guessed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
