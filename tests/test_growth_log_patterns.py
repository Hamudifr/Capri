"""Tests for capri_runtime.growth_log_patterns (S602)."""

import dataclasses

import pytest

from capri_runtime.growth_log_patterns import (
    ANTI_PATTERNS,
    PATTERN_AREAS,
    GrowthLogReview,
    classify_pattern_area,
    detect_anti_pattern,
    format_review,
    review_growth_log_code,
    select_idiom,
    AREA_SELECTION,
    AREA_EXTRACTION,
    AREA_GENERALIZATION,
    AREA_SIGNAL,
    AREA_MERGE,
    AREA_RULE
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("entry selection for the log", AREA_SELECTION),
        ("failure extraction from the incident", AREA_EXTRACTION),
        ("generalize the class of problem from the patterns", AREA_GENERALIZATION),
        ("signal naming convention", AREA_SIGNAL),
        ("duplicate merge cleanup", AREA_MERGE),
        ("transferable rule extraction", AREA_RULE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_first_area():
    assert classify_pattern_area("unrelated") == AREA_SELECTION


@pytest.mark.parametrize("area", [AREA_SELECTION, AREA_EXTRACTION, AREA_GENERALIZATION, AREA_SIGNAL, AREA_MERGE, AREA_RULE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_SELECTION)


@pytest.mark.parametrize("anti,code", [
    ("event_narration", "narrate the event as a diary log story"),
        ("commit_copy_paste", "commit message copied verbatim into the entry"),
        ("entry_per_commit", "write an entry for every commit without waiting"),
        ("transferable_missing", "diary only entry kept as narrative"),
        ("duplicate_entries", "duplicate entry for the same pattern again"),
        ("shallow_entry", "surface level entry with symptom only"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "event_narration": "extract an actionable pattern from the event",
                "commit_copy_paste": "synthesize the log from analysis of the change",
                "entry_per_commit": "group commits and log only significant changes",
                "transferable_missing": "state the transferable rule and generalize the pattern",
                "duplicate_entries": "merge redundant entries and deduplicate",
                "shallow_entry": "write a detailed entry with specific learning",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_growth_log_code("entry selection for the log")
    assert isinstance(review, GrowthLogReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_SELECTION


def test_format_review_contains_area_and_anti_patterns():
    review = review_growth_log_code("narrate the event as a diary log story")
    out = format_review(review)
    assert "Growth Log Review" in out
    assert review.area in out
    for anti in review.anti_patterns:
        assert anti in out


def test_growth_log_patterns_entry_selection_decision():
    import capri_runtime.growth_log_patterns as m
    r1 = m.growth_log_patterns_entry_selection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.growth_log_patterns_entry_selection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_growth_log_patterns_failure_extraction_decision():
    import capri_runtime.growth_log_patterns as m
    r1 = m.growth_log_patterns_failure_extraction_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.growth_log_patterns_failure_extraction_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_growth_log_patterns_pattern_generalization_decision():
    import capri_runtime.growth_log_patterns as m
    r1 = m.growth_log_patterns_pattern_generalization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.growth_log_patterns_pattern_generalization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_growth_log_patterns_signal_naming_decision():
    import capri_runtime.growth_log_patterns as m
    r1 = m.growth_log_patterns_signal_naming_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.growth_log_patterns_signal_naming_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_growth_log_patterns_duplicate_merge_decision():
    import capri_runtime.growth_log_patterns as m
    r1 = m.growth_log_patterns_duplicate_merge_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.growth_log_patterns_duplicate_merge_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_growth_log_patterns_transferable_rule_decision():
    import capri_runtime.growth_log_patterns as m
    r1 = m.growth_log_patterns_transferable_rule_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.growth_log_patterns_transferable_rule_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_growth_log_patterns_anti_event_narration_decision():
    import capri_runtime.growth_log_patterns as m
    r1 = m.growth_log_patterns_anti_event_narration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.growth_log_patterns_anti_event_narration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_growth_log_patterns_anti_commit_copy_paste_decision():
    import capri_runtime.growth_log_patterns as m
    r1 = m.growth_log_patterns_anti_commit_copy_paste_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.growth_log_patterns_anti_commit_copy_paste_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_growth_log_patterns_anti_entry_per_commit_decision():
    import capri_runtime.growth_log_patterns as m
    r1 = m.growth_log_patterns_anti_entry_per_commit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.growth_log_patterns_anti_entry_per_commit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_growth_log_patterns_anti_transferable_missing_decision():
    import capri_runtime.growth_log_patterns as m
    r1 = m.growth_log_patterns_anti_transferable_missing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.growth_log_patterns_anti_transferable_missing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_growth_log_patterns_anti_duplicate_entries_decision():
    import capri_runtime.growth_log_patterns as m
    r1 = m.growth_log_patterns_anti_duplicate_entries_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.growth_log_patterns_anti_duplicate_entries_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_growth_log_patterns_anti_shallow_entry_decision():
    import capri_runtime.growth_log_patterns as m
    r1 = m.growth_log_patterns_anti_shallow_entry_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.growth_log_patterns_anti_shallow_entry_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
