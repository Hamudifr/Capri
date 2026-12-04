"""Tests for the aider patterns core (S814)."""

import pytest


def test_pattern_areas_shape():
    from capri_runtime.aider_patterns import PATTERN_AREAS
    assert isinstance(PATTERN_AREAS, dict) and len(PATTERN_AREAS) >= 5


def test_anti_pattern_shape():
    from capri_runtime.aider_patterns import ANTI_PATTERNS
    assert isinstance(ANTI_PATTERNS, dict) and len(ANTI_PATTERNS) >= 4


def test_classify_and_select():
    from capri_runtime.aider_patterns import classify_pattern_area, select_idiom, PATTERN_AREAS, IDIOMS
    area = classify_pattern_area("a sample concern")
    assert area in PATTERN_AREAS
    assert select_idiom(area) in IDIOMS.values()


def test_detect_anti_pattern_fires():
    from capri_runtime.aider_patterns import detect_anti_pattern
    assert detect_anti_pattern("the anti-pattern is absent and guarded") == []


def test_aider_repo_map_decision():
    import capri_runtime.aider_patterns as m
    r1 = m.aider_repo_map_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.aider_repo_map_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_aider_edits_decision():
    import capri_runtime.aider_patterns as m
    r1 = m.aider_edits_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.aider_edits_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_aider_watch_mode_decision():
    import capri_runtime.aider_patterns as m
    r1 = m.aider_watch_mode_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.aider_watch_mode_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_aider_commands_decision():
    import capri_runtime.aider_patterns as m
    r1 = m.aider_commands_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.aider_commands_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_aider_browser_chat_decision():
    import capri_runtime.aider_patterns as m
    r1 = m.aider_browser_chat_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.aider_browser_chat_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_aider_diffs_decision():
    import capri_runtime.aider_patterns as m
    r1 = m.aider_diffs_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.aider_diffs_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_aider_lint_decision():
    import capri_runtime.aider_patterns as m
    r1 = m.aider_lint_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.aider_lint_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_aider_anti_edit_without_context_decision():
    import capri_runtime.aider_patterns as m
    r1 = m.aider_anti_edit_without_context_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.aider_anti_edit_without_context_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_aider_anti_stale_repo_map_decision():
    import capri_runtime.aider_patterns as m
    r1 = m.aider_anti_stale_repo_map_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.aider_anti_stale_repo_map_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_aider_anti_watch_without_gitignore_decision():
    import capri_runtime.aider_patterns as m
    r1 = m.aider_anti_watch_without_gitignore_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.aider_anti_watch_without_gitignore_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_aider_anti_blind_edit_decision():
    import capri_runtime.aider_patterns as m
    r1 = m.aider_anti_blind_edit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.aider_anti_blind_edit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_aider_anti_unreviewed_diff_decision():
    import capri_runtime.aider_patterns as m
    r1 = m.aider_anti_unreviewed_diff_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.aider_anti_unreviewed_diff_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_aider_anti_unbounded_chat_decision():
    import capri_runtime.aider_patterns as m
    r1 = m.aider_anti_unbounded_chat_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.aider_anti_unbounded_chat_decision(False)
    assert isinstance(r2, dict) and "reason" in r2

