"""Tests for the Perl testing patterns runtime module (S437)."""

from capri_runtime.perl_testing_patterns import (
    AREA_ASSERTIONS, AREA_COVERAGE, AREA_MOCKING, AREA_ORGANIZATION,
    AREA_SUBTESTS, AREA_TDD, ANTI_PATTERNS, PATTERN_AREAS,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_perl_testing_code, select_idiom,
)

AREAS = {AREA_TDD, AREA_ASSERTIONS, AREA_SUBTESTS, AREA_MOCKING, AREA_COVERAGE, AREA_ORGANIZATION}


class TestClassification:
    def test_every_area_registered(self):
        assert set(PATTERN_AREAS) == AREAS

    def test_classify_tdd(self):
        assert classify_pattern_area("tdd red green refactor") == AREA_TDD

    def test_classify_assertions(self):
        assert classify_pattern_area("test2::v0 assertions") == AREA_ASSERTIONS

    def test_classify_subtests(self):
        assert classify_pattern_area("subtests for isolation") == AREA_SUBTESTS

    def test_classify_mocking(self):
        assert classify_pattern_area("test::mockmodule mocking") == AREA_MOCKING

    def test_classify_coverage(self):
        assert classify_pattern_area("devel::cover coverage") == AREA_COVERAGE

    def test_classify_organization(self):
        assert classify_pattern_area("prove test organization") == AREA_ORGANIZATION

    def test_classify_unknown_falls_back(self):
        assert classify_pattern_area("unrelated") == AREA_TDD


class TestIdioms:
    def test_idiom_non_empty(self):
        for area in AREAS:
            assert select_idiom(area)

    def test_unknown_area_falls_back(self):
        assert select_idiom("nope") == select_idiom(AREA_TDD)


class TestAntiPatterns:
    def test_every_anti_pattern_documented(self):
        for name in ANTI_PATTERNS:
            assert ANTI_PATTERNS[name]

    def test_share_state_between_subtests(self):
        assert "share_state_between_subtests" in detect_anti_pattern("our $count = 0;\nsubtest 'x' => sub {}\n")

    def test_missing_done_testing(self):
        assert "missing_done_testing" in detect_anti_pattern("use Test2::V0;\nis(1,1,'x');\n")

    def test_done_testing_clean(self):
        code = "use Test2::V0;\nis(1,1,'x');\ndone_testing;\n"
        assert "missing_done_testing" not in detect_anti_pattern(code)

    def test_over_mocking(self):
        code = "use Test::MockModule;\nmy $m = Test::MockModule->new('Foo');\n"
        assert "over_mocking" in detect_anti_pattern(code)

    def test_test_more_new_projects(self):
        assert "test_more_new_projects" in detect_anti_pattern("use Test::More;\n# new project\n")

    def test_brittle_string_matching(self):
        assert "brittle_string_matching" in detect_anti_pattern("is($out, 'this is a very long expected string value', 'x');\n")

    def test_missing_lib_flag(self):
        assert "missing_lib_flag" in detect_anti_pattern("use lib 'lib';\nprove t/unit/x.t\n")

    def test_lib_flag_clean(self):
        assert "missing_lib_flag" not in detect_anti_pattern("use lib 'lib';\nprove -l t/unit/x.t\n")

    def test_clean_code_no_anti(self):
        code = "use Test2::V0;\nsubtest 'x' => sub { is(1,1,'y'); };\ndone_testing;\n"
        assert detect_anti_pattern(code) == []


class TestReview:
    def test_review_returns_dataclass(self):
        rv = review_perl_testing_code("use Test2::V0;\ndone_testing;\n")
        assert rv.area in AREAS
        assert isinstance(rv.anti_patterns, tuple)
        assert rv.idiom

    def test_review_frozen(self):
        rv = review_perl_testing_code("use Test2::V0;\ndone_testing;\n")
        try:
            rv.area = AREA_TDD
            raised = False
        except Exception:
            raised = True
        assert raised

    def test_review_records_anti_patterns(self):
        rv = review_perl_testing_code("use Test2::V0;\nis(1,1,'x');\n")
        assert "missing_done_testing" in rv.anti_patterns

    def test_format_review(self):
        rv = review_perl_testing_code("use Test2::V0;\ndone_testing;\n")
        text = format_review(rv)
        assert "Perl Testing Pattern Review" in text
        assert rv.area in text
