"""Tests for architecture_decision_records_patterns."""

import pytest

from capri_runtime import architecture_decision_records_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_TRIGGER, m.AREA_CONTEXT, m.AREA_ALTS,
        m.AREA_NUMBER, m.AREA_INDEX, m.AREA_LIFECYCLE,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_TRIGGER", "AREA_CONTEXT", "AREA_ALTS",
        "AREA_NUMBER", "AREA_INDEX", "AREA_LIFECYCLE",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('decide whether a decision is architectural enough to record') == m.AREA_TRIGGER
    assert m.classify_pattern_area('state the context and the chosen decision briefly') == m.AREA_CONTEXT
    assert m.classify_pattern_area('list the options considered and why rejected') == m.AREA_ALTS
    assert m.classify_pattern_area('assign the next number from the existing adr set') == m.AREA_NUMBER
    assert m.classify_pattern_area('sync the index after writing the adr') == m.AREA_INDEX
    assert m.classify_pattern_area('supersede an old adr with a link to its replacement') == m.AREA_LIFECYCLE


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_TRIGGER) == m.IDIOMS[m.AREA_TRIGGER]
    assert m.select_idiom(m.AREA_CONTEXT) == m.IDIOMS[m.AREA_CONTEXT]
    assert m.select_idiom(m.AREA_ALTS) == m.IDIOMS[m.AREA_ALTS]
    assert m.select_idiom(m.AREA_NUMBER) == m.IDIOMS[m.AREA_NUMBER]
    assert m.select_idiom(m.AREA_INDEX) == m.IDIOMS[m.AREA_INDEX]
    assert m.select_idiom(m.AREA_LIFECYCLE) == m.IDIOMS[m.AREA_LIFECYCLE]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('an adr is recorded for a trivial formatting decision', ['trivial_adr'])),
        (('an adr recorded without listing alternatives', ['no_alternatives'])),
        (('a past decision backfilled without marking the original date', ['backfill_unmarked'])),
        (('a superseded adr left without linking its replacement', ['stale_superseded'])),
        (('the adr file written before user approval', ['write_without_approval'])),
        (('an adr written as a long essay', ['essay_adr'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The adr captures the decision, the alternatives considered, and the consequences, then updates the index after approval.') == []


def test_review_is_frozen_dataclass():
    review = m.review_architecture_decision_records_code('The adr captures the decision, the alternatives considered, and the consequences, then updates the index after approval.')
    assert review.area == m.classify_pattern_area('The adr captures the decision, the alternatives considered, and the consequences, then updates the index after approval.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_architecture_decision_records_code('The adr captures the decision, the alternatives considered, and the consequences, then updates the index after approval.')
    out = m.format_review(review)
    assert "# Architecture Decision Records Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['an adr is recorded for a trivial formatting decision', 'an adr recorded without listing alternatives', 'a past decision backfilled without marking the original date', 'a superseded adr left without linking its replacement', 'the adr file written before user approval', 'an adr written as a long essay'])
    review = m.review_architecture_decision_records_code(code)
    assert set(review.anti_patterns) == {'stale_superseded', 'essay_adr', 'backfill_unmarked', 'write_without_approval', 'trivial_adr', 'no_alternatives'}


def test_adr_trigger_decision():
    assert m.adr_trigger_decision(True)["record"] is True
    assert m.adr_trigger_decision(False)["record"] is False


def test_adr_context_decision():
    assert m.adr_context_decision(True)["stated"] is True
    assert m.adr_context_decision(False)["stated"] is False


def test_adr_alternatives_decision():
    assert m.adr_alternatives_decision(True)["listed"] is True
    assert m.adr_alternatives_decision(False)["listed"] is False


def test_adr_numbering_decision():
    assert m.adr_numbering_decision(True)["from_set"] is True
    assert m.adr_numbering_decision(False)["from_set"] is False


def test_adr_index_decision():
    assert m.adr_index_decision(True)["synced"] is True
    assert m.adr_index_decision(False)["synced"] is False


def test_adr_lifecycle_decision():
    assert m.adr_lifecycle_decision(True)["superseded"] is True
    assert m.adr_lifecycle_decision(False)["superseded"] is False


def test_adr_trivial_decision():
    assert m.adr_trivial_decision(True)["trivial"] is True
    assert m.adr_trivial_decision(False)["trivial"] is False


def test_adr_backfill_decision():
    assert m.adr_backfill_decision(True)["marked"] is True
    assert m.adr_backfill_decision(False)["marked"] is False


def test_adr_superseded_link_decision():
    assert m.adr_superseded_link_decision(True)["linked"] is True
    assert m.adr_superseded_link_decision(False)["linked"] is False


def test_adr_approval_decision():
    assert m.adr_approval_decision(True)["approved"] is True
    assert m.adr_approval_decision(False)["approved"] is False


def test_adr_length_decision():
    assert m.adr_length_decision(True)["short"] is True
    assert m.adr_length_decision(False)["short"] is False


def test_adr_format_decision():
    assert m.adr_format_decision(True)["structured"] is True
    assert m.adr_format_decision(False)["structured"] is False
