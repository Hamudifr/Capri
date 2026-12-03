"""Tests for database_migrations_patterns."""

import pytest

from capri_runtime import database_migrations_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_VERSIONED, m.AREA_COLUMNS, m.AREA_INDEXES,
        m.AREA_RENAME, m.AREA_BACKFILL, m.AREA_SEPARATION,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_VERSIONED", "AREA_COLUMNS", "AREA_INDEXES",
        "AREA_RENAME", "AREA_BACKFILL", "AREA_SEPARATION",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('express every change as a versioned migration') == m.AREA_VERSIONED
    assert m.classify_pattern_area('add columns with nullable or default values') == m.AREA_COLUMNS
    assert m.classify_pattern_area('create indexes concurrently on existing tables') == m.AREA_INDEXES
    assert m.classify_pattern_area('rename columns with expand and contract steps') == m.AREA_RENAME
    assert m.classify_pattern_area('batch backfills in bounded primary-key ranges') == m.AREA_BACKFILL
    assert m.classify_pattern_area('keep schema and data migrations separate') == m.AREA_SEPARATION


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_VERSIONED) == m.IDIOMS[m.AREA_VERSIONED]
    assert m.select_idiom(m.AREA_COLUMNS) == m.IDIOMS[m.AREA_COLUMNS]
    assert m.select_idiom(m.AREA_INDEXES) == m.IDIOMS[m.AREA_INDEXES]
    assert m.select_idiom(m.AREA_RENAME) == m.IDIOMS[m.AREA_RENAME]
    assert m.select_idiom(m.AREA_BACKFILL) == m.IDIOMS[m.AREA_BACKFILL]
    assert m.select_idiom(m.AREA_SEPARATION) == m.IDIOMS[m.AREA_SEPARATION]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('production databases altered manually without a migration', ['manual_prod_alter'])),
        (('schema and data changes mixed in a single migration', ['mixed_ddl_dml'])),
        (('indexes created inline on populated tables blocking writes', ['inline_index'])),
        (('a not null column added without a default on populated data', ['notnull_no_default'])),
        (('a deployed migration edited after running in production', ['immutable_reedited'])),
        (('a full table backfilled in a single transaction', ['single_txn_backfill'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Every change is a versioned migration, indexes are created concurrently, backfills are batched, and deployed migrations stay immutable.') == []


def test_review_is_frozen_dataclass():
    review = m.review_database_migrations_code('Every change is a versioned migration, indexes are created concurrently, backfills are batched, and deployed migrations stay immutable.')
    assert review.area == m.classify_pattern_area('Every change is a versioned migration, indexes are created concurrently, backfills are batched, and deployed migrations stay immutable.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_database_migrations_code('Every change is a versioned migration, indexes are created concurrently, backfills are batched, and deployed migrations stay immutable.')
    out = m.format_review(review)
    assert "# Database Migrations Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['production databases altered manually without a migration', 'schema and data changes mixed in a single migration', 'indexes created inline on populated tables blocking writes', 'a not null column added without a default on populated data', 'a deployed migration edited after running in production', 'a full table backfilled in a single transaction'])
    review = m.review_database_migrations_code(code)
    assert set(review.anti_patterns) == {'manual_prod_alter', 'notnull_no_default', 'inline_index', 'single_txn_backfill', 'immutable_reedited', 'mixed_ddl_dml'}
