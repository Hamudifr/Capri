"""Tests for capri_runtime.nanoclaw_repl_patterns (S516)."""

import dataclasses

import pytest

from capri_runtime.nanoclaw_repl_patterns import (
    AREA_ZERO_DEPS, AREA_MARKDOWN, AREA_COMMANDS, AREA_SESSIONS, AREA_COMPACT, AREA_EXPORT,
    ANTI_PATTERNS, PATTERN_AREAS, NanoClawReplReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_nanoclaw_repl_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("zero dependencies", AREA_ZERO_DEPS),
    ("markdown-as-database", AREA_MARKDOWN),
    ("slash commands /model", AREA_COMMANDS),
    ("session lifecycle", AREA_SESSIONS),
    ("compaction /compact", AREA_COMPACT),
    ("export /export", AREA_EXPORT),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_zero_deps():
    assert classify_pattern_area("unrelated") == AREA_ZERO_DEPS


@pytest.mark.parametrize("area", [AREA_ZERO_DEPS, AREA_MARKDOWN, AREA_COMMANDS, AREA_SESSIONS, AREA_COMPACT, AREA_EXPORT])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_ZERO_DEPS)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("zero deps, markdown sessions, deterministic commands") == []


def test_detect_external_dependency():
    assert "external_dependency" in detect_anti_pattern("add an external npm dependency")


def test_detect_broken_markdown():
    assert "broken_markdown" in detect_anti_pattern("abandon markdown storage, json only")


def test_detect_non_deterministic():
    assert "non_deterministic" in detect_anti_pattern("command handler makes a network call, non-deterministic")


def test_detect_no_compact():
    assert "no_compact" in detect_anti_pattern("session history, skip compact")


def test_detect_no_branch():
    assert "no_branch" in detect_anti_pattern("change without a session branch, no branch")


def test_detect_state_loss():
    assert "state_loss" in detect_anti_pattern("session not persisted, ephemeral only, state loss")


def test_detect_no_export():
    assert "no_export" in detect_anti_pattern("share the session without export")


def test_review_is_frozen_dataclass():
    review = review_nanoclaw_repl_code("zero dependencies")
    assert isinstance(review, NanoClawReplReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_ZERO_DEPS
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_nanoclaw_repl_code("add external dependency and abandon markdown")
    assert "external_dependency" in review.anti_patterns
    assert "broken_markdown" in review.anti_patterns


def test_format_review_renders():
    review = review_nanoclaw_repl_code("zero dependencies")
    text = format_review(review)
    assert "NanoClaw REPL" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_nanoclaw_repl_code("session not persisted, state loss")
    text = format_review(review)
    assert "state_loss" in text


def test_nanoclaw_repl_patterns_zero_dependencies_decision():
    import capri_runtime.nanoclaw_repl_patterns as m
    r1 = m.nanoclaw_repl_patterns_zero_dependencies_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nanoclaw_repl_patterns_zero_dependencies_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nanoclaw_repl_patterns_markdown_database_decision():
    import capri_runtime.nanoclaw_repl_patterns as m
    r1 = m.nanoclaw_repl_patterns_markdown_database_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nanoclaw_repl_patterns_markdown_database_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nanoclaw_repl_patterns_slash_commands_decision():
    import capri_runtime.nanoclaw_repl_patterns as m
    r1 = m.nanoclaw_repl_patterns_slash_commands_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nanoclaw_repl_patterns_slash_commands_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nanoclaw_repl_patterns_session_lifecycle_decision():
    import capri_runtime.nanoclaw_repl_patterns as m
    r1 = m.nanoclaw_repl_patterns_session_lifecycle_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nanoclaw_repl_patterns_session_lifecycle_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nanoclaw_repl_patterns_compaction_decision():
    import capri_runtime.nanoclaw_repl_patterns as m
    r1 = m.nanoclaw_repl_patterns_compaction_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nanoclaw_repl_patterns_compaction_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nanoclaw_repl_patterns_export_decision():
    import capri_runtime.nanoclaw_repl_patterns as m
    r1 = m.nanoclaw_repl_patterns_export_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nanoclaw_repl_patterns_export_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nanoclaw_repl_patterns_anti_external_dependency_decision():
    import capri_runtime.nanoclaw_repl_patterns as m
    r1 = m.nanoclaw_repl_patterns_anti_external_dependency_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nanoclaw_repl_patterns_anti_external_dependency_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nanoclaw_repl_patterns_anti_broken_markdown_decision():
    import capri_runtime.nanoclaw_repl_patterns as m
    r1 = m.nanoclaw_repl_patterns_anti_broken_markdown_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nanoclaw_repl_patterns_anti_broken_markdown_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nanoclaw_repl_patterns_anti_non_deterministic_decision():
    import capri_runtime.nanoclaw_repl_patterns as m
    r1 = m.nanoclaw_repl_patterns_anti_non_deterministic_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nanoclaw_repl_patterns_anti_non_deterministic_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nanoclaw_repl_patterns_anti_no_compact_decision():
    import capri_runtime.nanoclaw_repl_patterns as m
    r1 = m.nanoclaw_repl_patterns_anti_no_compact_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nanoclaw_repl_patterns_anti_no_compact_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nanoclaw_repl_patterns_anti_no_branch_decision():
    import capri_runtime.nanoclaw_repl_patterns as m
    r1 = m.nanoclaw_repl_patterns_anti_no_branch_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nanoclaw_repl_patterns_anti_no_branch_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nanoclaw_repl_patterns_anti_state_loss_decision():
    import capri_runtime.nanoclaw_repl_patterns as m
    r1 = m.nanoclaw_repl_patterns_anti_state_loss_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nanoclaw_repl_patterns_anti_state_loss_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nanoclaw_repl_patterns_anti_no_export_decision():
    import capri_runtime.nanoclaw_repl_patterns as m
    r1 = m.nanoclaw_repl_patterns_anti_no_export_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nanoclaw_repl_patterns_anti_no_export_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
