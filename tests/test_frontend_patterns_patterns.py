"""Tests for frontend_patterns_patterns."""

import pytest

from capri_runtime import frontend_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_COMPOSITION, m.AREA_STATE, m.AREA_FETCHING,
        m.AREA_PERFORMANCE, m.AREA_FORMS, m.AREA_A11Y,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_COMPOSITION", "AREA_STATE", "AREA_FETCHING",
        "AREA_PERFORMANCE", "AREA_FORMS", "AREA_A11Y",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Component composition uses composition over inheritance with compound components and slots.') == m.AREA_COMPOSITION
    assert m.classify_pattern_area('State management chooses the right state approach including useState, useReducer, and Context.') == m.AREA_STATE
    assert m.classify_pattern_area('Data fetching uses SWR or React Query for data fetching and caching.') == m.AREA_FETCHING
    assert m.classify_pattern_area('Performance optimizes with memoization, virtualization, and code splitting.') == m.AREA_PERFORMANCE
    assert m.classify_pattern_area('Forms validation uses Zod schemas and controlled inputs for form validation.') == m.AREA_FORMS
    assert m.classify_pattern_area('Accessibility builds accessible UI with semantic HTML and ARIA for keyboard navigation.') == m.AREA_A11Y


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_COMPOSITION) == m.IDIOMS[m.AREA_COMPOSITION]
    assert m.select_idiom(m.AREA_STATE) == m.IDIOMS[m.AREA_STATE]
    assert m.select_idiom(m.AREA_FETCHING) == m.IDIOMS[m.AREA_FETCHING]
    assert m.select_idiom(m.AREA_PERFORMANCE) == m.IDIOMS[m.AREA_PERFORMANCE]
    assert m.select_idiom(m.AREA_FORMS) == m.IDIOMS[m.AREA_FORMS]
    assert m.select_idiom(m.AREA_A11Y) == m.IDIOMS[m.AREA_A11Y]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('props drilled through many component levels instead of context', ['prop_drilling'])),
        (('components rerendering without memoization or dependency optimization', ['unnecessary_rerender'])),
        (('data fetched on the client when server components would work', ['client_fetch_heavy'])),
        (('forms without schema validation or controlled inputs', ['unvalidated_forms'])),
        (('accessibility attributes missing from interactive components', ['a11y_missing'])),
        (('inline styles used instead of css modules or styled components', ['inline_styles'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Components compose with compound patterns, state is managed at the right scope, data is fetched with caching, and forms validate through Zod schemas.') == []


def test_review_is_frozen_dataclass():
    review = m.review_frontend_patterns_code('Components compose with compound patterns, state is managed at the right scope, data is fetched with caching, and forms validate through Zod schemas.')
    assert review.area == m.classify_pattern_area('Components compose with compound patterns, state is managed at the right scope, data is fetched with caching, and forms validate through Zod schemas.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_frontend_patterns_code('Components compose with compound patterns, state is managed at the right scope, data is fetched with caching, and forms validate through Zod schemas.')
    out = m.format_review(review)
    assert "# Frontend Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['props drilled through many component levels instead of context', 'components rerendering without memoization or dependency optimization', 'data fetched on the client when server components would work', 'forms without schema validation or controlled inputs', 'accessibility attributes missing from interactive components', 'inline styles used instead of css modules or styled components'])
    review = m.review_frontend_patterns_code(code)
    assert set(review.anti_patterns) == {'unnecessary_rerender', 'prop_drilling', 'client_fetch_heavy', 'a11y_missing', 'inline_styles', 'unvalidated_forms'}
