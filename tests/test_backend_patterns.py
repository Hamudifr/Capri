import dataclasses

import pytest

from capri_runtime.backend_patterns import (
    AREA_API, AREA_LAYERS, AREA_DATABASE, AREA_CACHING,
    AREA_ERRORS, AREA_AUTH, AREA_QUEUES, AREA_LOGGING,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    BackendReview, review_backend_code, format_review,
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 8
        assert set(PATTERN_AREAS) == {
            AREA_API, AREA_LAYERS, AREA_DATABASE, AREA_CACHING,
            AREA_ERRORS, AREA_AUTH, AREA_QUEUES, AREA_LOGGING,
        }

    def test_api(self):
        assert classify_pattern_area("api design rest graphql endpoint resource url query parameter") == AREA_API

    def test_layers(self):
        assert classify_pattern_area("repository service layer controller middleware repository pattern") == AREA_LAYERS

    def test_database(self):
        assert classify_pattern_area("database query optimization n+1 indexing select column transaction") == AREA_DATABASE

    def test_caching(self):
        assert classify_pattern_area("caching cache-aside redis cache cache invalidation http cache") == AREA_CACHING

    def test_errors(self):
        assert classify_pattern_area("error handling error handler centralized error retry backoff apierror") == AREA_ERRORS

    def test_auth(self):
        assert classify_pattern_area("auth jwt role-based rbac rate limiting permission token validation") == AREA_AUTH

    def test_queues(self):
        assert classify_pattern_area("background job queue job queue async processing job queue") == AREA_QUEUES

    def test_logging(self):
        assert classify_pattern_area("logging structured logging monitoring request id correlation logger") == AREA_LOGGING

    def test_default_api(self):
        assert classify_pattern_area("some unrelated topic") == AREA_API


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_api_idiom(self):
        assert "resource" in select_idiom(AREA_API)

    def test_database_idiom(self):
        assert "N+1" in select_idiom(AREA_DATABASE)

    def test_auth_idiom(self):
        assert "JWT" in select_idiom(AREA_AUTH)

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_API]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "select_all_columns", "n_plus_one", "in_memory_rate_limit",
            "missing_cache_invalidation", "missing_auth",
            "broad_error_swallow", "unstructured_logging",
        }

    def test_clean_code_no_anti_patterns(self):
        code = "const { data } = await supabase.from('markets').select('id, name');\n"
        assert detect_anti_pattern(code) == []

    def test_select_all_columns(self):
        code = "const { data } = await supabase.from('markets').select('*');\n"
        assert "select_all_columns" in detect_anti_pattern(code)

    def test_n_plus_one(self):
        code = "const markets = await getMarkets();\nfor (const m of markets) {\n  m.creator = await getUser(m.creator_id);\n}\n"
        assert "n_plus_one" in detect_anti_pattern(code)

    def test_in_memory_rate_limit(self):
        code = "function rateLimit(key) { const counter = new Map(); }"
        assert "in_memory_rate_limit" in detect_anti_pattern(code)

    def test_missing_cache_invalidation(self):
        code = "await redis.setex('market:1', 300, JSON.stringify(market));\n"
        assert "missing_cache_invalidation" in detect_anti_pattern(code)

    def test_missing_auth(self):
        code = "@Get()\nlist() { return []; }\n"
        assert "missing_auth" in detect_anti_pattern(code)

    def test_broad_error_swallow(self):
        code = "try { await work(); } catch (e) {}\n"
        assert "broad_error_swallow" in detect_anti_pattern(code)

    def test_unstructured_logging(self):
        code = "console.log('fetching markets');\n"
        assert "unstructured_logging" in detect_anti_pattern(code)

    def test_structured_logging_not_flagged(self):
        code = "logger.info('msg', { requestId, method: 'GET' });\n"
        assert "unstructured_logging" not in detect_anti_pattern(code)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = (
            "const { data } = await supabase.from('markets').select('*');\n"
            "const markets = await getMarkets();\n"
            "for (const market of markets) {\n"
            "  market.creator = await getUser(market.creator_id);\n"
            "}\n"
            "@Get()\nlist() { return []; }\n"
        )
        review = review_backend_code(code)
        assert review.area == AREA_API
        assert "select_all_columns" in review.anti_patterns
        assert "n_plus_one" in review.anti_patterns
        assert "missing_auth" in review.anti_patterns
        assert review.idiom

    def test_review_clean(self):
        code = "const { data } = await supabase.from('markets').select('id, name');\n"
        review = review_backend_code(code)
        assert review.anti_patterns == ()

    def test_review_is_frozen(self):
        review = review_backend_code("class A {}")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_contains_idiom(self):
        review = review_backend_code("database query optimization n+1 indexing transaction")
        assert review.area == AREA_DATABASE
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = BackendReview(
            area=AREA_CACHING,
            anti_patterns=("missing_cache_invalidation",),
            idiom="Use cache-aside with a Redis layer",
        )
        text = format_review(review)
        assert "Backend Pattern Review" in text
        assert "caching" in text
        assert "missing_cache_invalidation" in text
        assert "Use cache-aside" in text

    def test_format_review_no_anti_patterns(self):
        review = BackendReview(area=AREA_API, anti_patterns=(), idiom="resource-based URLs")
        text = format_review(review)
        assert "anti-patterns: none" in text


