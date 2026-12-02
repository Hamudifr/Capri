"""Tests for capri_runtime.laravel_tdd_patterns (S448)."""

import dataclasses

import pytest

from capri_runtime.laravel_tdd_patterns import (
    AREA_COVERAGE, AREA_FACTORIES, AREA_HTTP_TESTS, AREA_MODEL_TESTS,
    AREA_SETUP, AREA_TDD, ANTI_PATTERNS, PATTERN_AREAS, LaravelTddReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_laravel_tdd_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("tdd red-green-refactor workflow", AREA_TDD),
    ("PHPUnit Pest test setup", AREA_SETUP),
    ("model factories", AREA_FACTORIES),
    ("eloquent model tests", AREA_MODEL_TESTS),
    ("feature HTTP tests", AREA_HTTP_TESTS),
    ("coverage measurement", AREA_COVERAGE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_tdd():
    assert classify_pattern_area("unrelated") == AREA_TDD


@pytest.mark.parametrize("area", [AREA_TDD, AREA_SETUP, AREA_FACTORIES, AREA_MODEL_TESTS, AREA_HTTP_TESTS, AREA_COVERAGE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_missing_refresh_database():
    code = "class UserTest extends TestCase:\n    public function test_x() {\n        User::factory()->create();\n    }\n"
    assert "missing_refresh_database" in detect_anti_pattern(code)


def test_detect_bcrypt_rounds_not_lowered():
    code = "BCRYPT_ROUNDS = 12\n"
    assert "bcrypt_rounds_not_lowered" in detect_anti_pattern(code)


def test_detect_real_queue_in_tests():
    code = "QUEUE_CONNECTION = 'redis'\n"
    assert "real_queue_in_tests" in detect_anti_pattern(code)


def test_detect_coverage_not_enforced():
    code = "coverage report generated\n"
    assert "coverage_not_enforced" in detect_anti_pattern(code)


def test_detect_test_after_implementation():
    code = "public function test_x() {\n    $u = new User();\n    return $u;\n}\n"
    assert "test_after_implementation" in detect_anti_pattern(code)


def test_detect_clean():
    code = "use Illuminate\\Foundation\\Testing\\RefreshDatabase;\nclass XTest extends TestCase { }\n"
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_laravel_tdd_code("User::factory()->create();")
    assert isinstance(review, LaravelTddReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# Laravel TDD Review" in out


def test_review_dataclass_is_frozen():
    review = review_laravel_tdd_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS
