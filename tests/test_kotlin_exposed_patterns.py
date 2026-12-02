import dataclasses

import pytest

from capri_runtime.kotlin_exposed_patterns import (
    AREA_POOLING, AREA_MIGRATIONS, AREA_TABLES, AREA_DSL,
    AREA_DAO, AREA_TRANSACTIONS, AREA_REPOSITORY, AREA_JSON,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    ExposedReview, review_exposed_code, format_review,
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 8
        assert set(PATTERN_AREAS) == {
            AREA_POOLING, AREA_MIGRATIONS, AREA_TABLES, AREA_DSL,
            AREA_DAO, AREA_TRANSACTIONS, AREA_REPOSITORY, AREA_JSON,
        }

    def test_pooling(self):
        assert classify_pattern_area("connection pooling hikari hikariconfig pool maximumpoolsize") == AREA_POOLING

    def test_migrations(self):
        assert classify_pattern_area("migrations flyway migration script db/migration baselineonmigrate") == AREA_MIGRATIONS

    def test_tables(self):
        assert classify_pattern_area("table definition tables table object uuidtable composite table") == AREA_TABLES

    def test_dsl(self):
        assert classify_pattern_area("dsl query dsl select insert update delete join pagination batch") == AREA_DSL

    def test_dao(self):
        assert classify_pattern_area("dao pattern dao entity uuidentity entity lifecycle") == AREA_DAO

    def test_transactions(self):
        assert classify_pattern_area("transaction newSuspendedTransaction savepoint isolation transactionisolation") == AREA_TRANSACTIONS

    def test_repository(self):
        assert classify_pattern_area("repository pattern repository repository interface") == AREA_REPOSITORY

    def test_json(self):
        assert classify_pattern_area("json column jsonb json column type custom column type") == AREA_JSON

    def test_default_dsl(self):
        assert classify_pattern_area("some unrelated topic") == AREA_DSL


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_pooling_idiom(self):
        assert "HikariConfig" in select_idiom(AREA_POOLING)

    def test_transactions_idiom(self):
        assert "newSuspendedTransaction" in select_idiom(AREA_TRANSACTIONS)

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_DSL]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "missing_transaction_scope", "non_suspended_transaction",
            "select_all_without_pagination", "hardcoded_db_url",
            "inline_table_without_dao", "unsuspended_query",
        }

    def test_clean_code_no_anti_patterns(self):
        code = (
            'object UsersTable : UUIDTable("users") {\n'
            '  val name = varchar("name", 100)\n'
            '}\n'
            'class UserEntity(id: EntityID<UUID>) : UUIDEntity(id) {\n'
            '  companion object : UUIDEntityClass<UserEntity>(UsersTable)\n'
            '  var name by UsersTable.name\n'
            '}\n'
            'interface UserRepository {\n'
            '  suspend fun findById(id: UUID): User?\n'
            '}\n'
            'class ExposedUserRepository(private val database: Database) : UserRepository {\n'
            '  override suspend fun findById(id: UUID): User? =\n'
            '    newSuspendedTransaction(db = database) {\n'
            '      UsersTable.selectAll()\n'
            '        .where { UsersTable.id eq id }\n'
            '        .limit(10)\n'
            '        .map { it.toUser() }\n'
            '        .singleOrNull()\n'
            '    }\n'
            '}\n'
        )
        assert detect_anti_pattern(code) == []

    def test_missing_transaction_scope(self):
        code = 'UsersTable.selectAll().where { UsersTable.id eq id }'
        assert "missing_transaction_scope" in detect_anti_pattern(code)

    def test_with_transaction_not_flagged(self):
        code = 'newSuspendedTransaction {\n  UsersTable.selectAll().where { UsersTable.id eq id }\n}'
        assert "missing_transaction_scope" not in detect_anti_pattern(code)

    def test_non_suspended_transaction(self):
        code = 'transaction {\n  UsersTable.insert { it[UsersTable.name] = name }\n}'
        assert "non_suspended_transaction" in detect_anti_pattern(code)

    def test_suspended_transaction_not_flagged(self):
        code = 'newSuspendedTransaction {\n  UsersTable.insert { it[UsersTable.name] = name }\n}'
        assert "non_suspended_transaction" not in detect_anti_pattern(code)

    def test_select_all_without_pagination(self):
        code = 'UsersTable.selectAll().map { it.toUser() }'
        assert "select_all_without_pagination" in detect_anti_pattern(code)

    def test_paginated_not_flagged(self):
        code = 'UsersTable.selectAll()\n  .orderBy(UsersTable.createdAt)\n  .limit(limit)\n  .offset(offset)'
        assert "select_all_without_pagination" not in detect_anti_pattern(code)

    def test_hardcoded_db_url(self):
        code = 'val url = "jdbc:postgresql://localhost:5432/mydb"'
        assert "hardcoded_db_url" in detect_anti_pattern(code)

    def test_env_db_url_not_flagged(self):
        code = 'val url = "jdbc:postgresql://${DATABASE_URL}"'
        assert "hardcoded_db_url" not in detect_anti_pattern(code)

    def test_inline_table_without_dao(self):
        code = 'object UsersTable : UUIDTable("users") {\n  val name = varchar("name", 100)\n}'
        assert "inline_table_without_dao" in detect_anti_pattern(code)

    def test_table_with_dao_not_flagged(self):
        code = (
            'object UsersTable : UUIDTable("users") {\n'
            '  val name = varchar("name", 100)\n'
            '}\n'
            'class UserEntity(id: EntityID<UUID>) : UUIDEntity(id)'
        )
        assert "inline_table_without_dao" not in detect_anti_pattern(code)

    def test_unsuspended_query(self):
        code = 'suspend fun findUser(id: UUID): User? {\n  return UsersTable.selectAll().where { UsersTable.id eq id }.singleOrNull()\n}'
        assert "unsuspended_query" in detect_anti_pattern(code)

    def test_suspended_query_not_flagged(self):
        code = 'suspend fun findUser(id: UUID): User? = newSuspendedTransaction {\n  UsersTable.selectAll().where { UsersTable.id eq id }.singleOrNull()\n}'
        assert "unsuspended_query" not in detect_anti_pattern(code)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = (
            'object UsersTable : UUIDTable("users") {\n'
            '  val name = varchar("name", 100)\n'
            '}\n'
            'suspend fun findUser(id: UUID): User? {\n'
            '  return UsersTable.selectAll().map { it.toUser() }\n'
            '}\n'
            'val url = "jdbc:postgresql://localhost:5432/mydb"\n'
        )
        review = review_exposed_code(code)
        assert "missing_transaction_scope" in review.anti_patterns
        assert "select_all_without_pagination" in review.anti_patterns
        assert "unsuspended_query" in review.anti_patterns
        assert "hardcoded_db_url" in review.anti_patterns
        assert review.idiom

    def test_review_clean(self):
        code = (
            'interface UserRepository {\n'
            '  suspend fun findById(id: UUID): User?\n'
            '}\n'
            'class ExposedUserRepository(private val database: Database) : UserRepository {\n'
            '  override suspend fun findById(id: UUID): User? =\n'
            '    newSuspendedTransaction(db = database) {\n'
            '      UsersTable.selectAll().where { UsersTable.id eq id }.limit(1).singleOrNull()\n'
            '    }\n'
            '}\n'
        )
        review = review_exposed_code(code)
        assert review.area == AREA_DSL
        assert review.anti_patterns == ()

    def test_review_is_frozen(self):
        review = review_exposed_code("newSuspendedTransaction {}")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_contains_idiom(self):
        review = review_exposed_code("connection pooling hikari hikariconfig pool maximumpoolsize")
        assert review.area == AREA_POOLING
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = ExposedReview(
            area=AREA_TRANSACTIONS,
            anti_patterns=("non_suspended_transaction",),
            idiom="Run all database operations inside newSuspendedTransaction for coroutine safety",
        )
        text = format_review(review)
        assert "Exposed Pattern Review" in text
        assert "transactions" in text
        assert "non_suspended_transaction" in text
        assert "newSuspendedTransaction" in text

    def test_format_review_no_anti_patterns(self):
        review = ExposedReview(area=AREA_MIGRATIONS, anti_patterns=(), idiom="Run versioned Flyway migrations at startup")
        text = format_review(review)
        assert "anti-patterns: none" in text
