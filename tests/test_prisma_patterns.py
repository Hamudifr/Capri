import dataclasses

import pytest

from capri_runtime.prisma_patterns import (
    AREA_SCHEMA, AREA_QUERY, AREA_TRANSACTIONS, AREA_PAGINATION,
    AREA_ERRORS, AREA_POOL, AREA_MIGRATIONS, AREA_BULK,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    PrismaReview, review_prisma_code, format_review,
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 8
        assert set(PATTERN_AREAS) == {
            AREA_SCHEMA, AREA_QUERY, AREA_TRANSACTIONS, AREA_PAGINATION,
            AREA_ERRORS, AREA_POOL, AREA_MIGRATIONS, AREA_BULK,
        }

    def test_schema(self):
        assert classify_pattern_area("schema design id strategy cuid @unique index dto mapping") == AREA_SCHEMA

    def test_query(self):
        assert classify_pattern_area("query optimization n+1 include select relation join findmany") == AREA_QUERY

    def test_transactions(self):
        assert classify_pattern_area("transaction $transaction tx interactive form array form") == AREA_TRANSACTIONS

    def test_pagination(self):
        assert classify_pattern_area("pagination cursor take skip orderby") == AREA_PAGINATION

    def test_errors(self):
        assert classify_pattern_area("error handling prismaclientknownrequesterror p2002 p2025 domain error") == AREA_ERRORS

    def test_pool(self):
        assert classify_pattern_area("connection pool connection_limit prismaclient singleton globalthis serverless") == AREA_POOL

    def test_migrations(self):
        assert classify_pattern_area("migration migrate deploy migrate dev expand-and-contract checksum") == AREA_MIGRATIONS

    def test_bulk(self):
        assert classify_pattern_area("bulk updatemany deletemany bulk operation bulk write") == AREA_BULK

    def test_default_schema(self):
        assert classify_pattern_area("some unrelated topic") == AREA_SCHEMA

    def test_connection_limit_not_pagination(self):
        # "connection_limit" contains "limit"; must not classify as pagination
        assert classify_pattern_area("connection_limit") == AREA_POOL


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_schema_idiom(self):
        assert "cuid" in select_idiom(AREA_SCHEMA)

    def test_transactions_idiom(self):
        assert "transaction" in select_idiom(AREA_TRANSACTIONS)

    def test_bulk_idiom(self):
        assert "updateMany" in select_idiom(AREA_BULK)

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_SCHEMA]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "update_many_count_as_records", "transaction_interactive_timeout",
            "migrate_dev_shared", "edited_migration_file",
            "breaking_single_migration", "updated_at_skipped_bulk",
            "soft_delete_unique_leak", "delete_many_no_where",
        }

    def test_clean_code_no_anti_patterns(self):
        code = "const user = await prisma.user.findFirstOrThrow({ where: { id, deletedAt: null } });\n"
        assert detect_anti_pattern(code) == []

    def test_update_many_count_as_records(self):
        code = "const users = await prisma.user.updateMany({ where: { role: 'GUEST' }, data: {} });\nconst first = users[0];\n"
        assert "update_many_count_as_records" in detect_anti_pattern(code)

    def test_transaction_interactive_timeout(self):
        code = "prisma.$transaction(async (tx) => {\n  const u = await tx.user.findUniqueOrThrow({ where: { id } });\n  await sendWelcomeEmail(u.email);\n});\n"
        assert "transaction_interactive_timeout" in detect_anti_pattern(code)

    def test_migrate_dev_shared(self):
        code = "npx prisma migrate dev --name add_column  # run on production"
        assert "migrate_dev_shared" in detect_anti_pattern(code)

    def test_edited_migration_file(self):
        code = "# editing an applied migration causes P3006 checksum mismatch"
        assert "edited_migration_file" in detect_anti_pattern(code)

    def test_breaking_single_migration(self):
        code = "ALTER TABLE users ADD COLUMN email TEXT NOT NULL; -- rename column"
        assert "breaking_single_migration" in detect_anti_pattern(code)

    def test_updated_at_skipped_bulk(self):
        code = "await prisma.post.updateMany({ where: { authorId }, data: { published: true } });\n"
        assert "updated_at_skipped_bulk" in detect_anti_pattern(code)

    def test_soft_delete_unique_leak(self):
        code = "const u = await prisma.user.findUniqueOrThrow({ where: { id, deletedAt: null } });\n"
        assert "soft_delete_unique_leak" in detect_anti_pattern(code)

    def test_delete_many_no_where(self):
        code = "await prisma.post.deleteMany();\n"
        assert "delete_many_no_where" in detect_anti_pattern(code)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = (
            "const users = await prisma.user.updateMany({ where: { role: 'GUEST' }, data: { role: 'USER' } });\n"
            "const first = users[0];\n"
            "await prisma.$transaction(async (tx) => {\n"
            "  const user = await tx.user.findUniqueOrThrow({ where: { id } });\n"
            "  await sendWelcomeEmail(user.email);\n"
            "  await tx.user.update({ where: { id }, data: { emailSent: true } });\n"
            "});\n"
            "await prisma.post.deleteMany();\n"
        )
        review = review_prisma_code(code)
        assert review.area == AREA_TRANSACTIONS
        assert "update_many_count_as_records" in review.anti_patterns
        assert "delete_many_no_where" in review.anti_patterns
        assert review.idiom

    def test_review_clean(self):
        code = "const user = await prisma.user.findFirstOrThrow({ where: { id, deletedAt: null } });\n"
        review = review_prisma_code(code)
        assert review.anti_patterns == ()

    def test_review_is_frozen(self):
        review = review_prisma_code("const x = await prisma.user.findMany();")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_contains_idiom(self):
        review = review_prisma_code("pagination cursor take skip orderby")
        assert review.area == AREA_PAGINATION
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = PrismaReview(
            area=AREA_BULK,
            anti_patterns=("updated_at_skipped_bulk",),
            idiom="Set updatedAt manually in updateMany",
        )
        text = format_review(review)
        assert "Prisma Pattern Review" in text
        assert "bulk_operations" in text
        assert "updated_at_skipped_bulk" in text
        assert "Set updatedAt manually" in text

    def test_format_review_no_anti_patterns(self):
        review = PrismaReview(area=AREA_SCHEMA, anti_patterns=(), idiom="use cuid ids")
        text = format_review(review)
        assert "anti-patterns: none" in text


