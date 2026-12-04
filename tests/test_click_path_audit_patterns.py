"""Tests for click_path_audit_patterns."""

import pytest

from capri_runtime import click_path_audit_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_MAP, m.AREA_TRACE, m.AREA_UNDO,
        m.AREA_RACE, m.AREA_LABEL, m.AREA_REPORT,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_MAP", "AREA_TRACE", "AREA_UNDO",
        "AREA_RACE", "AREA_LABEL", "AREA_REPORT",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('map every store action and the state it resets') == m.AREA_MAP
    assert m.classify_pattern_area('trace each handler call in execution order') == m.AREA_TRACE
    assert m.classify_pattern_area('check whether a later call undoes an earlier change') == m.AREA_UNDO
    assert m.classify_pattern_area('check async resolution order for races') == m.AREA_RACE
    assert m.classify_pattern_area('verify the final state matches the button label') == m.AREA_LABEL
    assert m.classify_pattern_area('report each bug with its pattern and fix') == m.AREA_REPORT


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_MAP) == m.IDIOMS[m.AREA_MAP]
    assert m.select_idiom(m.AREA_TRACE) == m.IDIOMS[m.AREA_TRACE]
    assert m.select_idiom(m.AREA_UNDO) == m.IDIOMS[m.AREA_UNDO]
    assert m.select_idiom(m.AREA_RACE) == m.IDIOMS[m.AREA_RACE]
    assert m.select_idiom(m.AREA_LABEL) == m.IDIOMS[m.AREA_LABEL]
    assert m.select_idiom(m.AREA_REPORT) == m.IDIOMS[m.AREA_REPORT]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('a later handler call undoes an earlier state change', ['sequential_undo'])),
        (('async race conditions between sequential calls ignored', ['async_race_ignored'])),
        (('stale closures in handlers causing wrong increments', ['stale_closure'])),
        (('a button label promises a transition the handler never performs', ['missing_transition'])),
        (('a conditional branch that is never reached left in the handler', ['dead_path'])),
        (('a useeffect interference resetting handler state ignored', ['effect_interference'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The audit maps every store action and its resets, traces each handler in order, and reports conflicts with their fixes.') == []


def test_review_is_frozen_dataclass():
    review = m.review_click_path_audit_code('The audit maps every store action and its resets, traces each handler in order, and reports conflicts with their fixes.')
    assert review.area == m.classify_pattern_area('The audit maps every store action and its resets, traces each handler in order, and reports conflicts with their fixes.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_click_path_audit_code('The audit maps every store action and its resets, traces each handler in order, and reports conflicts with their fixes.')
    out = m.format_review(review)
    assert "# Click Path Audit Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['a later handler call undoes an earlier state change', 'async race conditions between sequential calls ignored', 'stale closures in handlers causing wrong increments', 'a button label promises a transition the handler never performs', 'a conditional branch that is never reached left in the handler', 'a useeffect interference resetting handler state ignored'])
    review = m.review_click_path_audit_code(code)
    assert set(review.anti_patterns) == {'async_race_ignored', 'dead_path', 'sequential_undo', 'missing_transition', 'effect_interference', 'stale_closure'}


def test_click_path_audit_patterns_store_action_map_decision():
    import capri_runtime.click_path_audit_patterns as m
    r1 = m.click_path_audit_patterns_store_action_map_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.click_path_audit_patterns_store_action_map_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_click_path_audit_patterns_handler_trace_decision():
    import capri_runtime.click_path_audit_patterns as m
    r1 = m.click_path_audit_patterns_handler_trace_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.click_path_audit_patterns_handler_trace_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_click_path_audit_patterns_sequential_undo_decision():
    import capri_runtime.click_path_audit_patterns as m
    r1 = m.click_path_audit_patterns_sequential_undo_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.click_path_audit_patterns_sequential_undo_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_click_path_audit_patterns_async_race_decision():
    import capri_runtime.click_path_audit_patterns as m
    r1 = m.click_path_audit_patterns_async_race_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.click_path_audit_patterns_async_race_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_click_path_audit_patterns_label_state_decision():
    import capri_runtime.click_path_audit_patterns as m
    r1 = m.click_path_audit_patterns_label_state_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.click_path_audit_patterns_label_state_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_click_path_audit_patterns_bug_report_decision():
    import capri_runtime.click_path_audit_patterns as m
    r1 = m.click_path_audit_patterns_bug_report_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.click_path_audit_patterns_bug_report_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_click_path_audit_patterns_anti_sequential_undo_decision():
    import capri_runtime.click_path_audit_patterns as m
    r1 = m.click_path_audit_patterns_anti_sequential_undo_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.click_path_audit_patterns_anti_sequential_undo_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_click_path_audit_patterns_anti_async_race_ignored_decision():
    import capri_runtime.click_path_audit_patterns as m
    r1 = m.click_path_audit_patterns_anti_async_race_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.click_path_audit_patterns_anti_async_race_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_click_path_audit_patterns_anti_stale_closure_decision():
    import capri_runtime.click_path_audit_patterns as m
    r1 = m.click_path_audit_patterns_anti_stale_closure_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.click_path_audit_patterns_anti_stale_closure_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_click_path_audit_patterns_anti_missing_transition_decision():
    import capri_runtime.click_path_audit_patterns as m
    r1 = m.click_path_audit_patterns_anti_missing_transition_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.click_path_audit_patterns_anti_missing_transition_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_click_path_audit_patterns_anti_dead_path_decision():
    import capri_runtime.click_path_audit_patterns as m
    r1 = m.click_path_audit_patterns_anti_dead_path_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.click_path_audit_patterns_anti_dead_path_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_click_path_audit_patterns_anti_effect_interference_decision():
    import capri_runtime.click_path_audit_patterns as m
    r1 = m.click_path_audit_patterns_anti_effect_interference_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.click_path_audit_patterns_anti_effect_interference_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
