"""Tests for agent_sort_patterns."""

import pytest

from capri_runtime import agent_sort_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_INVENTORY, m.AREA_CLASSIFY, m.AREA_STACK,
        m.AREA_PLAN, m.AREA_LIBRARY, m.AREA_VERIFY,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_INVENTORY", "AREA_CLASSIFY", "AREA_STACK",
        "AREA_PLAN", "AREA_LIBRARY", "AREA_VERIFY",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('enumerate every agent, skill, hook, and rule before bucketing') == m.AREA_INVENTORY
    assert m.classify_pattern_area('assign each item to the daily or library set using evidence') == m.AREA_CLASSIFY
    assert m.classify_pattern_area('verify each hook is compatible with the actual stack') == m.AREA_STACK
    assert m.classify_pattern_area('derive the ordered install steps from the classification') == m.AREA_PLAN
    assert m.classify_pattern_area('keep library items reachable through a search router') == m.AREA_LIBRARY
    assert m.classify_pattern_area('re-run the plan check against the live repo to catch drift') == m.AREA_VERIFY


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_INVENTORY) == m.IDIOMS[m.AREA_INVENTORY]
    assert m.select_idiom(m.AREA_CLASSIFY) == m.IDIOMS[m.AREA_CLASSIFY]
    assert m.select_idiom(m.AREA_STACK) == m.IDIOMS[m.AREA_STACK]
    assert m.select_idiom(m.AREA_PLAN) == m.IDIOMS[m.AREA_PLAN]
    assert m.select_idiom(m.AREA_LIBRARY) == m.IDIOMS[m.AREA_LIBRARY]
    assert m.select_idiom(m.AREA_VERIFY) == m.IDIOMS[m.AREA_VERIFY]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('classify components by gut feel and intuition', ['guess_without_evidence'])),
        (('daily and library buckets are merged into one loading decision', ['daily_library_confused'])),
        (('library items are deleted outright', ['delete_library'])),
        (('hooks and rules installed that the repo stack cannot use', ['off_stack_install'])),
        (('a second install system introduced alongside the existing one', ['second_install_system'])),
        (('the install plan drifts from the actual repo stack', ['stale_stack_drift'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The classification separates daily and library buckets with file and lockfile evidence, and the install plan is verified against the live repo stack.') == []


def test_review_is_frozen_dataclass():
    review = m.review_agent_sort_code('The classification separates daily and library buckets with file and lockfile evidence, and the install plan is verified against the live repo stack.')
    assert review.area == m.classify_pattern_area('The classification separates daily and library buckets with file and lockfile evidence, and the install plan is verified against the live repo stack.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_agent_sort_code('The classification separates daily and library buckets with file and lockfile evidence, and the install plan is verified against the live repo stack.')
    out = m.format_review(review)
    assert "# Agent Sort Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['classify components by gut feel and intuition', 'daily and library buckets are merged into one loading decision', 'library items are deleted outright', 'hooks and rules installed that the repo stack cannot use', 'a second install system introduced alongside the existing one', 'the install plan drifts from the actual repo stack'])
    review = m.review_agent_sort_code(code)
    assert set(review.anti_patterns) == {'guess_without_evidence', 'stale_stack_drift', 'delete_library', 'second_install_system', 'daily_library_confused', 'off_stack_install'}


def test_agent_sort_patterns_inventory_decision():
    import capri_runtime.agent_sort_patterns as m
    r1 = m.agent_sort_patterns_inventory_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_sort_patterns_inventory_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_sort_patterns_classification_decision():
    import capri_runtime.agent_sort_patterns as m
    r1 = m.agent_sort_patterns_classification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_sort_patterns_classification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_sort_patterns_stack_match_decision():
    import capri_runtime.agent_sort_patterns as m
    r1 = m.agent_sort_patterns_stack_match_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_sort_patterns_stack_match_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_sort_patterns_install_plan_decision():
    import capri_runtime.agent_sort_patterns as m
    r1 = m.agent_sort_patterns_install_plan_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_sort_patterns_install_plan_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_sort_patterns_library_router_decision():
    import capri_runtime.agent_sort_patterns as m
    r1 = m.agent_sort_patterns_library_router_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_sort_patterns_library_router_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_sort_patterns_verify_plan_decision():
    import capri_runtime.agent_sort_patterns as m
    r1 = m.agent_sort_patterns_verify_plan_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_sort_patterns_verify_plan_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_sort_patterns_anti_guess_without_evidence_decision():
    import capri_runtime.agent_sort_patterns as m
    r1 = m.agent_sort_patterns_anti_guess_without_evidence_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_sort_patterns_anti_guess_without_evidence_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_sort_patterns_anti_daily_library_confused_decision():
    import capri_runtime.agent_sort_patterns as m
    r1 = m.agent_sort_patterns_anti_daily_library_confused_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_sort_patterns_anti_daily_library_confused_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_sort_patterns_anti_delete_library_decision():
    import capri_runtime.agent_sort_patterns as m
    r1 = m.agent_sort_patterns_anti_delete_library_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_sort_patterns_anti_delete_library_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_sort_patterns_anti_off_stack_install_decision():
    import capri_runtime.agent_sort_patterns as m
    r1 = m.agent_sort_patterns_anti_off_stack_install_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_sort_patterns_anti_off_stack_install_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_sort_patterns_anti_second_install_system_decision():
    import capri_runtime.agent_sort_patterns as m
    r1 = m.agent_sort_patterns_anti_second_install_system_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_sort_patterns_anti_second_install_system_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_sort_patterns_anti_stale_stack_drift_decision():
    import capri_runtime.agent_sort_patterns as m
    r1 = m.agent_sort_patterns_anti_stale_stack_drift_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_sort_patterns_anti_stale_stack_drift_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