def test_layer_separation_decision():
    import capri_runtime.backend_patterns as m
    assert m.layer_separation_decision(True)["separated"] is True
    assert m.layer_separation_decision(False)["separated"] is False


def test_column_selection_decision():
    import capri_runtime.backend_patterns as m
    assert m.column_selection_decision(True)["selected"] is True
    assert m.column_selection_decision(False)["selected"] is False


def test_n_plus_one_decision():
    import capri_runtime.backend_patterns as m
    assert m.n_plus_one_decision(True)["batched"] is True
    assert m.n_plus_one_decision(False)["batched"] is False


def test_cache_invalidation_decision():
    import capri_runtime.backend_patterns as m
    assert m.cache_invalidation_decision(True)["invalidated"] is True
    assert m.cache_invalidation_decision(False)["invalidated"] is False


def test_error_handling_decision():
    import capri_runtime.backend_patterns as m
    assert m.error_handling_decision(True)["centralized"] is True
    assert m.error_handling_decision(False)["centralized"] is False


def test_auth_guard_decision():
    import capri_runtime.backend_patterns as m
    assert m.auth_guard_decision(True)["guarded"] is True
    assert m.auth_guard_decision(False)["guarded"] is False


def test_rate_limit_store_decision():
    import capri_runtime.backend_patterns as m
    assert m.rate_limit_store_decision(True)["shared"] is True
    assert m.rate_limit_store_decision(False)["shared"] is False


def test_queue_offload_decision():
    import capri_runtime.backend_patterns as m
    assert m.queue_offload_decision(True)["offloaded"] is True
    assert m.queue_offload_decision(False)["offloaded"] is False


def test_structured_logging_decision():
    import capri_runtime.backend_patterns as m
    assert m.structured_logging_decision(True)["structured"] is True
    assert m.structured_logging_decision(False)["structured"] is False


def test_error_swallow_decision():
    import capri_runtime.backend_patterns as m
    assert m.error_swallow_decision(True)["swallowed"] is True
    assert m.error_swallow_decision(False)["swallowed"] is False


def test_transaction_decision():
    import capri_runtime.backend_patterns as m
    assert m.transaction_decision(True)["wrapped"] is True
    assert m.transaction_decision(False)["wrapped"] is False


def test_middleware_decision():
    import capri_runtime.backend_patterns as m
    assert m.middleware_decision(True)["middleware"] is True
    assert m.middleware_decision(False)["middleware"] is False
