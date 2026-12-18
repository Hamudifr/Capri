"""Tests for context_budget_patterns."""

import pytest

from capri_runtime import context_budget_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_LIVE, m.AREA_ROUTE, m.AREA_AUDIT,
        m.AREA_CLASSES, m.AREA_ASSUMPTIONS, m.AREA_NATIVE,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_LIVE", "AREA_ROUTE", "AREA_AUDIT",
        "AREA_CLASSES", "AREA_ASSUMPTIONS", "AREA_NATIVE",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('answer a live context request from the native meter') == m.AREA_LIVE
    assert m.classify_pattern_area('route the request by the active harness') == m.AREA_ROUTE
    assert m.classify_pattern_area('run the static audit only on explicit opt-in') == m.AREA_AUDIT
    assert m.classify_pattern_area('report eager overhead by component class') == m.AREA_CLASSES
    assert m.classify_pattern_area('report assumptions and unavailable measurements') == m.AREA_ASSUMPTIONS
    assert m.classify_pattern_area('direct the user to the native live-context command') == m.AREA_NATIVE


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_LIVE) == m.IDIOMS[m.AREA_LIVE]
    assert m.select_idiom(m.AREA_ROUTE) == m.IDIOMS[m.AREA_ROUTE]
    assert m.select_idiom(m.AREA_AUDIT) == m.IDIOMS[m.AREA_AUDIT]
    assert m.select_idiom(m.AREA_CLASSES) == m.IDIOMS[m.AREA_CLASSES]
    assert m.select_idiom(m.AREA_ASSUMPTIONS) == m.IDIOMS[m.AREA_ASSUMPTIONS]
    assert m.select_idiom(m.AREA_NATIVE) == m.IDIOMS[m.AREA_NATIVE]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('files scanned on a live context request', ['scan_on_live_request'])),
        (('a static estimate presented as exact live usage', ['estimate_as_exact'])),
        (('the static installation audit run without explicit opt-in', ['audit_without_optin'])),
        (('full skill and rule bodies added to the session baseline', ['body_in_baseline'])),
        (('a selected record diagnostic run on an unbounded growing file', ['unbounded_file_read'])),
        (('estimated savings claimed as realized context savings', ['claim_realized_savings'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The live request is answered from the native meter, and the static audit runs only on explicit opt-in with estimates labeled.') == []


def test_review_is_frozen_dataclass():
    review = m.review_context_budget_code('The live request is answered from the native meter, and the static audit runs only on explicit opt-in with estimates labeled.')
    assert review.area == m.classify_pattern_area('The live request is answered from the native meter, and the static audit runs only on explicit opt-in with estimates labeled.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_context_budget_code('The live request is answered from the native meter, and the static audit runs only on explicit opt-in with estimates labeled.')
    out = m.format_review(review)
    assert "# Context Budget Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['files scanned on a live context request', 'a static estimate presented as exact live usage', 'the static installation audit run without explicit opt-in', 'full skill and rule bodies added to the session baseline', 'a selected record diagnostic run on an unbounded growing file', 'estimated savings claimed as realized context savings'])
    review = m.review_context_budget_code(code)
    assert set(review.anti_patterns) == {'claim_realized_savings', 'estimate_as_exact', 'unbounded_file_read', 'scan_on_live_request', 'body_in_baseline', 'audit_without_optin'}


def test_context_budget_patterns_live_meter_decision():
    import capri_runtime.context_budget_patterns as m
    r1 = m.context_budget_patterns_live_meter_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.context_budget_patterns_live_meter_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_context_budget_patterns_harness_routing_decision():
    import capri_runtime.context_budget_patterns as m
    r1 = m.context_budget_patterns_harness_routing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.context_budget_patterns_harness_routing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_context_budget_patterns_static_audit_decision():
    import capri_runtime.context_budget_patterns as m
    r1 = m.context_budget_patterns_static_audit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.context_budget_patterns_static_audit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_context_budget_patterns_component_classes_decision():
    import capri_runtime.context_budget_patterns as m
    r1 = m.context_budget_patterns_component_classes_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.context_budget_patterns_component_classes_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_context_budget_patterns_assumptions_decision():
    import capri_runtime.context_budget_patterns as m
    r1 = m.context_budget_patterns_assumptions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.context_budget_patterns_assumptions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_context_budget_patterns_native_command_decision():
    import capri_runtime.context_budget_patterns as m
    r1 = m.context_budget_patterns_native_command_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.context_budget_patterns_native_command_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_context_budget_patterns_anti_scan_on_live_request_decision():
    import capri_runtime.context_budget_patterns as m
    r1 = m.context_budget_patterns_anti_scan_on_live_request_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.context_budget_patterns_anti_scan_on_live_request_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_context_budget_patterns_anti_estimate_as_exact_decision():
    import capri_runtime.context_budget_patterns as m
    r1 = m.context_budget_patterns_anti_estimate_as_exact_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.context_budget_patterns_anti_estimate_as_exact_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_context_budget_patterns_anti_audit_without_optin_decision():
    import capri_runtime.context_budget_patterns as m
    r1 = m.context_budget_patterns_anti_audit_without_optin_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.context_budget_patterns_anti_audit_without_optin_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_context_budget_patterns_anti_body_in_baseline_decision():
    import capri_runtime.context_budget_patterns as m
    r1 = m.context_budget_patterns_anti_body_in_baseline_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.context_budget_patterns_anti_body_in_baseline_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_context_budget_patterns_anti_unbounded_file_read_decision():
    import capri_runtime.context_budget_patterns as m
    r1 = m.context_budget_patterns_anti_unbounded_file_read_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.context_budget_patterns_anti_unbounded_file_read_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_context_budget_patterns_anti_claim_realized_savings_decision():
    import capri_runtime.context_budget_patterns as m
    r1 = m.context_budget_patterns_anti_claim_realized_savings_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.context_budget_patterns_anti_claim_realized_savings_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
