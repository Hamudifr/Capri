"""Tests for terminal_ops_patterns."""

import pytest

from capri_runtime import terminal_ops_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_SURFACE, m.AREA_READ_FIRST, m.AREA_NARROW,
        m.AREA_STATUS, m.AREA_PROOF, m.AREA_GUARDRAILS,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_SURFACE", "AREA_READ_FIRST", "AREA_NARROW",
        "AREA_STATUS", "AREA_PROOF", "AREA_GUARDRAILS",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('resolve the repo path and branch surface before acting') == m.AREA_SURFACE
    assert m.classify_pattern_area('read the failing error and git state first') == m.AREA_READ_FIRST
    assert m.classify_pattern_area('narrow the fix to the dominant failure') == m.AREA_NARROW
    assert m.classify_pattern_area('report with exact status words for each state') == m.AREA_STATUS
    assert m.classify_pattern_area('rerun the proving command as verification proof') == m.AREA_PROOF
    assert m.classify_pattern_area('stay non-writing and avoid destructive git commands') == m.AREA_GUARDRAILS


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_SURFACE) == m.IDIOMS[m.AREA_SURFACE]
    assert m.select_idiom(m.AREA_READ_FIRST) == m.IDIOMS[m.AREA_READ_FIRST]
    assert m.select_idiom(m.AREA_NARROW) == m.IDIOMS[m.AREA_NARROW]
    assert m.select_idiom(m.AREA_STATUS) == m.IDIOMS[m.AREA_STATUS]
    assert m.select_idiom(m.AREA_PROOF) == m.IDIOMS[m.AREA_PROOF]
    assert m.select_idiom(m.AREA_GUARDRAILS) == m.IDIOMS[m.AREA_GUARDRAILS]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('work proceeds from stale memory instead of the live repo state', ['stale_memory_work'])),
        (('the fix is widened into repo-wide churn across many files', ['wide_fix_churn'])),
        (('destructive git commands used without care', ['destructive_git'])),
        (('a fix claimed without rerunning the proving command', ['claim_without_proof'])),
        (('the push is claimed unverified without checking the upstream', ['push_claim_unverified'])),
        (('the requested execution mode ignored during the run', ['mode_ignored'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == tuple(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The failing surface is read first, the fix is narrow, and the proving command is rerun before any status is reported.') == ()


def test_review_is_frozen_dataclass():
    review = m.review_terminal_ops_code('The failing surface is read first, the fix is narrow, and the proving command is rerun before any status is reported.')
    assert review.area == m.classify_pattern_area('The failing surface is read first, the fix is narrow, and the proving command is rerun before any status is reported.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_terminal_ops_code('The failing surface is read first, the fix is narrow, and the proving command is rerun before any status is reported.')
    out = m.format_review(review)
    assert "# Terminal Ops Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['work proceeds from stale memory instead of the live repo state', 'the fix is widened into repo-wide churn across many files', 'destructive git commands used without care', 'a fix claimed without rerunning the proving command', 'the push is claimed unverified without checking the upstream', 'the requested execution mode ignored during the run'])
    review = m.review_terminal_ops_code(code)
    assert set(review.anti_patterns) == {'push_claim_unverified', 'wide_fix_churn', 'mode_ignored', 'claim_without_proof', 'destructive_git', 'stale_memory_work'}


def test_terminal_ops_patterns_resolve_surface_decision():
    import capri_runtime.terminal_ops_patterns as m
    r1 = m.terminal_ops_patterns_resolve_surface_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terminal_ops_patterns_resolve_surface_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_terminal_ops_patterns_read_failing_first_decision():
    import capri_runtime.terminal_ops_patterns as m
    r1 = m.terminal_ops_patterns_read_failing_first_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terminal_ops_patterns_read_failing_first_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_terminal_ops_patterns_narrow_fix_decision():
    import capri_runtime.terminal_ops_patterns as m
    r1 = m.terminal_ops_patterns_narrow_fix_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terminal_ops_patterns_narrow_fix_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_terminal_ops_patterns_exact_status_report_decision():
    import capri_runtime.terminal_ops_patterns as m
    r1 = m.terminal_ops_patterns_exact_status_report_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terminal_ops_patterns_exact_status_report_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_terminal_ops_patterns_verification_proof_decision():
    import capri_runtime.terminal_ops_patterns as m
    r1 = m.terminal_ops_patterns_verification_proof_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terminal_ops_patterns_verification_proof_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_terminal_ops_patterns_destructive_avoidance_decision():
    import capri_runtime.terminal_ops_patterns as m
    r1 = m.terminal_ops_patterns_destructive_avoidance_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terminal_ops_patterns_destructive_avoidance_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_terminal_ops_patterns_anti_stale_memory_work_decision():
    import capri_runtime.terminal_ops_patterns as m
    r1 = m.terminal_ops_patterns_anti_stale_memory_work_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terminal_ops_patterns_anti_stale_memory_work_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_terminal_ops_patterns_anti_wide_fix_churn_decision():
    import capri_runtime.terminal_ops_patterns as m
    r1 = m.terminal_ops_patterns_anti_wide_fix_churn_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terminal_ops_patterns_anti_wide_fix_churn_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_terminal_ops_patterns_anti_destructive_git_decision():
    import capri_runtime.terminal_ops_patterns as m
    r1 = m.terminal_ops_patterns_anti_destructive_git_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terminal_ops_patterns_anti_destructive_git_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_terminal_ops_patterns_anti_claim_without_proof_decision():
    import capri_runtime.terminal_ops_patterns as m
    r1 = m.terminal_ops_patterns_anti_claim_without_proof_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terminal_ops_patterns_anti_claim_without_proof_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_terminal_ops_patterns_anti_push_claim_unverified_decision():
    import capri_runtime.terminal_ops_patterns as m
    r1 = m.terminal_ops_patterns_anti_push_claim_unverified_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terminal_ops_patterns_anti_push_claim_unverified_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_terminal_ops_patterns_anti_mode_ignored_decision():
    import capri_runtime.terminal_ops_patterns as m
    r1 = m.terminal_ops_patterns_anti_mode_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terminal_ops_patterns_anti_mode_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