def test_prisma_schema_design_decision():
    import capri_runtime.prisma_patterns as m
    assert m.prisma_schema_design_decision(True)["indexed"] is True
    assert m.prisma_schema_design_decision(False)["indexed"] is False


def test_prisma_query_optimization_decision():
    import capri_runtime.prisma_patterns as m
    assert m.prisma_query_optimization_decision(True)["n1_fixed"] is True
    assert m.prisma_query_optimization_decision(False)["n1_fixed"] is False


def test_prisma_transactions_decision():
    import capri_runtime.prisma_patterns as m
    assert m.prisma_transactions_decision(True)["appropriate"] is True
    assert m.prisma_transactions_decision(False)["appropriate"] is False


def test_prisma_pagination_decision():
    import capri_runtime.prisma_patterns as m
    assert m.prisma_pagination_decision(True)["cursor"] is True
    assert m.prisma_pagination_decision(False)["cursor"] is False


def test_prisma_error_handling_decision():
    import capri_runtime.prisma_patterns as m
    assert m.prisma_error_handling_decision(True)["translated"] is True
    assert m.prisma_error_handling_decision(False)["translated"] is False


def test_prisma_connection_pooling_decision():
    import capri_runtime.prisma_patterns as m
    assert m.prisma_connection_pooling_decision(True)["singleton"] is True
    assert m.prisma_connection_pooling_decision(False)["singleton"] is False


def test_prisma_migrations_decision():
    import capri_runtime.prisma_patterns as m
    assert m.prisma_migrations_decision(True)["deploy_flow"] is True
    assert m.prisma_migrations_decision(False)["deploy_flow"] is False


def test_prisma_bulk_operations_decision():
    import capri_runtime.prisma_patterns as m
    assert m.prisma_bulk_operations_decision(True)["safe"] is True
    assert m.prisma_bulk_operations_decision(False)["safe"] is False


def test_prisma_anti_delete_many_no_where_decision():
    import capri_runtime.prisma_patterns as m
    assert m.prisma_anti_delete_many_no_where_decision(True)["clean"] is True
    assert m.prisma_anti_delete_many_no_where_decision(False)["clean"] is False


def test_prisma_anti_soft_delete_leak_decision():
    import capri_runtime.prisma_patterns as m
    assert m.prisma_anti_soft_delete_leak_decision(True)["clean"] is True
    assert m.prisma_anti_soft_delete_leak_decision(False)["clean"] is False


def test_prisma_anti_updated_at_skipped_decision():
    import capri_runtime.prisma_patterns as m
    assert m.prisma_anti_updated_at_skipped_decision(True)["clean"] is True
    assert m.prisma_anti_updated_at_skipped_decision(False)["clean"] is False


def test_prisma_anti_breaking_single_decision():
    import capri_runtime.prisma_patterns as m
    assert m.prisma_anti_breaking_single_decision(True)["clean"] is True
    assert m.prisma_anti_breaking_single_decision(False)["clean"] is False
