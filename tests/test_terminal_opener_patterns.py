"""Tests for terminal_opener_patterns."""

import pytest

from capri_runtime import terminal_opener_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_PLAN, m.AREA_SPAWN, m.AREA_DRYRUN,
        m.AREA_DETECT, m.AREA_FALLBACK, m.AREA_RECOVERY,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_PLAN", "AREA_SPAWN", "AREA_DRYRUN",
        "AREA_DETECT", "AREA_FALLBACK", "AREA_RECOVERY",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('build a reusable launch plan for the executable and argv') == m.AREA_PLAN
    assert m.classify_pattern_area('spawn the process shell-free with each entry separate') == m.AREA_SPAWN
    assert m.classify_pattern_area('inspect the draft with dry-run json before opening a window') == m.AREA_DRYRUN
    assert m.classify_pattern_area('probe terminal capability and follow the returned action') == m.AREA_DETECT
    assert m.classify_pattern_area('fall back to a detached start when the mux fails') == m.AREA_FALLBACK
    assert m.classify_pattern_area('use standalone recovery mode to escape broken config') == m.AREA_RECOVERY


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_PLAN) == m.IDIOMS[m.AREA_PLAN]
    assert m.select_idiom(m.AREA_SPAWN) == m.IDIOMS[m.AREA_SPAWN]
    assert m.select_idiom(m.AREA_DRYRUN) == m.IDIOMS[m.AREA_DRYRUN]
    assert m.select_idiom(m.AREA_DETECT) == m.IDIOMS[m.AREA_DETECT]
    assert m.select_idiom(m.AREA_FALLBACK) == m.IDIOMS[m.AREA_FALLBACK]
    assert m.select_idiom(m.AREA_RECOVERY) == m.IDIOMS[m.AREA_RECOVERY]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('the command string is interpolated and passed to the shell', ['shell_interpolation_launch'])),
        (('the launch happens without reviewing the argv plan', ['launch_without_review'])),
        (('the env is filtered by the launcher before spawning', ['env_filter_assumed'])),
        (('an unsupported terminal adapter executed instead of planned', ['unsupported_terminal_exec'])),
        (('mux failure ignored without diagnosing why the mux path failed', ['mux_failure_ignored'])),
        (('the dry-run plan and inspection skipped before launch', ['plan_skipped'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == tuple(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The plan keeps the executable and every argument separate and is inspected with a dry-run before opening a window.') == ()


def test_review_is_frozen_dataclass():
    review = m.review_terminal_opener_code('The plan keeps the executable and every argument separate and is inspected with a dry-run before opening a window.')
    assert review.area == m.classify_pattern_area('The plan keeps the executable and every argument separate and is inspected with a dry-run before opening a window.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_terminal_opener_code('The plan keeps the executable and every argument separate and is inspected with a dry-run before opening a window.')
    out = m.format_review(review)
    assert "# Terminal Opener Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['the command string is interpolated and passed to the shell', 'the launch happens without reviewing the argv plan', 'the env is filtered by the launcher before spawning', 'an unsupported terminal adapter executed instead of planned', 'mux failure ignored without diagnosing why the mux path failed', 'the dry-run plan and inspection skipped before launch'])
    review = m.review_terminal_opener_code(code)
    assert set(review.anti_patterns) == {'mux_failure_ignored', 'unsupported_terminal_exec', 'env_filter_assumed', 'plan_skipped', 'launch_without_review', 'shell_interpolation_launch'}


def test_terminal_opener_patterns_launch_plan_decision():
    import capri_runtime.terminal_opener_patterns as m
    r1 = m.terminal_opener_patterns_launch_plan_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terminal_opener_patterns_launch_plan_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_terminal_opener_patterns_shell_free_spawn_decision():
    import capri_runtime.terminal_opener_patterns as m
    r1 = m.terminal_opener_patterns_shell_free_spawn_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terminal_opener_patterns_shell_free_spawn_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_terminal_opener_patterns_dry_run_json_decision():
    import capri_runtime.terminal_opener_patterns as m
    r1 = m.terminal_opener_patterns_dry_run_json_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terminal_opener_patterns_dry_run_json_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_terminal_opener_patterns_capability_detect_decision():
    import capri_runtime.terminal_opener_patterns as m
    r1 = m.terminal_opener_patterns_capability_detect_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terminal_opener_patterns_capability_detect_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_terminal_opener_patterns_detached_fallback_decision():
    import capri_runtime.terminal_opener_patterns as m
    r1 = m.terminal_opener_patterns_detached_fallback_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terminal_opener_patterns_detached_fallback_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_terminal_opener_patterns_recovery_mode_decision():
    import capri_runtime.terminal_opener_patterns as m
    r1 = m.terminal_opener_patterns_recovery_mode_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terminal_opener_patterns_recovery_mode_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_terminal_opener_patterns_anti_shell_interpolation_launch_decision():
    import capri_runtime.terminal_opener_patterns as m
    r1 = m.terminal_opener_patterns_anti_shell_interpolation_launch_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terminal_opener_patterns_anti_shell_interpolation_launch_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_terminal_opener_patterns_anti_launch_without_review_decision():
    import capri_runtime.terminal_opener_patterns as m
    r1 = m.terminal_opener_patterns_anti_launch_without_review_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terminal_opener_patterns_anti_launch_without_review_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_terminal_opener_patterns_anti_env_filter_assumed_decision():
    import capri_runtime.terminal_opener_patterns as m
    r1 = m.terminal_opener_patterns_anti_env_filter_assumed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terminal_opener_patterns_anti_env_filter_assumed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_terminal_opener_patterns_anti_unsupported_terminal_exec_decision():
    import capri_runtime.terminal_opener_patterns as m
    r1 = m.terminal_opener_patterns_anti_unsupported_terminal_exec_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terminal_opener_patterns_anti_unsupported_terminal_exec_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_terminal_opener_patterns_anti_mux_failure_ignored_decision():
    import capri_runtime.terminal_opener_patterns as m
    r1 = m.terminal_opener_patterns_anti_mux_failure_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terminal_opener_patterns_anti_mux_failure_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_terminal_opener_patterns_anti_plan_skipped_decision():
    import capri_runtime.terminal_opener_patterns as m
    r1 = m.terminal_opener_patterns_anti_plan_skipped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terminal_opener_patterns_anti_plan_skipped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
