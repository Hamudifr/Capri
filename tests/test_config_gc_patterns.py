"""Tests for config_gc_patterns."""

import pytest

from capri_runtime import config_gc_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_SCAN, m.AREA_RANK, m.AREA_CONFIRM,
        m.AREA_SOFTDELETE, m.AREA_LOG, m.AREA_REPORT,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_SCAN", "AREA_RANK", "AREA_CONFIRM",
        "AREA_SOFTDELETE", "AREA_LOG", "AREA_REPORT",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('scan every channel for stale and redundant items') == m.AREA_SCAN
    assert m.classify_pattern_area('rank candidates by confidence and present a table') == m.AREA_RANK
    assert m.classify_pattern_area('confirm each candidate deletion individually') == m.AREA_CONFIRM
    assert m.classify_pattern_area('rename or move confirmed items to trash first') == m.AREA_SOFTDELETE
    assert m.classify_pattern_area('append every action to the gc log with undo steps') == m.AREA_LOG
    assert m.classify_pattern_area('report reclaimed size and suggest the next review') == m.AREA_REPORT


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_SCAN) == m.IDIOMS[m.AREA_SCAN]
    assert m.select_idiom(m.AREA_RANK) == m.IDIOMS[m.AREA_RANK]
    assert m.select_idiom(m.AREA_CONFIRM) == m.IDIOMS[m.AREA_CONFIRM]
    assert m.select_idiom(m.AREA_SOFTDELETE) == m.IDIOMS[m.AREA_SOFTDELETE]
    assert m.select_idiom(m.AREA_LOG) == m.IDIOMS[m.AREA_LOG]
    assert m.select_idiom(m.AREA_REPORT) == m.IDIOMS[m.AREA_REPORT]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('deletion approved in bulk for many items at once', ['bulk_approval'])),
        (('items hard-deleted on the first pass without an undo path', ['hard_delete_first'])),
        (('old items treated as dead without human confirmation', ['old_means_dead'])),
        (('contradicting memory files merged by deleting the longer one', ['memory_by_truncation'])),
        (('cleanup touching files outside the config scope', ['outside_scope_touch'])),
        (('a cleanup run performed without logging the actions taken', ['no_gc_log'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The scan ranks candidates by confidence, confirms each deletion one by one, and logs every action with an undo path.') == []


def test_review_is_frozen_dataclass():
    review = m.review_config_gc_code('The scan ranks candidates by confidence, confirms each deletion one by one, and logs every action with an undo path.')
    assert review.area == m.classify_pattern_area('The scan ranks candidates by confidence, confirms each deletion one by one, and logs every action with an undo path.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_config_gc_code('The scan ranks candidates by confidence, confirms each deletion one by one, and logs every action with an undo path.')
    out = m.format_review(review)
    assert "# Config GC Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['deletion approved in bulk for many items at once', 'items hard-deleted on the first pass without an undo path', 'old items treated as dead without human confirmation', 'contradicting memory files merged by deleting the longer one', 'cleanup touching files outside the config scope', 'a cleanup run performed without logging the actions taken'])
    review = m.review_config_gc_code(code)
    assert set(review.anti_patterns) == {'hard_delete_first', 'outside_scope_touch', 'memory_by_truncation', 'no_gc_log', 'old_means_dead', 'bulk_approval'}
