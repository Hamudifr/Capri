"""Tests for token_budget_advisor_patterns."""

import pytest

from capri_runtime import token_budget_advisor_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_ESTIMATE, m.AREA_OPTIONS, m.AREA_RESPOND,
        m.AREA_SHORTCUTS, m.AREA_PRECISION, m.AREA_TRIGGERS,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_ESTIMATE", "AREA_OPTIONS", "AREA_RESPOND",
        "AREA_SHORTCUTS", "AREA_PRECISION", "AREA_TRIGGERS",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Input estimation heuristically estimates the input tokens, type, complexity, and language.') == m.AREA_ESTIMATE
    assert m.classify_pattern_area('Depth options present the 25, 50, 75, and 100 percent levels with token estimates.') == m.AREA_OPTIONS
    assert m.classify_pattern_area('Response levels include and omit content according to the chosen depth level.') == m.AREA_RESPOND
    assert m.classify_pattern_area('Shortcut detection skips the depth question when the user signals a level.') == m.AREA_SHORTCUTS
    assert m.classify_pattern_area('Precision disclaimer shows the heuristic accuracy and variance to the user.') == m.AREA_PRECISION
    assert m.classify_pattern_area('Activation triggers fire on token-budget and depth requests and stay quiet on normal questions.') == m.AREA_TRIGGERS


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_ESTIMATE) == m.IDIOMS[m.AREA_ESTIMATE]
    assert m.select_idiom(m.AREA_OPTIONS) == m.IDIOMS[m.AREA_OPTIONS]
    assert m.select_idiom(m.AREA_RESPOND) == m.IDIOMS[m.AREA_RESPOND]
    assert m.select_idiom(m.AREA_SHORTCUTS) == m.IDIOMS[m.AREA_SHORTCUTS]
    assert m.select_idiom(m.AREA_PRECISION) == m.IDIOMS[m.AREA_PRECISION]
    assert m.select_idiom(m.AREA_TRIGGERS) == m.IDIOMS[m.AREA_TRIGGERS]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('depth options presented without an input token estimate', ['no_estimate'])),
        (('only one depth level offered instead of the four choices', ['one_option'])),
        (('response longer than the chosen depth level promises', ['depth_ignored'])),
        (('depth question asked even though the user signaled a level', ['question_repeated'])),
        (('heuristic estimate given with no accuracy or variance disclaimer', ['disclaimer_omitted'])),
        (('advisor activates on a question that is not a token-budget request', ['false_trigger'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Estimate the input tokens, type, complexity, and language heuristically; Present the four depth options with their token estimates before answering; Respond at the chosen depth level including only what that level promises; Skip the depth question when the user already signals a level; Show the heuristic accuracy disclaimer with the variance; Activate on depth and token-budget requests and stay quiet on normal questions') == []


def test_review_is_frozen_dataclass():
    review = m.review_token_budget_advisor_code('Estimate the input tokens, type, complexity, and language heuristically; Present the four depth options with their token estimates before answering; Respond at the chosen depth level including only what that level promises; Skip the depth question when the user already signals a level; Show the heuristic accuracy disclaimer with the variance; Activate on depth and token-budget requests and stay quiet on normal questions')
    assert review.area == m.classify_pattern_area('Estimate the input tokens, type, complexity, and language heuristically; Present the four depth options with their token estimates before answering; Respond at the chosen depth level including only what that level promises; Skip the depth question when the user already signals a level; Show the heuristic accuracy disclaimer with the variance; Activate on depth and token-budget requests and stay quiet on normal questions')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_token_budget_advisor_code('Estimate the input tokens, type, complexity, and language heuristically; Present the four depth options with their token estimates before answering; Respond at the chosen depth level including only what that level promises; Skip the depth question when the user already signals a level; Show the heuristic accuracy disclaimer with the variance; Activate on depth and token-budget requests and stay quiet on normal questions')
    out = m.format_review(review)
    assert "# Token Budget Advisor Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['depth options presented without an input token estimate', 'only one depth level offered instead of the four choices', 'response longer than the chosen depth level promises', 'depth question asked even though the user signaled a level', 'heuristic estimate given with no accuracy or variance disclaimer', 'advisor activates on a question that is not a token-budget request'])
    review = m.review_token_budget_advisor_code(code)
    assert set(review.anti_patterns) == {'question_repeated', 'no_estimate', 'depth_ignored', 'one_option', 'false_trigger', 'disclaimer_omitted'}


def test_token_budget_advisor_patterns_input_estimation_decision():
    import capri_runtime.token_budget_advisor_patterns as m
    r1 = m.token_budget_advisor_patterns_input_estimation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.token_budget_advisor_patterns_input_estimation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_token_budget_advisor_patterns_depth_options_decision():
    import capri_runtime.token_budget_advisor_patterns as m
    r1 = m.token_budget_advisor_patterns_depth_options_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.token_budget_advisor_patterns_depth_options_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_token_budget_advisor_patterns_response_levels_decision():
    import capri_runtime.token_budget_advisor_patterns as m
    r1 = m.token_budget_advisor_patterns_response_levels_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.token_budget_advisor_patterns_response_levels_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_token_budget_advisor_patterns_shortcut_detection_decision():
    import capri_runtime.token_budget_advisor_patterns as m
    r1 = m.token_budget_advisor_patterns_shortcut_detection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.token_budget_advisor_patterns_shortcut_detection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_token_budget_advisor_patterns_precision_disclaimer_decision():
    import capri_runtime.token_budget_advisor_patterns as m
    r1 = m.token_budget_advisor_patterns_precision_disclaimer_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.token_budget_advisor_patterns_precision_disclaimer_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_token_budget_advisor_patterns_activation_triggers_decision():
    import capri_runtime.token_budget_advisor_patterns as m
    r1 = m.token_budget_advisor_patterns_activation_triggers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.token_budget_advisor_patterns_activation_triggers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_token_budget_advisor_patterns_anti_no_estimate_decision():
    import capri_runtime.token_budget_advisor_patterns as m
    r1 = m.token_budget_advisor_patterns_anti_no_estimate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.token_budget_advisor_patterns_anti_no_estimate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_token_budget_advisor_patterns_anti_one_option_decision():
    import capri_runtime.token_budget_advisor_patterns as m
    r1 = m.token_budget_advisor_patterns_anti_one_option_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.token_budget_advisor_patterns_anti_one_option_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_token_budget_advisor_patterns_anti_depth_ignored_decision():
    import capri_runtime.token_budget_advisor_patterns as m
    r1 = m.token_budget_advisor_patterns_anti_depth_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.token_budget_advisor_patterns_anti_depth_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_token_budget_advisor_patterns_anti_question_repeated_decision():
    import capri_runtime.token_budget_advisor_patterns as m
    r1 = m.token_budget_advisor_patterns_anti_question_repeated_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.token_budget_advisor_patterns_anti_question_repeated_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_token_budget_advisor_patterns_anti_disclaimer_omitted_decision():
    import capri_runtime.token_budget_advisor_patterns as m
    r1 = m.token_budget_advisor_patterns_anti_disclaimer_omitted_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.token_budget_advisor_patterns_anti_disclaimer_omitted_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_token_budget_advisor_patterns_anti_false_trigger_decision():
    import capri_runtime.token_budget_advisor_patterns as m
    r1 = m.token_budget_advisor_patterns_anti_false_trigger_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.token_budget_advisor_patterns_anti_false_trigger_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
