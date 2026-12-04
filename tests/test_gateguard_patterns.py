"""Tests for gateguard_patterns."""

import pytest

from capri_runtime import gateguard_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_GATE, m.AREA_FACTS, m.AREA_SCHEMA,
        m.AREA_EXEMPT, m.AREA_DENIAL, m.AREA_RETRY,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_GATE", "AREA_FACTS", "AREA_SCHEMA",
        "AREA_EXEMPT", "AREA_DENIAL", "AREA_RETRY",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Pre-edit gating denies the first Edit or Write attempt until facts are presented.') == m.AREA_GATE
    assert m.classify_pattern_area('Fact forcing requires concrete facts like importers, data schemas, and user instructions.') == m.AREA_FACTS
    assert m.classify_pattern_area('Data schema checks verify the data structure with redacted values before editing.') == m.AREA_SCHEMA
    assert m.classify_pattern_area('Exemption config configures exempt globs and path patterns via environment variables.') == m.AREA_EXEMPT
    assert m.classify_pattern_area('Denial handling blocks with evidence and a clear message on first attempt.') == m.AREA_DENIAL
    assert m.classify_pattern_area('Retry flow allows retry after investigation and presentation of concrete facts.') == m.AREA_RETRY


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_GATE) == m.IDIOMS[m.AREA_GATE]
    assert m.select_idiom(m.AREA_FACTS) == m.IDIOMS[m.AREA_FACTS]
    assert m.select_idiom(m.AREA_SCHEMA) == m.IDIOMS[m.AREA_SCHEMA]
    assert m.select_idiom(m.AREA_EXEMPT) == m.IDIOMS[m.AREA_EXEMPT]
    assert m.select_idiom(m.AREA_DENIAL) == m.IDIOMS[m.AREA_DENIAL]
    assert m.select_idiom(m.AREA_RETRY) == m.IDIOMS[m.AREA_RETRY]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('self-evaluation used instead of fact-forcing the gate', ['self_evaluation'])),
        (('data schema verification skipped before editing', ['skip_schema_check'])),
        (('every single bash command gated without cadence balance', ['gate_every_bash'])),
        (('gate questions pre-answered instead of investigating first', ['pre_answer'])),
        (('git or broad metadata globs exempted from the gate', ['wrong_exempt_glob'])),
        (('gate blocks without allowing retry after facts are presented', ['no_retry'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The gate fires naturally on the first edit attempt, concrete facts are presented, the data schema is checked, and retry is allowed after investigation.') == []


def test_review_is_frozen_dataclass():
    review = m.review_gateguard_code('The gate fires naturally on the first edit attempt, concrete facts are presented, the data schema is checked, and retry is allowed after investigation.')
    assert review.area == m.classify_pattern_area('The gate fires naturally on the first edit attempt, concrete facts are presented, the data schema is checked, and retry is allowed after investigation.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_gateguard_code('The gate fires naturally on the first edit attempt, concrete facts are presented, the data schema is checked, and retry is allowed after investigation.')
    out = m.format_review(review)
    assert "# GateGuard Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['self-evaluation used instead of fact-forcing the gate', 'data schema verification skipped before editing', 'every single bash command gated without cadence balance', 'gate questions pre-answered instead of investigating first', 'git or broad metadata globs exempted from the gate', 'gate blocks without allowing retry after facts are presented'])
    review = m.review_gateguard_code(code)
    assert set(review.anti_patterns) == {'skip_schema_check', 'gate_every_bash', 'wrong_exempt_glob', 'self_evaluation', 'pre_answer', 'no_retry'}


def test_gateguard_patterns_pre_edit_gating_decision():
    import capri_runtime.gateguard_patterns as m
    r1 = m.gateguard_patterns_pre_edit_gating_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.gateguard_patterns_pre_edit_gating_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_gateguard_patterns_fact_forcing_decision():
    import capri_runtime.gateguard_patterns as m
    r1 = m.gateguard_patterns_fact_forcing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.gateguard_patterns_fact_forcing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_gateguard_patterns_data_schema_checks_decision():
    import capri_runtime.gateguard_patterns as m
    r1 = m.gateguard_patterns_data_schema_checks_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.gateguard_patterns_data_schema_checks_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_gateguard_patterns_exemption_config_decision():
    import capri_runtime.gateguard_patterns as m
    r1 = m.gateguard_patterns_exemption_config_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.gateguard_patterns_exemption_config_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_gateguard_patterns_denial_handling_decision():
    import capri_runtime.gateguard_patterns as m
    r1 = m.gateguard_patterns_denial_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.gateguard_patterns_denial_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_gateguard_patterns_retry_flow_decision():
    import capri_runtime.gateguard_patterns as m
    r1 = m.gateguard_patterns_retry_flow_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.gateguard_patterns_retry_flow_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_gateguard_patterns_anti_self_evaluation_decision():
    import capri_runtime.gateguard_patterns as m
    r1 = m.gateguard_patterns_anti_self_evaluation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.gateguard_patterns_anti_self_evaluation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_gateguard_patterns_anti_skip_schema_check_decision():
    import capri_runtime.gateguard_patterns as m
    r1 = m.gateguard_patterns_anti_skip_schema_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.gateguard_patterns_anti_skip_schema_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_gateguard_patterns_anti_gate_every_bash_decision():
    import capri_runtime.gateguard_patterns as m
    r1 = m.gateguard_patterns_anti_gate_every_bash_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.gateguard_patterns_anti_gate_every_bash_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_gateguard_patterns_anti_pre_answer_decision():
    import capri_runtime.gateguard_patterns as m
    r1 = m.gateguard_patterns_anti_pre_answer_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.gateguard_patterns_anti_pre_answer_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_gateguard_patterns_anti_wrong_exempt_glob_decision():
    import capri_runtime.gateguard_patterns as m
    r1 = m.gateguard_patterns_anti_wrong_exempt_glob_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.gateguard_patterns_anti_wrong_exempt_glob_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_gateguard_patterns_anti_no_retry_decision():
    import capri_runtime.gateguard_patterns as m
    r1 = m.gateguard_patterns_anti_no_retry_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.gateguard_patterns_anti_no_retry_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
