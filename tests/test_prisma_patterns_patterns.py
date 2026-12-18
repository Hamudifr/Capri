"""Tests for prisma_patterns_patterns."""

import pytest

from capri_runtime import prisma_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_SCHEMA, m.AREA_QUERY, m.AREA_TRANSACTIONS,
        m.AREA_BULK, m.AREA_MIGRATIONS, m.AREA_SERVERLESS,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_SCHEMA", "AREA_QUERY", "AREA_TRANSACTIONS",
        "AREA_BULK", "AREA_MIGRATIONS", "AREA_SERVERLESS",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Schema design chooses ID strategies with unique constraints and indexes.') == m.AREA_SCHEMA
    assert m.classify_pattern_area('Query patterns map entities to DTOs and avoid over fetching on hot paths.') == m.AREA_QUERY
    assert m.classify_pattern_area('Transaction forms pick array or interactive transactions with timeout handling.') == m.AREA_TRANSACTIONS
    assert m.classify_pattern_area('Bulk operations capture IDs for update many and delete many writes.') == m.AREA_BULK
    assert m.classify_pattern_area('Migration safety uses migrate deploy and expand-and-contract for breaking changes.') == m.AREA_MIGRATIONS
    assert m.classify_pattern_area('Serverless connections cap connection limits to prevent connection exhaustion.') == m.AREA_SERVERLESS


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_SCHEMA) == m.IDIOMS[m.AREA_SCHEMA]
    assert m.select_idiom(m.AREA_QUERY) == m.IDIOMS[m.AREA_QUERY]
    assert m.select_idiom(m.AREA_TRANSACTIONS) == m.IDIOMS[m.AREA_TRANSACTIONS]
    assert m.select_idiom(m.AREA_BULK) == m.IDIOMS[m.AREA_BULK]
    assert m.select_idiom(m.AREA_MIGRATIONS) == m.IDIOMS[m.AREA_MIGRATIONS]
    assert m.select_idiom(m.AREA_SERVERLESS) == m.IDIOMS[m.AREA_SERVERLESS]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('updateMany result treated as records instead of a count', ['update_many_records'])),
        (('external calls placed inside the interactive transaction block', ['transaction_timeout'])),
        (('migrate dev used on shared staging or production databases', ['migrate_dev_reset'])),
        (('applied migration file edited after deployment', ['migration_checksum'])),
        (('updatedAt left stale after updateMany bulk writes', ['updated_at_stale'])),
        (('deleteMany executed without a where clause', ['delete_many_unbounded'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Choose ID strategies per use case and declare unique constraints and indexes explicitly; Map entities to response DTOs and prefer select over include on hot paths; Pick the array form for independent steps and the interactive form for dependent ones; Capture IDs before bulk updates and set updatedAt manually on updateMany; Use migrate deploy everywhere and expand-and-contract for breaking changes; Instantiate a single PrismaClient and cap connection_limit to one per instance') == []


def test_review_is_frozen_dataclass():
    review = m.review_prisma_patterns_code('Choose ID strategies per use case and declare unique constraints and indexes explicitly; Map entities to response DTOs and prefer select over include on hot paths; Pick the array form for independent steps and the interactive form for dependent ones; Capture IDs before bulk updates and set updatedAt manually on updateMany; Use migrate deploy everywhere and expand-and-contract for breaking changes; Instantiate a single PrismaClient and cap connection_limit to one per instance')
    assert review.area == m.classify_pattern_area('Choose ID strategies per use case and declare unique constraints and indexes explicitly; Map entities to response DTOs and prefer select over include on hot paths; Pick the array form for independent steps and the interactive form for dependent ones; Capture IDs before bulk updates and set updatedAt manually on updateMany; Use migrate deploy everywhere and expand-and-contract for breaking changes; Instantiate a single PrismaClient and cap connection_limit to one per instance')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_prisma_patterns_code('Choose ID strategies per use case and declare unique constraints and indexes explicitly; Map entities to response DTOs and prefer select over include on hot paths; Pick the array form for independent steps and the interactive form for dependent ones; Capture IDs before bulk updates and set updatedAt manually on updateMany; Use migrate deploy everywhere and expand-and-contract for breaking changes; Instantiate a single PrismaClient and cap connection_limit to one per instance')
    out = m.format_review(review)
    assert "# Prisma Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['updateMany result treated as records instead of a count', 'external calls placed inside the interactive transaction block', 'migrate dev used on shared staging or production databases', 'applied migration file edited after deployment', 'updatedAt left stale after updateMany bulk writes', 'deleteMany executed without a where clause'])
    review = m.review_prisma_patterns_code(code)
    assert set(review.anti_patterns) == {'migration_checksum', 'updated_at_stale', 'delete_many_unbounded', 'transaction_timeout', 'update_many_records', 'migrate_dev_reset'}


def test_prisma_patterns_patterns_schema_design_decision():
    import capri_runtime.prisma_patterns_patterns as m
    r1 = m.prisma_patterns_patterns_schema_design_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prisma_patterns_patterns_schema_design_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prisma_patterns_patterns_query_patterns_decision():
    import capri_runtime.prisma_patterns_patterns as m
    r1 = m.prisma_patterns_patterns_query_patterns_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prisma_patterns_patterns_query_patterns_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prisma_patterns_patterns_transaction_forms_decision():
    import capri_runtime.prisma_patterns_patterns as m
    r1 = m.prisma_patterns_patterns_transaction_forms_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prisma_patterns_patterns_transaction_forms_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prisma_patterns_patterns_bulk_operations_decision():
    import capri_runtime.prisma_patterns_patterns as m
    r1 = m.prisma_patterns_patterns_bulk_operations_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prisma_patterns_patterns_bulk_operations_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prisma_patterns_patterns_migration_safety_decision():
    import capri_runtime.prisma_patterns_patterns as m
    r1 = m.prisma_patterns_patterns_migration_safety_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prisma_patterns_patterns_migration_safety_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prisma_patterns_patterns_serverless_connections_decision():
    import capri_runtime.prisma_patterns_patterns as m
    r1 = m.prisma_patterns_patterns_serverless_connections_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prisma_patterns_patterns_serverless_connections_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prisma_patterns_patterns_anti_update_many_records_decision():
    import capri_runtime.prisma_patterns_patterns as m
    r1 = m.prisma_patterns_patterns_anti_update_many_records_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prisma_patterns_patterns_anti_update_many_records_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prisma_patterns_patterns_anti_transaction_timeout_decision():
    import capri_runtime.prisma_patterns_patterns as m
    r1 = m.prisma_patterns_patterns_anti_transaction_timeout_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prisma_patterns_patterns_anti_transaction_timeout_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prisma_patterns_patterns_anti_migrate_dev_reset_decision():
    import capri_runtime.prisma_patterns_patterns as m
    r1 = m.prisma_patterns_patterns_anti_migrate_dev_reset_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prisma_patterns_patterns_anti_migrate_dev_reset_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prisma_patterns_patterns_anti_migration_checksum_decision():
    import capri_runtime.prisma_patterns_patterns as m
    r1 = m.prisma_patterns_patterns_anti_migration_checksum_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prisma_patterns_patterns_anti_migration_checksum_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prisma_patterns_patterns_anti_updated_at_stale_decision():
    import capri_runtime.prisma_patterns_patterns as m
    r1 = m.prisma_patterns_patterns_anti_updated_at_stale_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prisma_patterns_patterns_anti_updated_at_stale_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prisma_patterns_patterns_anti_delete_many_unbounded_decision():
    import capri_runtime.prisma_patterns_patterns as m
    r1 = m.prisma_patterns_patterns_anti_delete_many_unbounded_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prisma_patterns_patterns_anti_delete_many_unbounded_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
