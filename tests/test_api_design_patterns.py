import dataclasses

import pytest

from capri_runtime.api_design_patterns import (
    AREA_RESOURCES, AREA_METHODS, AREA_RESPONSE, AREA_PAGINATION,
    AREA_FILTERING, AREA_AUTH, AREA_VERSIONING,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    ApiDesignReview, review_api_design, format_review,
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 7
        assert set(PATTERN_AREAS) == {
            AREA_RESOURCES, AREA_METHODS, AREA_RESPONSE, AREA_PAGINATION,
            AREA_FILTERING, AREA_AUTH, AREA_VERSIONING,
        }

    def test_resources(self):
        assert classify_pattern_area("resource url structure naming kebab-case sub-resource plural") == AREA_RESOURCES

    def test_methods(self):
        assert classify_pattern_area("http method status code idempotent method semantics 201 204 422") == AREA_METHODS

    def test_response(self):
        assert classify_pattern_area("response format envelope error response data wrapper error shape") == AREA_RESPONSE

    def test_pagination(self):
        assert classify_pattern_area("pagination cursor offset has_next next_cursor per_page") == AREA_PAGINATION

    def test_filtering(self):
        assert classify_pattern_area("filtering sorting search sparse fieldset full-text bracket notation") == AREA_FILTERING

    def test_auth(self):
        assert classify_pattern_area("auth authorization bearer api key rate limiting rate limit tier token") == AREA_AUTH

    def test_versioning(self):
        assert classify_pattern_area("versioning version sunset deprecation api/v1 api/v2") == AREA_VERSIONING

    def test_default_resources(self):
        assert classify_pattern_area("some unrelated topic") == AREA_RESOURCES

    def test_rate_limit_not_pagination(self):
        # "rate limiting" must classify as auth, not pagination (bare "limit")
        assert classify_pattern_area("rate limiting") == AREA_AUTH


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_resources_idiom(self):
        assert "plural" in select_idiom(AREA_RESOURCES)

    def test_pagination_idiom(self):
        assert "cursor" in select_idiom(AREA_PAGINATION)

    def test_versioning_idiom(self):
        assert "Sunset" in select_idiom(AREA_VERSIONING)

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_RESOURCES]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "verb_in_url", "singular_resource", "snake_case_url",
            "status_200_for_everything", "status_200_created",
            "status_500_validation", "offset_large", "missing_versioning",
            "missing_rate_limit",
        }

    def test_clean_code_no_anti_patterns(self):
        code = "GET /api/v1/users\nHTTP/1.1 200 OK\n"
        assert detect_anti_pattern(code) == []

    def test_verb_in_url(self):
        code = "GET /api/v1/getUsers\n"
        assert "verb_in_url" in detect_anti_pattern(code)

    def test_singular_resource(self):
        code = "POST /api/v1/user\n"
        assert "singular_resource" in detect_anti_pattern(code)

    def test_plural_resource_not_flagged(self):
        code = "GET /api/v1/users\n"
        assert "singular_resource" not in detect_anti_pattern(code)

    def test_snake_case_url(self):
        code = "GET /api/v1/team_members\n"
        assert "snake_case_url" in detect_anti_pattern(code)

    def test_status_200_for_everything(self):
        code = '{ "status": 200, "success": false, "error": "Not found" }'
        assert "status_200_for_everything" in detect_anti_pattern(code)

    def test_offset_large(self):
        code = "SELECT * FROM users ORDER BY created_at LIMIT 20 OFFSET 100000;\n"
        assert "offset_large" in detect_anti_pattern(code)

    def test_offset_small_not_flagged(self):
        code = "SELECT * FROM users LIMIT 20 OFFSET 20;\n"
        assert "offset_large" not in detect_anti_pattern(code)

    def test_missing_versioning(self):
        code = "GET /api/users\n"
        assert "missing_versioning" in detect_anti_pattern(code)

    def test_versioned_not_flagged(self):
        code = "GET /api/v1/users\n"
        assert "missing_versioning" not in detect_anti_pattern(code)

    def test_missing_rate_limit(self):
        code = "rate limiting configured for the endpoint\n"
        assert "missing_rate_limit" in detect_anti_pattern(code)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = (
            "GET /api/v1/getUsers\n"
            "POST /api/v1/user\n"
            "SELECT * FROM users ORDER BY created_at LIMIT 20 OFFSET 100000;\n"
        )
        review = review_api_design(code)
        assert review.area == AREA_PAGINATION
        assert "verb_in_url" in review.anti_patterns
        assert "offset_large" in review.anti_patterns
        assert review.idiom

    def test_review_clean(self):
        code = "GET /api/v1/users\nHTTP/1.1 200 OK\n"
        review = review_api_design(code)
        assert review.anti_patterns == ()

    def test_review_is_frozen(self):
        review = review_api_design("GET /api/v1/users")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_contains_idiom(self):
        review = review_api_design("versioning version sunset deprecation api/v1")
        assert review.area == AREA_VERSIONING
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = ApiDesignReview(
            area=AREA_METHODS,
            anti_patterns=("status_200_created",),
            idiom="Return 201 with a Location header for created resources",
        )
        text = format_review(review)
        assert "API Design Review" in text
        assert "methods_status_codes" in text
        assert "status_200_created" in text
        assert "Return 201" in text

    def test_format_review_no_anti_patterns(self):
        review = ApiDesignReview(area=AREA_RESOURCES, anti_patterns=(), idiom="plural kebab-case nouns")
        text = format_review(review)
        assert "anti-patterns: none" in text
