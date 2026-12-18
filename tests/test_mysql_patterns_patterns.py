"""Tests for mysql_patterns_patterns."""

import pytest

from capri_runtime import mysql_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_SCHEMA, m.AREA_QUERY, m.AREA_INDEXING,
        m.AREA_TRANSACTIONS, m.AREA_REPLICATION, m.AREA_POOLING,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_SCHEMA", "AREA_QUERY", "AREA_INDEXING",
        "AREA_TRANSACTIONS", "AREA_REPLICATION", "AREA_POOLING",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Schema design designs schema with proper data types and normalization.') == m.AREA_SCHEMA
    assert m.classify_pattern_area('Query patterns select explicit columns and use keyset pagination.') == m.AREA_QUERY
    assert m.classify_pattern_area('Indexing indexes foreign-key columns intentionally.') == m.AREA_INDEXING
    assert m.classify_pattern_area('Transactions commit small units of work in transactions.') == m.AREA_TRANSACTIONS
    assert m.classify_pattern_area('Replication pins read-after-write flows to primary.') == m.AREA_REPLICATION
    assert m.classify_pattern_area('Connection pooling recycles pool connections below wait_timeout with pre-ping.') == m.AREA_POOLING


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_SCHEMA) == m.IDIOMS[m.AREA_SCHEMA]
    assert m.select_idiom(m.AREA_QUERY) == m.IDIOMS[m.AREA_QUERY]
    assert m.select_idiom(m.AREA_INDEXING) == m.IDIOMS[m.AREA_INDEXING]
    assert m.select_idiom(m.AREA_TRANSACTIONS) == m.IDIOMS[m.AREA_TRANSACTIONS]
    assert m.select_idiom(m.AREA_REPLICATION) == m.IDIOMS[m.AREA_REPLICATION]
    assert m.select_idiom(m.AREA_POOLING) == m.IDIOMS[m.AREA_POOLING]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('select star used in hot path queries causing over-fetching', ['select_star'])),
        (('deep offset pagination causing linear scans and slow pages', ['deep_offset'])),
        (('foreign-key join columns without indexes causing slow joins', ['missing_fk_index'])),
        (('long transactions causing lock waits and large undo history', ['long_transactions'])),
        (('replica reads performed after writes causing stale state', ['replica_stale'])),
        (('pool recycle configured above wait_timeout causing stale connections', ['pool_stale'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('MySQL schemas use proper data types, queries select explicit columns with keyset pagination, foreign-key columns are indexed, transactions commit small units, read-after-write pins to primary, and pool connections are recycled below wait_timeout.') == []


def test_review_is_frozen_dataclass():
    review = m.review_mysql_patterns_code('MySQL schemas use proper data types, queries select explicit columns with keyset pagination, foreign-key columns are indexed, transactions commit small units, read-after-write pins to primary, and pool connections are recycled below wait_timeout.')
    assert review.area == m.classify_pattern_area('MySQL schemas use proper data types, queries select explicit columns with keyset pagination, foreign-key columns are indexed, transactions commit small units, read-after-write pins to primary, and pool connections are recycled below wait_timeout.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_mysql_patterns_code('MySQL schemas use proper data types, queries select explicit columns with keyset pagination, foreign-key columns are indexed, transactions commit small units, read-after-write pins to primary, and pool connections are recycled below wait_timeout.')
    out = m.format_review(review)
    assert "# MySQL Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['select star used in hot path queries causing over-fetching', 'deep offset pagination causing linear scans and slow pages', 'foreign-key join columns without indexes causing slow joins', 'long transactions causing lock waits and large undo history', 'replica reads performed after writes causing stale state', 'pool recycle configured above wait_timeout causing stale connections'])
    review = m.review_mysql_patterns_code(code)
    assert set(review.anti_patterns) == {'pool_stale', 'deep_offset', 'missing_fk_index', 'replica_stale', 'long_transactions', 'select_star'}


def test_mysql_patterns_patterns_schema_design_decision():
    import capri_runtime.mysql_patterns_patterns as m
    r1 = m.mysql_patterns_patterns_schema_design_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mysql_patterns_patterns_schema_design_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mysql_patterns_patterns_query_patterns_decision():
    import capri_runtime.mysql_patterns_patterns as m
    r1 = m.mysql_patterns_patterns_query_patterns_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mysql_patterns_patterns_query_patterns_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mysql_patterns_patterns_indexing_decision():
    import capri_runtime.mysql_patterns_patterns as m
    r1 = m.mysql_patterns_patterns_indexing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mysql_patterns_patterns_indexing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mysql_patterns_patterns_transactions_decision():
    import capri_runtime.mysql_patterns_patterns as m
    r1 = m.mysql_patterns_patterns_transactions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mysql_patterns_patterns_transactions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mysql_patterns_patterns_replication_decision():
    import capri_runtime.mysql_patterns_patterns as m
    r1 = m.mysql_patterns_patterns_replication_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mysql_patterns_patterns_replication_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mysql_patterns_patterns_connection_pooling_decision():
    import capri_runtime.mysql_patterns_patterns as m
    r1 = m.mysql_patterns_patterns_connection_pooling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mysql_patterns_patterns_connection_pooling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mysql_patterns_patterns_anti_select_star_decision():
    import capri_runtime.mysql_patterns_patterns as m
    r1 = m.mysql_patterns_patterns_anti_select_star_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mysql_patterns_patterns_anti_select_star_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mysql_patterns_patterns_anti_deep_offset_decision():
    import capri_runtime.mysql_patterns_patterns as m
    r1 = m.mysql_patterns_patterns_anti_deep_offset_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mysql_patterns_patterns_anti_deep_offset_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mysql_patterns_patterns_anti_missing_fk_index_decision():
    import capri_runtime.mysql_patterns_patterns as m
    r1 = m.mysql_patterns_patterns_anti_missing_fk_index_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mysql_patterns_patterns_anti_missing_fk_index_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mysql_patterns_patterns_anti_long_transactions_decision():
    import capri_runtime.mysql_patterns_patterns as m
    r1 = m.mysql_patterns_patterns_anti_long_transactions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mysql_patterns_patterns_anti_long_transactions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mysql_patterns_patterns_anti_replica_stale_decision():
    import capri_runtime.mysql_patterns_patterns as m
    r1 = m.mysql_patterns_patterns_anti_replica_stale_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mysql_patterns_patterns_anti_replica_stale_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mysql_patterns_patterns_anti_pool_stale_decision():
    import capri_runtime.mysql_patterns_patterns as m
    r1 = m.mysql_patterns_patterns_anti_pool_stale_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mysql_patterns_patterns_anti_pool_stale_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
