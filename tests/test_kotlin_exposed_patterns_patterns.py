"""Tests for kotlin_exposed_patterns_patterns."""

import pytest

from capri_runtime import kotlin_exposed_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_DSL, m.AREA_DAO, m.AREA_TRANSACTIONS,
        m.AREA_POOLING, m.AREA_MIGRATIONS, m.AREA_REPO,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_DSL", "AREA_DAO", "AREA_TRANSACTIONS",
        "AREA_POOLING", "AREA_MIGRATIONS", "AREA_REPO",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Exposed constructs type-safe DSL queries for SQL building with table definitions.') == m.AREA_DSL
    assert m.classify_pattern_area('DAO pattern implements data access objects with CRUD operations and entity mapping.') == m.AREA_DAO
    assert m.classify_pattern_area('Transactions wrap mutations in transaction boundaries with rollback handling.') == m.AREA_TRANSACTIONS
    assert m.classify_pattern_area('Connection pooling configures HikariCP with proper pool sizing and monitoring.') == m.AREA_POOLING
    assert m.classify_pattern_area('Flyway migrations version schema changes through migration scripts.') == m.AREA_MIGRATIONS
    assert m.classify_pattern_area('Repository pattern abstracts data access behind a repository interface.') == m.AREA_REPO


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_DSL) == m.IDIOMS[m.AREA_DSL]
    assert m.select_idiom(m.AREA_DAO) == m.IDIOMS[m.AREA_DAO]
    assert m.select_idiom(m.AREA_TRANSACTIONS) == m.IDIOMS[m.AREA_TRANSACTIONS]
    assert m.select_idiom(m.AREA_POOLING) == m.IDIOMS[m.AREA_POOLING]
    assert m.select_idiom(m.AREA_MIGRATIONS) == m.IDIOMS[m.AREA_MIGRATIONS]
    assert m.select_idiom(m.AREA_REPO) == m.IDIOMS[m.AREA_REPO]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('sql built from raw string concatenation instead of the dsl', ['raw_sql_strings'])),
        (('database access performed without transaction boundaries', ['no_transaction_boundary'])),
        (('connection pool misconfigured with incorrect hikaricp settings', ['pool_misconfiguration'])),
        (('schema changes applied without versioned flyway migrations', ['unversioned_migrations'])),
        (('data access performed directly without a repository abstraction', ['missing_repository'])),
        (('n plus one queries executed in dao methods', ['n_plus_one_queries'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Exposed uses type-safe DSL queries, DAO methods wrap CRUD, transactions bound mutations, HikariCP is sized correctly, Flyway versions schema changes, and data access is abstracted behind a repository.') == []


def test_review_is_frozen_dataclass():
    review = m.review_kotlin_exposed_patterns_code('Exposed uses type-safe DSL queries, DAO methods wrap CRUD, transactions bound mutations, HikariCP is sized correctly, Flyway versions schema changes, and data access is abstracted behind a repository.')
    assert review.area == m.classify_pattern_area('Exposed uses type-safe DSL queries, DAO methods wrap CRUD, transactions bound mutations, HikariCP is sized correctly, Flyway versions schema changes, and data access is abstracted behind a repository.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_kotlin_exposed_patterns_code('Exposed uses type-safe DSL queries, DAO methods wrap CRUD, transactions bound mutations, HikariCP is sized correctly, Flyway versions schema changes, and data access is abstracted behind a repository.')
    out = m.format_review(review)
    assert "# Kotlin Exposed Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['sql built from raw string concatenation instead of the dsl', 'database access performed without transaction boundaries', 'connection pool misconfigured with incorrect hikaricp settings', 'schema changes applied without versioned flyway migrations', 'data access performed directly without a repository abstraction', 'n plus one queries executed in dao methods'])
    review = m.review_kotlin_exposed_patterns_code(code)
    assert set(review.anti_patterns) == {'raw_sql_strings', 'unversioned_migrations', 'no_transaction_boundary', 'pool_misconfiguration', 'n_plus_one_queries', 'missing_repository'}


def test_kotlin_exposed_patterns_patterns_dsl_queries_decision():
    import capri_runtime.kotlin_exposed_patterns_patterns as m
    r1 = m.kotlin_exposed_patterns_patterns_dsl_queries_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_exposed_patterns_patterns_dsl_queries_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_exposed_patterns_patterns_dao_pattern_decision():
    import capri_runtime.kotlin_exposed_patterns_patterns as m
    r1 = m.kotlin_exposed_patterns_patterns_dao_pattern_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_exposed_patterns_patterns_dao_pattern_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_exposed_patterns_patterns_transactions_decision():
    import capri_runtime.kotlin_exposed_patterns_patterns as m
    r1 = m.kotlin_exposed_patterns_patterns_transactions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_exposed_patterns_patterns_transactions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_exposed_patterns_patterns_connection_pooling_decision():
    import capri_runtime.kotlin_exposed_patterns_patterns as m
    r1 = m.kotlin_exposed_patterns_patterns_connection_pooling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_exposed_patterns_patterns_connection_pooling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_exposed_patterns_patterns_flyway_migrations_decision():
    import capri_runtime.kotlin_exposed_patterns_patterns as m
    r1 = m.kotlin_exposed_patterns_patterns_flyway_migrations_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_exposed_patterns_patterns_flyway_migrations_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_exposed_patterns_patterns_repository_pattern_decision():
    import capri_runtime.kotlin_exposed_patterns_patterns as m
    r1 = m.kotlin_exposed_patterns_patterns_repository_pattern_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_exposed_patterns_patterns_repository_pattern_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_exposed_patterns_patterns_anti_raw_sql_strings_decision():
    import capri_runtime.kotlin_exposed_patterns_patterns as m
    r1 = m.kotlin_exposed_patterns_patterns_anti_raw_sql_strings_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_exposed_patterns_patterns_anti_raw_sql_strings_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_exposed_patterns_patterns_anti_no_transaction_boundary_decision():
    import capri_runtime.kotlin_exposed_patterns_patterns as m
    r1 = m.kotlin_exposed_patterns_patterns_anti_no_transaction_boundary_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_exposed_patterns_patterns_anti_no_transaction_boundary_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_exposed_patterns_patterns_anti_pool_misconfiguration_decision():
    import capri_runtime.kotlin_exposed_patterns_patterns as m
    r1 = m.kotlin_exposed_patterns_patterns_anti_pool_misconfiguration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_exposed_patterns_patterns_anti_pool_misconfiguration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_exposed_patterns_patterns_anti_unversioned_migrations_decision():
    import capri_runtime.kotlin_exposed_patterns_patterns as m
    r1 = m.kotlin_exposed_patterns_patterns_anti_unversioned_migrations_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_exposed_patterns_patterns_anti_unversioned_migrations_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_exposed_patterns_patterns_anti_missing_repository_decision():
    import capri_runtime.kotlin_exposed_patterns_patterns as m
    r1 = m.kotlin_exposed_patterns_patterns_anti_missing_repository_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_exposed_patterns_patterns_anti_missing_repository_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_exposed_patterns_patterns_anti_n_plus_one_queries_decision():
    import capri_runtime.kotlin_exposed_patterns_patterns as m
    r1 = m.kotlin_exposed_patterns_patterns_anti_n_plus_one_queries_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_exposed_patterns_patterns_anti_n_plus_one_queries_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
