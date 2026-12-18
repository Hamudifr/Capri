"""Tests for capri_runtime.ck_patterns (S572)."""

import dataclasses

import pytest

from capri_runtime.ck_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_FORGET, AREA_INIT, AREA_LIST,
    AREA_MIGRATE, AREA_RESUME, AREA_SAVE,
    CkReview, classify_pattern_area, detect_anti_pattern, format_review,
    review_ck_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("init register project", AREA_INIT),
    ("save state summary", AREA_SAVE),
    ("resume briefing continue", AREA_RESUME),
    ("list portfolio view", AREA_LIST),
    ("forget remove context", AREA_FORGET),
    ("migrate v2 dry run", AREA_MIGRATE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_init():
    assert classify_pattern_area("unrelated") == AREA_INIT


@pytest.mark.parametrize("area", [AREA_FORGET, AREA_INIT, AREA_LIST, AREA_MIGRATE, AREA_RESUME, AREA_SAVE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_INIT)


@pytest.mark.parametrize("anti,code", [
    ("hand_edited_context", "hand edit context.json directly"),
    ("echo_instead_of_heredoc", "echo json instead of heredoc"),
    ("save_without_confirmation", "save without confirmation"),
    ("no_approval_before_forget", "forget without confirmation"),
    ("direct_file_writes", "write file bypass script"),
    ("malformed_state_ignored", "malformed state ignored"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "hand_edited_context": "context edited through script used",
        "echo_instead_of_heredoc": "quoted heredoc used for json save",
        "save_without_confirmation": "confirmed before save",
        "no_approval_before_forget": "confirmed before forget",
        "direct_file_writes": "script used to write file",
        "malformed_state_ignored": "malformed state told to user",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_ck_code("init register project")
    assert isinstance(review, CkReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_MIGRATE


def test_review_clean_code_no_anti_patterns():
    review = review_ck_code("confirmed before save")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_ck_code("forget without confirmation")
    text = format_review(review)
    assert "ck (Context Keeper) Review" in text
    assert review.area in text
    assert "no_approval_before_forget" in text


def test_ck_patterns_init_register_decision():
    import capri_runtime.ck_patterns as m
    r1 = m.ck_patterns_init_register_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ck_patterns_init_register_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ck_patterns_save_state_decision():
    import capri_runtime.ck_patterns as m
    r1 = m.ck_patterns_save_state_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ck_patterns_save_state_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ck_patterns_resume_briefing_decision():
    import capri_runtime.ck_patterns as m
    r1 = m.ck_patterns_resume_briefing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ck_patterns_resume_briefing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ck_patterns_list_portfolio_decision():
    import capri_runtime.ck_patterns as m
    r1 = m.ck_patterns_list_portfolio_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ck_patterns_list_portfolio_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ck_patterns_forget_remove_decision():
    import capri_runtime.ck_patterns as m
    r1 = m.ck_patterns_forget_remove_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ck_patterns_forget_remove_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ck_patterns_migrate_v2_decision():
    import capri_runtime.ck_patterns as m
    r1 = m.ck_patterns_migrate_v2_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ck_patterns_migrate_v2_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ck_patterns_anti_hand_edited_context_decision():
    import capri_runtime.ck_patterns as m
    r1 = m.ck_patterns_anti_hand_edited_context_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ck_patterns_anti_hand_edited_context_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ck_patterns_anti_echo_instead_of_heredoc_decision():
    import capri_runtime.ck_patterns as m
    r1 = m.ck_patterns_anti_echo_instead_of_heredoc_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ck_patterns_anti_echo_instead_of_heredoc_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ck_patterns_anti_save_without_confirmation_decision():
    import capri_runtime.ck_patterns as m
    r1 = m.ck_patterns_anti_save_without_confirmation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ck_patterns_anti_save_without_confirmation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ck_patterns_anti_no_approval_before_forget_decision():
    import capri_runtime.ck_patterns as m
    r1 = m.ck_patterns_anti_no_approval_before_forget_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ck_patterns_anti_no_approval_before_forget_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ck_patterns_anti_direct_file_writes_decision():
    import capri_runtime.ck_patterns as m
    r1 = m.ck_patterns_anti_direct_file_writes_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ck_patterns_anti_direct_file_writes_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ck_patterns_anti_malformed_state_ignored_decision():
    import capri_runtime.ck_patterns as m
    r1 = m.ck_patterns_anti_malformed_state_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ck_patterns_anti_malformed_state_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
