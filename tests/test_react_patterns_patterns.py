"""Tests for react_patterns_patterns."""

import pytest

from capri_runtime import react_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_RENDER, m.AREA_HOOKS, m.AREA_STATE,
        m.AREA_RSC, m.AREA_SUSPENSE, m.AREA_FORMS,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_RENDER", "AREA_HOOKS", "AREA_STATE",
        "AREA_RSC", "AREA_SUSPENSE", "AREA_FORMS",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Render purity derives values during render as a pure function.') == m.AREA_RENDER
    assert m.classify_pattern_area('Hooks discipline calls hooks at the top level with cleanup.') == m.AREA_HOOKS
    assert m.classify_pattern_area('State location lifts state with the state decision tree.') == m.AREA_STATE
    assert m.classify_pattern_area('RSC boundaries compose server client components with serializable props.') == m.AREA_RSC
    assert m.classify_pattern_area('Suspense boundaries place suspense and error boundaries near the data.') == m.AREA_SUSPENSE
    assert m.classify_pattern_area('Form actions use React actions with controlled inputs.') == m.AREA_FORMS


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_RENDER) == m.IDIOMS[m.AREA_RENDER]
    assert m.select_idiom(m.AREA_HOOKS) == m.IDIOMS[m.AREA_HOOKS]
    assert m.select_idiom(m.AREA_STATE) == m.IDIOMS[m.AREA_STATE]
    assert m.select_idiom(m.AREA_RSC) == m.IDIOMS[m.AREA_RSC]
    assert m.select_idiom(m.AREA_SUSPENSE) == m.IDIOMS[m.AREA_SUSPENSE]
    assert m.select_idiom(m.AREA_FORMS) == m.IDIOMS[m.AREA_FORMS]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('derived state synced in use effect instead of derived during render', ['derived_state_effect'])),
        (('hooks called conditionally inside branches or loops', ['conditional_hooks'])),
        (('memoization added prematurely without profiler proof', ['premature_memoization'])),
        (('client component importing a server component directly', ['client_import_server'])),
        (('suspense boundary placed at the route root instead of near the data', ['root_suspense'])),
        (('form state managed outside react form actions', ['uncontrolled_form_state'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Derive values during render and keep render a pure function of props and state; Call hooks at the top level clean up every subscription and memoize only when proven; Place state by the decision tree and resist context or stores until duplication appears; Compose server and client components via children and pass serializable props; Place Suspense close to the data and wrap with error boundaries; Use React 19 form actions with useActionState for new forms') == []


def test_review_is_frozen_dataclass():
    review = m.review_react_patterns_code('Derive values during render and keep render a pure function of props and state; Call hooks at the top level clean up every subscription and memoize only when proven; Place state by the decision tree and resist context or stores until duplication appears; Compose server and client components via children and pass serializable props; Place Suspense close to the data and wrap with error boundaries; Use React 19 form actions with useActionState for new forms')
    assert review.area == m.classify_pattern_area('Derive values during render and keep render a pure function of props and state; Call hooks at the top level clean up every subscription and memoize only when proven; Place state by the decision tree and resist context or stores until duplication appears; Compose server and client components via children and pass serializable props; Place Suspense close to the data and wrap with error boundaries; Use React 19 form actions with useActionState for new forms')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_react_patterns_code('Derive values during render and keep render a pure function of props and state; Call hooks at the top level clean up every subscription and memoize only when proven; Place state by the decision tree and resist context or stores until duplication appears; Compose server and client components via children and pass serializable props; Place Suspense close to the data and wrap with error boundaries; Use React 19 form actions with useActionState for new forms')
    out = m.format_review(review)
    assert "# React Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['derived state synced in use effect instead of derived during render', 'hooks called conditionally inside branches or loops', 'memoization added prematurely without profiler proof', 'client component importing a server component directly', 'suspense boundary placed at the route root instead of near the data', 'form state managed outside react form actions'])
    review = m.review_react_patterns_code(code)
    assert set(review.anti_patterns) == {'uncontrolled_form_state', 'derived_state_effect', 'conditional_hooks', 'premature_memoization', 'root_suspense', 'client_import_server'}


def test_react_patterns_patterns_render_purity_decision():
    import capri_runtime.react_patterns_patterns as m
    r1 = m.react_patterns_patterns_render_purity_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_patterns_patterns_render_purity_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_patterns_patterns_hooks_discipline_decision():
    import capri_runtime.react_patterns_patterns as m
    r1 = m.react_patterns_patterns_hooks_discipline_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_patterns_patterns_hooks_discipline_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_patterns_patterns_state_location_decision():
    import capri_runtime.react_patterns_patterns as m
    r1 = m.react_patterns_patterns_state_location_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_patterns_patterns_state_location_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_patterns_patterns_rsc_boundaries_decision():
    import capri_runtime.react_patterns_patterns as m
    r1 = m.react_patterns_patterns_rsc_boundaries_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_patterns_patterns_rsc_boundaries_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_patterns_patterns_suspense_boundaries_decision():
    import capri_runtime.react_patterns_patterns as m
    r1 = m.react_patterns_patterns_suspense_boundaries_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_patterns_patterns_suspense_boundaries_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_patterns_patterns_form_actions_decision():
    import capri_runtime.react_patterns_patterns as m
    r1 = m.react_patterns_patterns_form_actions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_patterns_patterns_form_actions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_patterns_patterns_anti_derived_state_effect_decision():
    import capri_runtime.react_patterns_patterns as m
    r1 = m.react_patterns_patterns_anti_derived_state_effect_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_patterns_patterns_anti_derived_state_effect_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_patterns_patterns_anti_conditional_hooks_decision():
    import capri_runtime.react_patterns_patterns as m
    r1 = m.react_patterns_patterns_anti_conditional_hooks_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_patterns_patterns_anti_conditional_hooks_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_patterns_patterns_anti_premature_memoization_decision():
    import capri_runtime.react_patterns_patterns as m
    r1 = m.react_patterns_patterns_anti_premature_memoization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_patterns_patterns_anti_premature_memoization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_patterns_patterns_anti_client_import_server_decision():
    import capri_runtime.react_patterns_patterns as m
    r1 = m.react_patterns_patterns_anti_client_import_server_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_patterns_patterns_anti_client_import_server_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_patterns_patterns_anti_root_suspense_decision():
    import capri_runtime.react_patterns_patterns as m
    r1 = m.react_patterns_patterns_anti_root_suspense_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_patterns_patterns_anti_root_suspense_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_patterns_patterns_anti_uncontrolled_form_state_decision():
    import capri_runtime.react_patterns_patterns as m
    r1 = m.react_patterns_patterns_anti_uncontrolled_form_state_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_patterns_patterns_anti_uncontrolled_form_state_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
