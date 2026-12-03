"""Tests for jpa_patterns_patterns."""

import pytest

from capri_runtime import jpa_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_ENTITIES, m.AREA_RELATIONS, m.AREA_QUERIES,
        m.AREA_TRANSACTIONS, m.AREA_AUDITING, m.AREA_POOLING,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_ENTITIES", "AREA_RELATIONS", "AREA_QUERIES",
        "AREA_TRANSACTIONS", "AREA_AUDITING", "AREA_POOLING",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Entity design designs entities with proper mappings and inheritance strategies.') == m.AREA_ENTITIES
    assert m.classify_pattern_area('Relationships chooses lazy or eager loading based on access patterns and cascade types.') == m.AREA_RELATIONS
    assert m.classify_pattern_area('Query optimization optimizes queries and avoids the N+1 problem with batch fetching.') == m.AREA_QUERIES
    assert m.classify_pattern_area('Transactions uses proper transaction boundaries and propagation for isolation.') == m.AREA_TRANSACTIONS
    assert m.classify_pattern_area('Auditing enables auditing hooks for change tracking and audit logging.') == m.AREA_AUDITING
    assert m.classify_pattern_area('Connection pooling configures connection pools with proper sizing and monitoring.') == m.AREA_POOLING


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_ENTITIES) == m.IDIOMS[m.AREA_ENTITIES]
    assert m.select_idiom(m.AREA_RELATIONS) == m.IDIOMS[m.AREA_RELATIONS]
    assert m.select_idiom(m.AREA_QUERIES) == m.IDIOMS[m.AREA_QUERIES]
    assert m.select_idiom(m.AREA_TRANSACTIONS) == m.IDIOMS[m.AREA_TRANSACTIONS]
    assert m.select_idiom(m.AREA_AUDITING) == m.IDIOMS[m.AREA_AUDITING]
    assert m.select_idiom(m.AREA_POOLING) == m.IDIOMS[m.AREA_POOLING]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('n plus one queries executed instead of batch fetching', ['n_plus_one'])),
        (('lazy loaded entities accessed outside the session context', ['lazy_outside_session'])),
        (('database operations without transaction boundaries', ['missing_transaction'])),
        (('entity changes not audited or tracked', ['no_audit'])),
        (('unbounded queries executed without pagination limits', ['unbounded_query'])),
        (('connection pool misconfigured with incorrect sizing', ['pool_misconfiguration'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Entities use proper mappings, relationships are configured with the right loading strategy, queries are batched to avoid N+1, and transactions are bounded.') == []


def test_review_is_frozen_dataclass():
    review = m.review_jpa_patterns_code('Entities use proper mappings, relationships are configured with the right loading strategy, queries are batched to avoid N+1, and transactions are bounded.')
    assert review.area == m.classify_pattern_area('Entities use proper mappings, relationships are configured with the right loading strategy, queries are batched to avoid N+1, and transactions are bounded.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_jpa_patterns_code('Entities use proper mappings, relationships are configured with the right loading strategy, queries are batched to avoid N+1, and transactions are bounded.')
    out = m.format_review(review)
    assert "# JPA Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['n plus one queries executed instead of batch fetching', 'lazy loaded entities accessed outside the session context', 'database operations without transaction boundaries', 'entity changes not audited or tracked', 'unbounded queries executed without pagination limits', 'connection pool misconfigured with incorrect sizing'])
    review = m.review_jpa_patterns_code(code)
    assert set(review.anti_patterns) == {'lazy_outside_session', 'no_audit', 'missing_transaction', 'n_plus_one', 'pool_misconfiguration', 'unbounded_query'}
