"""Tests for dart_flutter_patterns_patterns."""

import pytest

from capri_runtime import dart_flutter_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_NULL, m.AREA_STATE, m.AREA_ASYNC,
        m.AREA_CONTEXT, m.AREA_WIDGETS, m.AREA_REBUILD,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_NULL", "AREA_STATE", "AREA_ASYNC",
        "AREA_CONTEXT", "AREA_WIDGETS", "AREA_REBUILD",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('handle nulls with pattern matching and guards') == m.AREA_NULL
    assert m.classify_pattern_area('model state with sealed classes and freezed') == m.AREA_STATE
    assert m.classify_pattern_area('compose async work with future wait') == m.AREA_ASYNC
    assert m.classify_pattern_area('guard buildcontext after awaits with mounted checks') == m.AREA_CONTEXT
    assert m.classify_pattern_area('extract widgets to classes for const propagation') == m.AREA_WIDGETS
    assert m.classify_pattern_area('scope rebuilds to the changing part of the tree') == m.AREA_REBUILD


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_NULL) == m.IDIOMS[m.AREA_NULL]
    assert m.select_idiom(m.AREA_STATE) == m.IDIOMS[m.AREA_STATE]
    assert m.select_idiom(m.AREA_ASYNC) == m.IDIOMS[m.AREA_ASYNC]
    assert m.select_idiom(m.AREA_CONTEXT) == m.IDIOMS[m.AREA_CONTEXT]
    assert m.select_idiom(m.AREA_WIDGETS) == m.IDIOMS[m.AREA_WIDGETS]
    assert m.select_idiom(m.AREA_REBUILD) == m.IDIOMS[m.AREA_REBUILD]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('the bang operator used to dereference nullable values', ['bang_operator'])),
        (('late variables used to defer null errors to runtime', ['late_overuse'])),
        (('mutable state classes used instead of sealed immutable states', ['mutable_state_classes'])),
        (('futures awaited sequentially instead of concurrently', ['sequential_awaits'])),
        (('buildcontext used after an await without a mounted guard', ['context_after_await'])),
        (('widgets built in private methods instead of widget classes', ['method_widgets'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Null safety uses pattern matching, state uses sealed classes, async work uses future wait, and context use is guarded after awaits.') == []


def test_review_is_frozen_dataclass():
    review = m.review_dart_flutter_code('Null safety uses pattern matching, state uses sealed classes, async work uses future wait, and context use is guarded after awaits.')
    assert review.area == m.classify_pattern_area('Null safety uses pattern matching, state uses sealed classes, async work uses future wait, and context use is guarded after awaits.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_dart_flutter_code('Null safety uses pattern matching, state uses sealed classes, async work uses future wait, and context use is guarded after awaits.')
    out = m.format_review(review)
    assert "# Dart Flutter Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['the bang operator used to dereference nullable values', 'late variables used to defer null errors to runtime', 'mutable state classes used instead of sealed immutable states', 'futures awaited sequentially instead of concurrently', 'buildcontext used after an await without a mounted guard', 'widgets built in private methods instead of widget classes'])
    review = m.review_dart_flutter_code(code)
    assert set(review.anti_patterns) == {'method_widgets', 'context_after_await', 'late_overuse', 'mutable_state_classes', 'bang_operator', 'sequential_awaits'}
