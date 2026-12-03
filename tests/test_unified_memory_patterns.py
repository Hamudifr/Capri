"""Tests for unified_memory_patterns."""

import pytest

from capri_runtime import unified_memory_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_SCOPE, m.AREA_SAVE, m.AREA_RECALL,
        m.AREA_CORRECT, m.AREA_LEGACY, m.AREA_PRIVACY,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_SCOPE", "AREA_SAVE", "AREA_RECALL",
        "AREA_CORRECT", "AREA_LEGACY", "AREA_PRIVACY",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('pick the project team or user scope before saving') == m.AREA_SCOPE
    assert m.classify_pattern_area('save high-signal facts with evidence metadata') == m.AREA_SAVE
    assert m.classify_pattern_area('recall evidence rather than certainty') == m.AREA_RECALL
    assert m.classify_pattern_area('preserve corrections with supersede entries') == m.AREA_CORRECT
    assert m.classify_pattern_area('merge legacy notes into memory') == m.AREA_LEGACY
    assert m.classify_pattern_area('keep secrets out of the memory boundary') == m.AREA_PRIVACY


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_SCOPE) == m.IDIOMS[m.AREA_SCOPE]
    assert m.select_idiom(m.AREA_SAVE) == m.IDIOMS[m.AREA_SAVE]
    assert m.select_idiom(m.AREA_RECALL) == m.IDIOMS[m.AREA_RECALL]
    assert m.select_idiom(m.AREA_CORRECT) == m.IDIOMS[m.AREA_CORRECT]
    assert m.select_idiom(m.AREA_LEGACY) == m.IDIOMS[m.AREA_LEGACY]
    assert m.select_idiom(m.AREA_PRIVACY) == m.IDIOMS[m.AREA_PRIVACY]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('memory saved under the wrong scope without a scope check', ['wrong_scope'])),
        (('a whole transcript blob saved instead of high-signal entries', ['transcript_blob_saved'])),
        (('recall results presented as certainty instead of evidence', ['recall_as_certainty'])),
        (('the corrections are overwritten in the history store', ['overwrite_corrections'])),
        (('secrets and tokens persisted into memory', ['secrets_stored'])),
        (('synthetic or assumed preferences stored as user memory', ['synthetic_preferences'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == tuple(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The correct scope is confirmed before saving, and recall returns evidence with incomplete memory flagged.') == ()


def test_review_is_frozen_dataclass():
    review = m.review_unified_memory_code('The correct scope is confirmed before saving, and recall returns evidence with incomplete memory flagged.')
    assert review.area == m.classify_pattern_area('The correct scope is confirmed before saving, and recall returns evidence with incomplete memory flagged.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_unified_memory_code('The correct scope is confirmed before saving, and recall returns evidence with incomplete memory flagged.')
    out = m.format_review(review)
    assert "# Unified Memory Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['memory saved under the wrong scope without a scope check', 'a whole transcript blob saved instead of high-signal entries', 'recall results presented as certainty instead of evidence', 'the corrections are overwritten in the history store', 'secrets and tokens persisted into memory', 'synthetic or assumed preferences stored as user memory'])
    review = m.review_unified_memory_code(code)
    assert set(review.anti_patterns) == {'overwrite_corrections', 'synthetic_preferences', 'transcript_blob_saved', 'secrets_stored', 'recall_as_certainty', 'wrong_scope'}
